from __future__ import annotations

import json
import time
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.models import AgentTrace, PipelineStage, ScreeningRun
from backend.store import get_run, save_run
from backend.tests.fixtures import SAMPLE_REQUIREMENTS

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "model" in data


def test_sample_jd():
    response = client.get("/api/sample/jd")
    assert response.status_code == 200
    data = response.json()
    assert "job_description" in data
    assert len(data["requirements"]) >= 3
    assert data.get("source") == "heuristic"


def test_sample_resumes_list():
    response = client.get("/api/sample/resumes")
    assert response.status_code == 200
    assert len(response.json()["resumes"]) == 15


def test_create_run_empty_jd():
    response = client.post(
        "/api/runs",
        data={"job_description": "", "use_sample": "true"},
    )
    assert response.status_code in (400, 422)


def test_demo_run_ignores_custom_requirements_override():
    with (
        patch("backend.main.DEMO_MODE", True),
        patch("backend.main.run_screening_pipeline", new_callable=AsyncMock),
    ):
        response = client.post(
            "/api/runs",
            data={
                "job_description": "Custom non-bulleted job description",
                "use_sample": "true",
                "requirements": json.dumps(["One junk requirement"]),
            },
        )

    assert response.status_code == 200
    run = get_run(response.json()["run_id"])
    assert run is not None
    assert run.requirements == SAMPLE_REQUIREMENTS


def test_requirements_preview_demo_mode_uses_fallback():
    with patch("backend.main.DEMO_MODE", True):
        response = client.post(
            "/api/requirements/preview",
            json={
                "job_description": (
                    "## Requirements\n"
                    "- Five years of full-cycle technical recruiting experience\n"
                    "- Experience with Greenhouse or Lever ATS platforms\n"
                    "- Strong Boolean search and evaluation skills\n"
                )
            },
        )
    assert response.status_code == 200
    data = response.json()
    assert len(data["requirements"]) >= 3
    assert data["source"] == "fallback"
    assert data["demo_mode"] is True


def test_requirements_preview_live_mode_uses_structured():
    one_line = (
        "Need a recruiter with 5+ years SaaS hiring, Greenhouse, Boolean search, "
        "and Staff+ placements."
    )
    fake_reqs = [
        "5+ years SaaS hiring",
        "Greenhouse experience",
        "Boolean search skills",
        "Staff+ placements",
    ]
    fake_trace = AgentTrace(
        agent="REQUIREMENTS",
        prompt="test",
        response_raw=json.dumps({"requirements": fake_reqs}),
        parsed={"source": "structured", "requirements": fake_reqs},
    )
    with (
        patch("backend.main.DEMO_MODE", False),
        patch(
            "backend.main.extract_requirements",
            return_value=(fake_reqs, fake_trace),
        ),
    ):
        response = client.post(
            "/api/requirements/preview",
            json={"job_description": one_line},
        )
    assert response.status_code == 200
    data = response.json()
    assert data["requirements"] == fake_reqs
    assert data["source"] == "structured"
    assert data["demo_mode"] is False
    assert data["trace"]["agent"] == "REQUIREMENTS"


def test_failed_sse_run_emits_terminal_failure():
    run = ScreeningRun(
        run_id="failed-sse-test",
        job_description="Test",
        stage=PipelineStage.FAILED,
        created_at=time.time(),
        completed_at=time.time(),
        error="Injected failure",
    )
    save_run(run)

    response = client.get(f"/api/runs/{run.run_id}/events")

    assert response.status_code == 200
    assert '"stage": "failed"' in response.text
    assert "Injected failure" in response.text
