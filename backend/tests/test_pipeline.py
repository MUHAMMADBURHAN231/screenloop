from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from backend.agents.advocate import advocate_candidate
from backend.agents.evaluator import evaluate_candidate, normalize_evidence
from backend.agents.requirements import extract_requirements
from backend.models import CandidateResult, ParsedProfile, ScreeningRun
from backend.orchestrator import run_screening_pipeline
from backend.pdf_extract import extract_requirements_heuristic
from backend.run_pipeline import load_sample_run
from backend.tests.fixtures import (
    SAMPLE_REQUIREMENTS,
    get_mock_handlers,
    get_mock_requirements,
)


@pytest.fixture
def sample_run() -> ScreeningRun:
    run = load_sample_run()
    run.requirements = get_mock_requirements()
    return run


def test_extract_requirements_heuristic_sample_jd():
    jd = (ROOT / "sample_data" / "jd" / "sample_jd.txt").read_text(encoding="utf-8")
    reqs = extract_requirements_heuristic(jd)
    assert len(reqs) == 7
    assert reqs[0].startswith("5+ years")


def test_structured_requirements_one_line_jd():
    one_line = (
        "Looking for a senior recruiter with 5+ years SaaS hiring, Greenhouse ATS, "
        "Boolean search, Staff+ placements, and strong written outreach skills."
    )
    mock = {
        "requirements": [
            "5+ years SaaS hiring experience",
            "Greenhouse ATS experience",
            "Boolean search skills",
            "Staff+ placement track record",
            "Strong written outreach skills",
        ]
    }
    requirements, trace = extract_requirements(
        one_line,
        mock_response=(mock, json.dumps(mock)),
    )
    assert len(requirements) >= 4
    assert trace.agent == "REQUIREMENTS"
    assert trace.parsed is not None
    assert trace.parsed["source"] == "mock"
    assert "REQUIREMENTS" in trace.prompt or "extract" in trace.prompt.casefold()


def test_requirements_fallback_on_model_error():
    jd = (
        "## Requirements\n"
        "- Five years of full-cycle technical recruiting experience\n"
        "- Experience with Greenhouse or Lever ATS platforms\n"
        "- Strong Boolean search and evaluation skills\n"
    )

    class BoomClient:
        def structured_call(self, **kwargs):
            raise RuntimeError("simulated API failure")

    # call_with_model expects OpenAIClient; monkey-patch via allow_model path by
    # raising inside a fake client that implements the methods used.
    from backend.openai_client import OpenAIClient

    client = OpenAIClient.__new__(OpenAIClient)
    client.model = "test"
    client._client = None

    def boom(*args, **kwargs):
        raise RuntimeError("simulated API failure")

    client.structured_call = boom  # type: ignore[method-assign]

    requirements, trace = extract_requirements(jd, client=client, allow_model=True)
    assert len(requirements) >= 3
    assert trace.parsed is not None
    assert trace.parsed["source"] == "fallback"
    assert trace.error
    assert "simulated API failure" in trace.error


def test_requirements_no_model_when_disabled():
    jd = (
        "## Requirements\n"
        "- Five years of full-cycle technical recruiting experience\n"
        "- Experience with Greenhouse or Lever ATS platforms\n"
        "- Strong Boolean search and evaluation skills\n"
    )
    requirements, trace = extract_requirements(jd, allow_model=False)
    assert len(requirements) >= 3
    assert trace.parsed is not None
    assert trace.parsed["source"] == "fallback"


@pytest.mark.asyncio
async def test_pipeline_with_mocks(sample_run: ScreeningRun):
    mocks = get_mock_handlers(sample_run.candidates, sample_run.requirements)
    run = await run_screening_pipeline(sample_run, client=None, mock_handlers=mocks)

    assert run.stage.value == "complete"
    assert all(c.rank for c in run.candidates if c.status.value == "complete")

    rescued = [c for c in run.candidates if c.second_look]
    rescued_ids = {c.candidate_id for c in rescued}
    assert rescued_ids == {
        "09_jordan_blake",
        "10_morgan_lee",
        "11_casey_rivera",
    }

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


