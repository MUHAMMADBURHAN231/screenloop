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

from backend.config import BACKEND_PORT, OPENAI_API_KEY, OPENAI_MODEL, SAMPLE_DATA_DIR
from backend.export import (
    draft_outreach,
    draft_outreach_template,
    export_json_report,
    export_markdown_report,
)
from backend.models import (
    CandidateResult,
    CandidateStatus,
    HealthResponse,
    OutreachDraft,
    PipelineStage,
    ScreeningRun,
)
from backend.openai_client import OpenAIClient
from backend.orchestrator import run_screening_pipeline
from backend.agents.requirements import extract_requirements
from backend.pdf_extract import extract_requirements_heuristic, extract_text_from_bytes
from backend.store import create_run_id, get_run, list_runs, save_run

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


class RequirementsPreviewRequest(BaseModel):
    job_description: str


DEMO_MODE = not bool(OPENAI_API_KEY)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(model=OPENAI_MODEL, demo_mode=DEMO_MODE)


@app.get("/api/sample/jd")
def get_sample_jd() -> dict:
    jd_path = SAMPLE_DATA_DIR / "jd" / "sample_jd.txt"
    if not jd_path.exists():
        raise HTTPException(404, "Sample JD not found")
    text = jd_path.read_text(encoding="utf-8")
    # Deterministic for the free judge path — no paid model call.
    return {
        "job_description": text,
        "requirements": extract_requirements_heuristic(text),
        "source": "heuristic",
    }


@app.post("/api/requirements/preview")
def preview_requirements(body: RequirementsPreviewRequest) -> dict:
    """Extract requirements from a JD so the user can review/edit them pre-run."""
    if DEMO_MODE:
        requirements = extract_requirements_heuristic(body.job_description)
        return {
            "requirements": requirements,
            "source": "fallback",
            "demo_mode": True,
        }
    requirements, trace = extract_requirements(
        body.job_description,
        client=OpenAIClient(),
        allow_model=True,
    )
    source = "fallback"
    if isinstance(trace.parsed, dict):
        source = str(trace.parsed.get("source") or "structured")
    return {
        "requirements": requirements,
        "source": source,
        "trace": trace.model_dump(),
        "demo_mode": False,
    }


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
    requirements: str = Form(default=""),
) -> dict:
    if not job_description.strip():
        raise HTTPException(400, "Job description is required.")

    req_override: list[str] | None = None
    if requirements.strip():
        try:
            parsed_reqs = json.loads(requirements)
        except json.JSONDecodeError as exc:
            raise HTTPException(400, "Requirements must be a JSON array of strings.") from exc
        if not isinstance(parsed_reqs, list):
            raise HTTPException(400, "Requirements must be a JSON array of strings.")
        req_override = [str(r).strip() for r in parsed_reqs if str(r).strip()]
        if not req_override:
            raise HTTPException(400, "At least one requirement is needed to screen against.")

    if DEMO_MODE and not use_sample:
        raise HTTPException(
            400,
            "No OPENAI_API_KEY configured — demo mode only supports the bundled "
            "sample resumes. Add a key to .env to screen your own files.",
        )
    if DEMO_MODE:
        from backend.tests.fixtures import get_mock_requirements

        req_override = get_mock_requirements()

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
        requirements=req_override or [],
        candidates=candidates,
        created_at=time.time(),
    )
    save_run(run)

    async def execute() -> None:
        try:
            if DEMO_MODE:
                from backend.tests.fixtures import get_mock_handlers, get_mock_requirements

                if not run.requirements:
                    run.requirements = get_mock_requirements()
                await run_screening_pipeline(
                    run,
                    mock_handlers=get_mock_handlers(run.candidates, run.requirements),
                )
            else:
                await run_screening_pipeline(run, client=OpenAIClient())
        except Exception as exc:
            run.stage = PipelineStage.FAILED
            run.error = f"Pipeline failed: {exc}"
            run.completed_at = time.time()
            save_run(run)

    task = asyncio.create_task(execute())
    _running_tasks[run_id] = task
    background_tasks.add_task(lambda: None)

    return {"run_id": run_id, "candidate_count": len(candidates)}


@app.get("/api/runs")
def list_run_history() -> list[dict]:
    """Summaries of past completed runs so any screening decision can be re-audited."""
    summaries: list[dict] = []
    for run_id in list_runs():
        try:
            run = get_run(run_id)
        except Exception:
            continue  # skip corrupt/legacy files rather than break history
        if not run or not run.completed_at:
            continue
        ranked = [c for c in run.candidates if c.rank]
        top = min(ranked, key=lambda c: c.rank or 999) if ranked else None
        summaries.append(
            {
                "run_id": run.run_id,
                "created_at": run.created_at,
                "completed_at": run.completed_at,
                "candidate_count": len(run.candidates),
                "rescued_count": sum(1 for c in run.candidates if c.second_look),
                "top_candidate": (top.parsed.name if top and top.parsed else top.filename)
                if top
                else None,
                "top_score": top.final_score if top else None,
            }
        )
    summaries.sort(key=lambda s: s.get("created_at") or 0, reverse=True)
    return summaries[:20]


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
                terminal = {
                    "stage": run.stage.value,
                    "message": run.error or "done",
                }
                yield f"data: {json.dumps(terminal)}\n\n"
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
    candidate.parsed = None
    candidate.evaluation = None
    candidate.evaluation_before_rescore = None
    candidate.advocate = None
    candidate.final_score = 0
    candidate.rank = None
    candidate.second_look = False
    candidate.error = None
    client = None
    mock_handlers = None
    if DEMO_MODE:
        from backend.tests.fixtures import get_mock_handlers, get_mock_requirements

        if not run.requirements:
            run.requirements = get_mock_requirements()
        mock_handlers = get_mock_handlers(run.candidates, run.requirements)
    else:
        client = OpenAIClient()

    from backend.orchestrator import process_candidate, rank_candidates, run_advocate_pass

    await process_candidate(
        run,
        candidate,
        run.requirements,
        client,
        mock_handlers,
        None,
    )
    await run_advocate_pass(run, run.requirements, client, mock_handlers, None)
    rank_candidates(run)
    save_run(run)
    return {"status": "ok", "candidate_id": body.candidate_id}


@app.post("/api/runs/{run_id}/outreach")
def generate_outreach(run_id: str, body: OutreachRequest) -> list[OutreachDraft]:
    run = get_run(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    client = None if DEMO_MODE else OpenAIClient()
    drafts: list[OutreachDraft] = []
    for cid in body.candidate_ids:
        candidate = next((c for c in run.candidates if c.candidate_id == cid), None)
        if (
            candidate
            and candidate.status == CandidateStatus.COMPLETE
            and candidate.rank is not None
            and candidate.evaluation
        ):
            if DEMO_MODE:
                drafts.append(draft_outreach_template(run, candidate))
            else:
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
