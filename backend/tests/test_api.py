from __future__ import annotations

import json
import time

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.models import PipelineStage, ScreeningRun
from backend.store import save_run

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
