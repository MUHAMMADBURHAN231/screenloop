from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from backend.agents.advocate import advocate_candidate
from backend.agents.evaluator import evaluate_candidate, normalize_evidence
from backend.models import CandidateResult, ParsedProfile, ScreeningRun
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
    assert len(reqs) == 7
    assert reqs[0].startswith("5+ years")


@pytest.mark.asyncio
async def test_pipeline_with_mocks(sample_run: ScreeningRun):
    mocks = get_mock_handlers(sample_run.candidates, sample_run.requirements)
    run = await run_screening_pipeline(sample_run, client=None, mock_handlers=mocks)

    assert run.stage.value == "complete"
    assert all(c.rank for c in run.candidates if c.status.value == "complete")

    rescued = [c for c in run.candidates if c.second_look]
    assert len(rescued) >= 1

    for c in rescued:
        assert c.evaluation_before_rescore is not None
        assert c.final_score > c.evaluation_before_rescore.score_0_100
        assert len(c.traces) == 4

    for candidate in run.candidates:
        if not candidate.evaluation:
            continue
        assert [row.requirement for row in candidate.evaluation.requirements] == run.requirements
        for row in candidate.evaluation.requirements:
            if row.evidence_quote != "Not found":
                assert normalize_evidence(row.evidence_quote) in normalize_evidence(
                    candidate.raw_text
                )


def test_evaluator_recomputes_score_and_rejects_fabricated_evidence():
    requirement = "Five years of experience"
    profile = ParsedProfile(name="Candidate")
    response = {
        "requirements": [
            {
                "requirement": requirement,
                "met": "partial",
                "evidence_quote": "Five years recruiting",
                "weight": 2.0,
                "note": "Direct evidence",
            }
        ],
        "score_0_100": 99,
        "verdict_line": "Partial fit",
        "red_flags": [],
    }
    result, _ = evaluate_candidate(
        "JD",
        [requirement],
        profile,
        "Five years recruiting",
        mock_response=(response, json.dumps(response)),
    )
    assert result.score_0_100 == 50

    response["requirements"][0]["evidence_quote"] = "Invented quote"
    with pytest.raises(ValueError, match="not present"):
        evaluate_candidate(
            "JD",
            [requirement],
            profile,
            "Five years recruiting",
            mock_response=(response, json.dumps(response)),
        )

    response["requirements"][0]["evidence_quote"] = ""
    with pytest.raises(ValueError, match="blank evidence"):
        evaluate_candidate(
            "JD",
            [requirement],
            profile,
            "Five years recruiting",
            mock_response=(response, json.dumps(response)),
        )

    advocate = {
        "case_for": "Case",
        "strength": "strong",
        "overlooked_evidence": [""],
        "recommend_second_look": True,
    }
    with pytest.raises(ValueError, match="blank evidence"):
        advocate_candidate(
            "JD",
            profile,
            result,
            "Five years recruiting",
            mock_response=(advocate, json.dumps(advocate)),
        )


@pytest.mark.asyncio
async def test_advocate_failure_is_isolated_and_unranked(sample_run: ScreeningRun):
    mocks = get_mock_handlers(sample_run.candidates, sample_run.requirements)
    broken = {
        "case_for": "Unsupported case",
        "strength": "strong",
        "overlooked_evidence": ["Evidence that does not exist"],
        "recommend_second_look": True,
    }
    mocks["15_riley_morgan"]["advocate"] = (broken, json.dumps(broken))

    run = await run_screening_pipeline(sample_run, mock_handlers=mocks)
    riley = next(c for c in run.candidates if c.candidate_id == "15_riley_morgan")

    assert riley.status.value == "needs_manual_review"
    assert riley.rank is None
    assert "Advocate review failed" in (riley.error or "")
    assert any(c.status.value == "complete" and c.rank for c in run.candidates)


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
    mocks = get_mock_handlers(sample_run.candidates, sample_run.requirements)
    assert len(mocks) == 15
    for candidate in sample_run.candidates:
        parsed, raw = mocks[candidate.candidate_id]["parser"]
        assert json.loads(raw) == parsed
        assert parsed["name"].casefold() in candidate.raw_text.casefold()
    taylor_rows = mocks["12_taylor_brooks"]["evaluator"][0]["requirements"]
    written = next(
        row for row in taylor_rows if "written communication" in row["requirement"].casefold()
    )
    assert written["evidence_quote"] == "Not found"
    assert written["met"] == "no"

    extended_requirements = sample_run.requirements + ["Experience with payroll systems"]
    extended = get_mock_handlers(sample_run.candidates, extended_requirements)
    for handlers in extended.values():
        rows = handlers["evaluator"][0]["requirements"]
        assert [row["requirement"] for row in rows] == extended_requirements
        assert rows[-1]["evidence_quote"] == "Not found"
        assert rows[-1]["met"] == "no"
