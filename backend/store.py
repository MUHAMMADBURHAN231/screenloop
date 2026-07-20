from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from threading import Lock

from backend.config import RUNS_DIR
from backend.models import ProgressEvent, ScreeningRun

_lock = Lock()
_runs: dict[str, ScreeningRun] = {}


def create_run_id() -> str:
    return str(uuid.uuid4())[:8]


def save_run(run: ScreeningRun) -> Path:
    path = RUNS_DIR / f"{run.run_id}.json"
    with _lock:
        path.write_text(run.model_dump_json(indent=2), encoding="utf-8")
        _runs[run.run_id] = run
    return path


def get_run(run_id: str) -> ScreeningRun | None:
    with _lock:
        if run_id in _runs:
            return _runs[run_id]
    path = RUNS_DIR / f"{run_id}.json"
    if not path.exists():
        return None
    run = ScreeningRun.model_validate_json(path.read_text(encoding="utf-8"))
    with _lock:
        _runs[run_id] = run
    return run


def list_runs() -> list[str]:
    return [p.stem for p in RUNS_DIR.glob("*.json")]


def add_event(run: ScreeningRun, event: ProgressEvent) -> None:
    event.timestamp = event.timestamp or time.time()
    run.events.append(event)
    save_run(run)


def load_run_from_disk(run_id: str) -> ScreeningRun | None:
    path = RUNS_DIR / f"{run_id}.json"
    if not path.exists():
        return None
    return ScreeningRun.model_validate_json(path.read_text(encoding="utf-8"))