@pytest.mark.asyncio
async def test_mock_pipeline_does_not_call_requirements_model(sample_run: ScreeningRun):
    sample_run.requirements = []
    mocks = get_mock_handlers(sample_run.candidates, SAMPLE_REQUIREMENTS)
    run = await run_screening_pipeline(sample_run, client=None, mock_handlers=mocks)
    assert run.requirements == SAMPLE_REQUIREMENTS
    assert run.requirements_trace is not None
    assert run.requirements_trace.parsed is not None
    assert run.requirements_trace.parsed["source"] == "mock"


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


def test_evaluator_grounds_bullet_prefixes_and_split_quotes():
    requirements = [
        "5+ years of full-cycle technical recruiting experience in SaaS or technology companies",
        "Experience with Greenhouse or Lever ATS and sourcing tools (LinkedIn Recruiter, Gem)",
    ]
    resume = (
        "PROFESSIONAL SUMMARY\n"
        "6 years agency recruiting for technology clients. Expert at building high-volume\n"
        "engineering pipelines for SaaS and fintech companies.\n\n"
        "EXPERIENCE\n"
        "Lead Technical Recruiter — TalentBridge Agency\n"
        "- Greenhouse and Lever ATS administration across client accounts\n"
    )
    response = {
        "requirements": [
            {
                "requirement": f"- {requirements[0]}",
                "met": "yes",
                "evidence_quote": (
                    "6 years agency recruiting for technology clients. Expert at building "
                    "high-volume engineering pipelines for SaaS and fintech companies.\n\nLead"
                ),
                "weight": 2.0,
                "note": "Years of SaaS-adjacent recruiting",
            },
            {
                "requirement": f"- {requirements[1]}",
                "met": "yes",
                "evidence_quote": "Greenhouse and Lever ATS administration across client accounts",
                "weight": 1.5,
                "note": "ATS tools present",
            },
        ],
        "score_0_100": 99,
        "verdict_line": "Strong",
        "red_flags": [],
    }
    result, _ = evaluate_candidate(
        "JD",
        requirements,
        ParsedProfile(name="Marcus"),
        resume,
        mock_response=(response, json.dumps(response)),
    )
    assert [row.requirement for row in result.requirements] == requirements
    assert "Lead" not in result.requirements[0].evidence_quote
    assert "6 years agency recruiting" in result.requirements[0].evidence_quote
    assert result.score_0_100 == 100


def test_advocate_demotes_ungrounded_paraphrase():
    profile = ParsedProfile(name="Lisa")
    evaluation = evaluate_candidate(
        "JD",
        ["Five years of experience"],
        profile,
        "Five years recruiting",
        mock_response=(
            {
                "requirements": [
                    {
                        "requirement": "Five years of experience",
                        "met": "partial",
                        "evidence_quote": "Five years recruiting",
                        "weight": 1.0,
                        "note": "ok",
                    }
                ],
                "score_0_100": 50,
                "verdict_line": "Partial",
                "red_flags": [],
            },
            "{}",
        ),
    )[0]
    advocate = {
        "case_for": "Paraphrased case",
        "strength": "strong",
        "overlooked_evidence": [
            "She has made 10 engineering placements, demonstrating delivery."
        ],
        "recommend_second_look": True,
    }
    result, _ = advocate_candidate(
        "JD",
        profile,
        evaluation,
        "Five years recruiting\nPlaced engineers at startups",
        mock_response=(advocate, json.dumps(advocate)),
    )
    assert result.recommend_second_look is False
    assert result.strength.value == "moderate"
    assert result.overlooked_evidence == []


@pytest.mark.asyncio
async def test_advocate_paraphrase_is_demoted_not_fatal(sample_run: ScreeningRun):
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

    assert riley.status.value == "complete"
    assert riley.rank is not None
    assert riley.second_look is False
    assert riley.advocate is not None
    assert riley.advocate.recommend_second_look is False
    assert riley.advocate.overlooked_evidence == []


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
    assert result.requirements_trace is None


def test_mock_handlers_cover_all_sample_candidates(sample_run: ScreeningRun):
    mocks = get_mock_handlers(sample_run.candidates, sample_run.requirements)
    assert len([k for k in mocks if not k.startswith("__")]) == 15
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
    for key, handlers in extended.items():
        if key.startswith("__"):
            continue
        rows = handlers["evaluator"][0]["requirements"]
        assert [row["requirement"] for row in rows] == extended_requirements
        assert rows[-1]["evidence_quote"] == "Not found"
        assert rows[-1]["met"] == "no"
