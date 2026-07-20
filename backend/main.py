from __future__ import annotations

import asyncio
import json
import time
import uuid
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from backend.config import BACKEND_PORT, OPENAI_MODEL, SAMPLE_DATA_DIR
from backend.export import draft_outreach, export_json_report, export_markdown_report
from backend.models import (
    CandidateResult,
    CandidateStatus,
    HealthResponse,
    OutreachDraft,
    ScreeningRun,
)
from backend.openai_client import OpenAIClient
from backend.orchestrator import run_screening_pipeline
from backend.pdf_extract import extract_requirements_from_jd, extract_text_from_bytes
from backend.store import create_run_id, get_run, save_run

app = FastAPI(title="ScreenLoop API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_running_tasks: dict[str, asyncio.Task] = {}


class CreateRunRequest(BaseModel):
    job_description: str


class OutreachRequest(BaseModel):
    candidate_ids: list[str]


class RerunRequest(BaseModel):
    candidate_id: str


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(model=OPENAI_MODEL)


@app.get("/api/sample/jd")
def get_sample_jd() -> dict:
    jd_path = SAMPLE_DATA_DIR / "jd" / "sample_jd.txt"
    if not jd_path.exists():
        raise HTTPException(404, "Sample JD not found")
    text = jd_path.read_text(encoding="utf-8")
    return {"job_description": text, "requirements": extract_requirements_from_jd(text)}


@app.get("/api/sample/resumes")
def list_sample_resumes() -> dict:
    resume_dir = SAMPLE_DATA_DIR / "resumes"
    files = sorted(resume_dir.glob("*.txt"))
    return {
        "resumes": [
            {"filename": f.name, "id": f.stem}
            for f in files
        ]
    }


@app.post("/api/runs")
async def create_run(
    background_tasks: BackgroundTasks,
    job_description: str = Form(...),
    files: list[UploadFile] = File(default=[]),
    use_sample: bool = Form(default=False),
) -> dict:
    if not job_description.strip():
        raise HTTPException(400, "Job description is required.")

    run_id = create_run_id()
    candidates: list[CandidateResult] = []

    if use_sample:
        resume_dir = SAMPLE_DATA_DIR / "resumes"
        for path in sorted(resume_dir.glob("*.txt")):
            candidates.append(
                CandidateResult(
                    candidate_id=path.stem,
                    filename=path.name,
                    raw_text=path.read_text(encoding="utf-8"),
                )
            )
    else:
        if not files:
            raise HTTPException(400, "Upload at least one resume or use sample data.")
        for upload in files:
            content = await upload.read()
            if len(content) > 5_000_000:
                raise HTTPException(400, f"File {upload.filename} exceeds 5MB limit.")
            try:
                text = extract_text_from_bytes(upload.filename or "resume.txt", content)
            except ValueError as exc:
                raise HTTPException(400, str(exc)) from exc
            cid = str(uuid.uuid4())[:8]
            candidates.append(
                CandidateResult(
                    candidate_id=cid,
                    filename=upload.filename or f"{cid}.txt",
                    raw_text=text,
                )
            )

    run = ScreeningRun(
        run_id=run_id,
        job_description=job_description,
        requirements=extract_requirements_from_jd(job_description),
        candidates=candidates,
        created_at=time.time(),
    )
    save_run(run)

    async def execute() -> None:
        client = OpenAIClient()
        await run_screening_pipeline(run, client=client)

    task = asyncio.create_task(execute())
    _running_tasks[run_id] = task
    background_tasks.add_task(lambda: None)

    return {"run_id": run_id, "candidate_count": len(candidates)}


@app.get("/api/runs/{run_id}")
def get_run_status(run_id: str) -> ScreeningRun:
    run = get_run(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    return run


@app.get("/api/runs/{run_id}/events")
async def stream_events(run_id: str):
    run = get_run(run_id)
    if not run:
        raise HTTPException(404, "Run not found")

    async def event_generator():
        seen = 0
        heartbeat = 0
        while True:
            run = get_run(run_id)
            if not run:
                break
            while seen < len(run.events):
                event = run.events[seen]
                seen += 1
                yield f"data: {event.model_dump_json()}\n\n"
            if run.completed_at:
                yield f"data: {json.dumps({'stage': 'complete', 'message': 'done'})}\n\n"
                break
            heartbeat += 1
            if heartbeat % 15 == 0:
                yield ": heartbeat\n\n"
            await asyncio.sleep(0.5)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/runs/{run_id}/rerun")
async def rerun_candidate(run_id: str, body: RerunRequest) -> dict:
    run = get_run(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    candidate = next(
        (c for c in run.candidates if c.candidate_id == body.candidate_id),
        None,
    )
    if not candidate:
        raise HTTPException(404, "Candidate not found")

    candidate.status = CandidateStatus.PENDING
    candidate.error = None
    client = OpenAIClient()

    from backend.orchestrator import process_candidate, rank_candidates, run_advocate_pass

    await process_candidate(
        run,
        candidate,
        run.requirements,
        client,
        None,
        None,
    )
    await run_advocate_pass(run, run.requirements, client, None, None)
    rank_candidates(run)
    save_run(run)
    return {"status": "ok", "candidate_id": body.candidate_id}


@app.post("/api/runs/{run_id}/outreach")
def generate_outreach(run_id: str, body: OutreachRequest) -> list[OutreachDraft]:
    run = get_run(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    client = OpenAIClient()
    drafts: list[OutreachDraft] = []
    for cid in body.candidate_ids:
        candidate = next((c for c in run.candidates if c.candidate_id == cid), None)
        if candidate and candidate.evaluation:
            drafts.append(draft_outreach(run, candidate, client=client))
    return drafts


@app.get("/api/runs/{run_id}/export/json")
def export_json(run_id: str) -> dict:
    run = get_run(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    return json.loads(export_json_report(run))


@app.get("/api/runs/{run_id}/export/markdown")
def export_markdown(run_id: str) -> dict:
    run = get_run(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    return {"markdown": export_markdown_report(run)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="0.0.0.0", port=BACKEND_PORT, reload=True)
