from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Awaitable, Callable
from typing import Any

from backend.agents.advocate import advocate_candidate
from backend.agents.evaluator import evaluate_candidate
from backend.agents.parser import parse_resume
from backend.config import MAX_CONCURRENCY
from backend.models import (
    AdvocateStrength,
    AgentTrace,
    CandidateResult,
    CandidateStatus,
    PipelineStage,
    ProgressEvent,
    ScreeningRun,
)
from backend.openai_client import OpenAIClient
from backend.pdf_extract import extract_requirements_from_jd
from backend.store import add_event, save_run


ProgressCallback = Callable[[ProgressEvent], Awaitable[None] | None]


async def _emit(
    run: ScreeningRun,
    callback: ProgressCallback | None,
    stage: PipelineStage,
    message: str,
    *,
    candidate_id: str | None = None,
    progress: float = 0.0,
) -> None:
    event = ProgressEvent(
        stage=stage,
        message=message,
        candidate_id=candidate_id,
        progress=progress,
        timestamp=time.time(),
    )
    add_event(run, event)
    if callback:
        result = callback(event)
        if asyncio.iscoroutine(result):
            await result


async def process_candidate(
    run: ScreeningRun,
    candidate: CandidateResult,
    requirements: list[str],
    client: OpenAIClient | None,
    mock_handlers: dict[str, Any] | None,
    callback: ProgressCallback | None,
) -> None:
    cid = candidate.candidate_id
    try:
        await _emit(
            run,
            callback,
            PipelineStage.PARSING,
            f"Parsing {candidate.filename}",
            candidate_id=cid,
        )
        candidate.status = CandidateStatus.PARSING
        mock_parser = (mock_handlers or {}).get(cid, {}).get("parser")
        profile, trace = parse_resume(
            candidate.raw_text,
            client=client,
            mock_response=mock_parser,
        )
        candidate.traces.append(trace)
        candidate.parsed = profile

        await _emit(
            run,
            callback,
            PipelineStage.EVALUATING,
            f"Evaluating {profile.name}",
            candidate_id=cid,
        )
        candidate.status = CandidateStatus.EVALUATING
        mock_eval = (mock_handlers or {}).get(cid, {}).get("evaluator")
        evaluation, eval_trace = evaluate_candidate(
            run.job_description,
            requirements,
            profile,
            candidate.raw_text,
            client=client,
            mock_response=mock_eval,
        )
        candidate.traces.append(eval_trace)
        candidate.evaluation = evaluation
        candidate.final_score = evaluation.score_0_100
        candidate.status = CandidateStatus.COMPLETE
    except Exception as exc:
        candidate.status = CandidateStatus.NEEDS_MANUAL_REVIEW
        candidate.error = str(exc)
        candidate.traces.append(
            AgentTrace(
                agent="PIPELINE",
                prompt="",
                response_raw="",
                error=str(exc),
            )
        )


async def run_advocate_pass(
    run: ScreeningRun,
    requirements: list[str],
    client: OpenAIClient | None,
    mock_handlers: dict[str, Any] | None,
    callback: ProgressCallback | None,
) -> None:
    ranked = sorted(
        [c for c in run.candidates if c.status == CandidateStatus.COMPLETE],
        key=lambda c: c.final_score,
        reverse=True,
    )
    if not ranked:
        return

    bottom_half = ranked[len(ranked) // 2 :]
    await _emit(
        run,
        callback,
        PipelineStage.ADVOCATING,
        f"Advocate reviewing {len(bottom_half)} bottom-half candidates",
        progress=0.7,
    )

    for candidate in bottom_half:
        if not candidate.parsed or not candidate.evaluation:
            continue
        cid = candidate.candidate_id
        candidate.status = CandidateStatus.ADVOCATING
        mock_adv = (mock_handlers or {}).get(cid, {}).get("advocate")
        advocate, adv_trace = advocate_candidate(
            run.job_description,
            candidate.parsed,
            candidate.evaluation,
            candidate.raw_text,
            client=client,
            mock_response=mock_adv,
        )
        candidate.traces.append(adv_trace)
        candidate.advocate = advocate

        if (
            advocate.recommend_second_look
            and advocate.strength == AdvocateStrength.STRONG
        ):
            candidate.second_look = True
            candidate.evaluation_before_rescore = candidate.evaluation
            candidate.status = CandidateStatus.RESCORING
            await _emit(
                run,
                callback,
                PipelineStage.ADVOCATING,
                f"Re-scoring {candidate.parsed.name} after advocate rescue",
                candidate_id=cid,
            )
            mock_rescore = (mock_handlers or {}).get(cid, {}).get("rescore")
            advocate_brief = json.dumps(advocate.model_dump(), indent=2)
            new_eval, rescore_trace = evaluate_candidate(
                run.job_description,
                requirements,
                candidate.parsed,
                candidate.raw_text,
                advocate_brief=advocate_brief,
                client=client,
                mock_response=mock_rescore,
            )
            candidate.traces.append(rescore_trace)
            candidate.evaluation = new_eval
            candidate.final_score = new_eval.score_0_100

        candidate.status = CandidateStatus.COMPLETE


def rank_candidates(run: ScreeningRun) -> None:
    completed = [
        c
        for c in run.candidates
        if c.status in (CandidateStatus.COMPLETE, CandidateStatus.NEEDS_MANUAL_REVIEW)
    ]
    completed.sort(key=lambda c: c.final_score, reverse=True)
    for idx, candidate in enumerate(completed, start=1):
        candidate.rank = idx


async def run_screening_pipeline(
    run: ScreeningRun,
    *,
    client: OpenAIClient | None = None,
    mock_handlers: dict[str, Any] | None = None,
    progress_callback: ProgressCallback | None = None,
) -> ScreeningRun:
    run.created_at = run.created_at or time.time()
    run.stage = PipelineStage.PARSING
    requirements = run.requirements or extract_requirements_from_jd(run.job_description)
    run.requirements = requirements

    if not run.job_description.strip():
        run.stage = PipelineStage.FAILED
        run.error = "Job description is empty."
        save_run(run)
        return run

    if not run.candidates:
        run.stage = PipelineStage.FAILED
        run.error = "No candidates to screen."
        save_run(run)
        return run

    await _emit(
        run,
        progress_callback,
        PipelineStage.PARSING,
        f"Starting pipeline for {len(run.candidates)} candidates",
        progress=0.05,
    )

    semaphore = asyncio.Semaphore(MAX_CONCURRENCY)

    async def bounded_process(candidate: CandidateResult) -> None:
        async with semaphore:
            await process_candidate(
                run,
                candidate,
                requirements,
                client,
                mock_handlers,
                progress_callback,
            )

    await asyncio.gather(*(bounded_process(c) for c in run.candidates))

    run.stage = PipelineStage.EVALUATING
    await _emit(
        run,
        progress_callback,
        PipelineStage.ADVOCATING,
        "Parser and evaluator complete — starting advocate pass",
        progress=0.6,
    )

    await run_advocate_pass(
        run, requirements, client, mock_handlers, progress_callback
    )

    run.stage = PipelineStage.RANKING
    rank_candidates(run)
    run.stage = PipelineStage.COMPLETE
    run.completed_at = time.time()

    await _emit(
        run,
        progress_callback,
        PipelineStage.COMPLETE,
        f"Screening complete — {len(run.candidates)} candidates ranked",
        progress=1.0,
    )
    save_run(run)
    return run
