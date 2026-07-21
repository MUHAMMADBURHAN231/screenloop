from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent.parent
SAMPLE_DATA_DIR = ROOT_DIR / "sample_data"
RUNS_DIR = Path(__file__).resolve().parent / "runs"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.6-sol")
BACKEND_PORT = int(os.getenv("BACKEND_PORT", "8000"))
MAX_CONCURRENCY = int(os.getenv("MAX_CONCURRENCY", "5"))
API_TIMEOUT_SECONDS = int(os.getenv("API_TIMEOUT_SECONDS", "120"))

RUNS_DIR.mkdir(parents=True, exist_ok=True)
