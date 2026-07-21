#!/usr/bin/env python3
"""CLI entry point for ScreenLoop pipeline."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.config import SAMPLE_DATA_DIR
from backend.models import CandidateResult, ScreeningRun
from backend.openai_client import OpenAIClient
from backend.orchestrator import run_screening_pipeline
from backend.pdf_extract import extract_requirements_from_jd, extract_text_from_path
from backend.store import create_run_id, save_run


def load_sample_run() -> ScreeningRun:
    jd_path = SAMPLE_DATA_DIR / "jd" / "sample_jd.txt"
    jd_text = jd_path.read_text(encoding="utf-8")
    candidates: list[CandidateResult] = []
    for path in sorted((SAMPLE_DATA_DIR / "resumes").glob("*.txt")):
        candidates.append(
            CandidateResult(
                candidate_id=path.stem,
                filename=path.name,
                raw_text=path.read_text(encoding="utf-8"),
            )
        )
    return ScreeningRun(
        run_id=create_run_id(),
        job_description=jd_text,
        requirements=extract_requirements_from_jd(jd_text),
        candidates=candidates,
    )


def print_results(run: ScreeningRun) -> None:
    print("\n" + "=" * 70)
    print(f"ScreenLoop Results — Run {run.run_id}")
    print("=" * 70)
    ranked = sorted(
        [c for c in run.candidates if c.rank],
        key=lambda c: c.rank or 999,
    )
    print(f"\n{'Rank':<6}{'Name':<25}{'Score':<8}{'Verdict':<30}{'2nd Look'}")
    print("-" * 70)
    for c in ranked:
        name = c.parsed.name if c.parsed else c.filename
        verdict = (c.evaluation.verdict_line if c.evaluation else "—")[:28]
        second = "YES" if c.second_look else ""
        print(f"{c.rank:<6}{name:<25}{c.final_score:<8}{verdict:<30}{second}")

    rescued = [c for c in ranked if c.second_look]
    if rescued:
        print(f"\n*** ADVOCATE RESCUE: {len(rescued)} candidate(s) flagged for second look ***")
        for c in rescued:
            name = c.parsed.name if c.parsed else c.filename
            before = c.evaluation_before_rescore.score_0_100 if c.evaluation_before_rescore else "?"
            print(f"  {name}: {before} -> {c.final_score}")
            if c.advocate:
                print(f"    Case: {c.advocate.case_for[:120]}...")


async def main() -> int:
    parser = argparse.ArgumentParser(description="ScreenLoop CLI pipeline")
    parser.add_argument("--sample", action="store_true", help="Use bundled sample data")
    parser.add_argument("--jd", type=Path, help="Path to job description file")
    parser.add_argument("--resumes", type=Path, nargs="+", help="Resume file paths")
    parser.add_argument("--mock", action="store_true", help="Use mock responses (no API calls)")
    args = parser.parse_args()

    if args.sample:
        run = load_sample_run()
    elif args.jd and args.resumes:
        jd_text = args.jd.read_text(encoding="utf-8")
        candidates = []
        for path in args.resumes:
            candidates.append(
                CandidateResult(
                    candidate_id=path.stem,
                    filename=path.name,
                    raw_text=extract_text_from_path(path),
                )
            )
        run = ScreeningRun(
            run_id=create_run_id(),
            job_description=jd_text,
            requirements=extract_requirements_from_jd(jd_text),
            candidates=candidates,
        )
    else:
        parser.print_help()
        return 1

    print(f"Screening {len(run.candidates)} candidates...")

    mock_handlers = None
    client = None
    if args.mock:
        from backend.tests.fixtures import get_mock_handlers

        mock_handlers = get_mock_handlers(run.candidates, run.requirements)
    else:
        client = OpenAIClient()

    await run_screening_pipeline(run, client=client, mock_handlers=mock_handlers)
    save_run(run)
    print_results(run)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
