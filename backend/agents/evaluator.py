from __future__ import annotations

import json
import re
import unicodedata

from backend.agents.prompts import EVALUATOR_SYSTEM, RESCORE_EVALUATOR_SYSTEM
from backend.agents.schemas import EVALUATOR_SCHEMA
from backend.models import (
    AgentExecutionError,
    AgentTrace,
    EvaluationResult,
    MetStatus,
    ParsedProfile,
    RequirementScore,
)
from backend.openai_client import OpenAIClient, call_with_model


BULLET_PREFIX_RE = re.compile(r"^(?:[-•*]|\d+[.)])\s+")


def normalize_evidence(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    normalized = normalized.translate(str.maketrans({"—": "-", "–": "-", "“": '"', "”": '"'}))
    return re.sub(r"\s+", " ", normalized).strip()


def clean_requirement_label(value: str) -> str:
    return BULLET_PREFIX_RE.sub("", value.strip()).strip()


def ground_evidence_quote(quote: str, raw_text: str) -> str | None:
    """Return a resume-grounded quote, repairing common live-model drift."""
    stripped = quote.strip()
    if not stripped:
        return None
    if stripped.casefold() == "not found":
        return "Not found"

    n_resume = normalize_evidence(raw_text)
    n_quote = normalize_evidence(stripped)
    if n_quote in n_resume:
        return stripped

    tokens = n_quote.split()
    for end in range(len(tokens), 3, -1):
        candidate = " ".join(tokens[:end])
        if len(candidate) < 20:
            break
        if candidate not in n_resume:
            continue
        for line in raw_text.splitlines():
            line_stripped = line.strip()
            if not line_stripped:
                continue
            n_line = normalize_evidence(line_stripped)
            if candidate in n_line or n_line in candidate:
                return line_stripped
        # Multi-line contiguous block match
        lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
        for i in range(len(lines)):
            for j in range(i, min(i + 3, len(lines))):
                block = " ".join(lines[i : j + 1])
                if candidate in normalize_evidence(block):
                    return " ".join(lines[i : j + 1])
        return candidate

    # Token-overlap fallback: pick the densest resume line.
    quote_tokens = set(tokens)
    best_line = ""
    best_overlap = 0
    for line in raw_text.splitlines():
        line_stripped = line.strip()
        if len(line_stripped) < 20:
            continue
        overlap = len(quote_tokens & set(normalize_evidence(line_stripped).split()))
        if overlap > best_overlap:
            best_overlap = overlap
            best_line = line_stripped
    if best_line and best_overlap >= max(4, min(6, len(quote_tokens) // 3)):
        return best_line
    return None


def align_requirement_rows(
    rows: list[RequirementScore],
    requirements: list[str],
) -> list[RequirementScore]:
    """Map model rows onto the canonical requirement list (order + bullet cleanup)."""
    unused = list(rows)
    aligned: list[RequirementScore] = []

    for requirement in requirements:
        target = normalize_evidence(requirement)
        match_idx = None
        for idx, row in enumerate(unused):
            label = normalize_evidence(clean_requirement_label(row.requirement))
            if label == target:
                match_idx = idx
                break
        if match_idx is None:
            raise ValueError(
                "Evaluator must return every requirement exactly once and in the supplied order."
            )
        row = unused.pop(match_idx)
        row.requirement = requirement
        aligned.append(row)

    if unused:
        raise ValueError(
            "Evaluator must return every requirement exactly once and in the supplied order."
        )
    return aligned


def validate_evaluation(
    result: EvaluationResult,
    requirements: list[str],
    raw_text: str,
) -> EvaluationResult:
    result.requirements = align_requirement_rows(result.requirements, requirements)

    points = {MetStatus.YES: 100, MetStatus.PARTIAL: 50, MetStatus.NO: 0}
    weighted_points = 0.0
    total_weight = 0.0

    for item in result.requirements:
        quote = item.evidence_quote.strip()
        if not quote:
            raise ValueError(
                f'Evaluator returned blank evidence for "{item.requirement}".'
            )
        if quote.casefold() == "not found":
            item.evidence_quote = "Not found"
            if item.met == MetStatus.YES:
                raise ValueError(
                    f'Evaluator marked "{item.requirement}" yes without resume evidence.'
                )
        else:
            grounded = ground_evidence_quote(quote, raw_text)
            if grounded is None:
                raise ValueError(
                    f'Evidence quote for "{item.requirement}" is not present in the resume.'
                )
            if grounded.casefold() == "not found":
                item.evidence_quote = "Not found"
                if item.met == MetStatus.YES:
                    raise ValueError(
                        f'Evaluator marked "{item.requirement}" yes without resume evidence.'
                    )
            else:
                item.evidence_quote = grounded
                if normalize_evidence(grounded) not in normalize_evidence(raw_text):
                    raise ValueError(
                        f'Evidence quote for "{item.requirement}" is not present in the resume.'
                    )
        weighted_points += item.weight * points[item.met]
        total_weight += item.weight

    if total_weight == 0:
        raise ValueError("Evaluator returned zero total requirement weight.")
    result.score_0_100 = round(weighted_points / total_weight)
    return result


def evaluate_candidate(
    job_description: str,
    requirements: list[str],
    profile: ParsedProfile,
    raw_text: str,
    *,
    advocate_brief: str | None = None,
    client: OpenAIClient | None = None,
    mock_response: tuple[dict, str] | None = None,
) -> tuple[EvaluationResult, AgentTrace]:
    system = RESCORE_EVALUATOR_SYSTEM if advocate_brief else EVALUATOR_SYSTEM
    req_list = "\n".join(f"- {r}" for r in requirements)

    advocate_section = ""
    if advocate_brief:
        advocate_section = f"\n\nADVOCATE BRIEF (consider fairly):\n{advocate_brief}"

    user = f"""Job Description:
{job_description}

Key Requirements (copy each requirement string EXACTLY — no leading dashes):
{req_list}

Parsed Profile:
{json.dumps(profile.model_dump(), indent=2)}

Original Resume (evidence_quote MUST be a contiguous verbatim substring of this text, or "Not found"):
{raw_text}{advocate_section}

Evaluate this candidate against each requirement."""

    agent_name = "EVALUATOR_RESCORE" if advocate_brief else "EVALUATOR"
    prompt = f"{system}\n\n{user}"
    raw = ""
    parsed_result: EvaluationResult | None = None
    try:
        if mock_response:
            parsed_dict, raw = mock_response
            parsed_result = EvaluationResult.model_validate(parsed_dict)
        else:
            parsed_result, raw = call_with_model(
                EvaluationResult,
                system=system,
                user=user,
                schema_name="evaluation_result",
                schema=EVALUATOR_SCHEMA,
                client=client,
            )
        result = validate_evaluation(parsed_result, requirements, raw_text)
        trace = AgentTrace(
            agent=agent_name,
            prompt=prompt,
            response_raw=raw,
            parsed=result.model_dump(),
        )
        return result, trace
    except Exception as exc:
        raw = raw or getattr(exc, "raw_response", "")
        trace = AgentTrace(
            agent=agent_name,
            prompt=prompt,
            response_raw=raw,
            parsed=parsed_result.model_dump() if parsed_result else None,
            error=str(exc),
        )
        raise AgentExecutionError(str(exc), trace) from exc
