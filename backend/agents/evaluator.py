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
)
from backend.openai_client import OpenAIClient, call_with_model


def normalize_evidence(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    normalized = normalized.translate(str.maketrans({"—": "-", "–": "-", "“": '"', "”": '"'}))
    return re.sub(r"\s+", " ", normalized).strip()


def validate_evaluation(
    result: EvaluationResult,
    requirements: list[str],
    raw_text: str,
) -> EvaluationResult:
    returned = [item.requirement for item in result.requirements]
    if returned != requirements:
        raise ValueError(
            "Evaluator must return every requirement exactly once and in the supplied order."
        )

    normalized_resume = normalize_evidence(raw_text)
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
            if item.met == MetStatus.YES:
                raise ValueError(
                    f'Evaluator marked "{item.requirement}" yes without resume evidence.'
                )
        elif normalize_evidence(quote) not in normalized_resume:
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

Key Requirements:
{req_list}

Parsed Profile:
{json.dumps(profile.model_dump(), indent=2)}

Original Resume (quote from this for evidence):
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
