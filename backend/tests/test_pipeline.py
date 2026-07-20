from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from backend.models import CandidateResult, ScreeningRun
from backend.orchestrator import run_screening_pipeline
from backend.pdf_extract import extract_requirements_from_jd
from backend.run_pipeline import load_sample_run
from backend.tests.fixtures import get_mock_handlers


@pytest.fixture
def sample_run() -> ScreeningRun:
    return load_sample_run()


def test_extract_requirements():
    jd = (ROOT / "sample_data" / "jd" / "sample_jd.txt").read_text(encoding="utf-8")
    reqs = extract_requirements_from_jd(jd)
    assert len(reqs) >= 3
    assert any("recruiting" in r.lower() for r in reqs)


@pytest.mark.asyncio
async def test_pipeline_with_mocks(sample_run: ScreeningRun):
    mocks = get_mock_handlers(sample_run.candidates)
    run = await run_screening_pipeline(sample_run, client=None, mock_handlers=mocks)

    assert run.stage.value == "complete"
    assert all(c.rank for c in run.candidates if c.status.value == "complete")

    rescued = [c for c in run.candidates if c.second_look]
    assert len(rescued) >= 1

    for c in rescued:
        assert c.evaluation_before_rescore is not None
        assert c.final_score > c.evaluation_before_rescore.score_0_100


@pytest.mark.asyncio
async def test_empty_jd_fails():
    run = ScreeningRun(
        run_id="test",
        job_description="",
        candidates=[
            CandidateResult(candidate_id="1", filename="a.txt", raw_text="test")
        ],
    )
    result = await run_screening_pipeline(run, mock_handlers={})
    assert result.error == "Job description is empty."


def test_mock_handlers_cover_all_sample_candidates(sample_run: ScreeningRun):
    mocks = get_mock_handlers(sample_run.candidates)
    assert len(mocks) == 15
