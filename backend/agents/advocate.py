from __future__ import annotations

import json

from backend.agents.prompts import ADVOCATE_SYSTEM
from backend.agents.schemas import ADVOCATE_SCHEMA
from backend.agents.evaluator import ground_evidence_quote, normalize_evidence
from backend.models import (
    AdvocateResult,
    AdvocateStrength,
    AgentExecutionError,
    AgentTrace,
    EvaluationResult,
    ParsedProfile,
)
from backend.openai_client import OpenAIClient, call_with_model


def validate_advocate(result: AdvocateResult, raw_text: str) -> AdvocateResult:
    grounded_quotes: list[str] = []
    for quote in result.overlooked_evidence:
        grounded = ground_evidence_quote(quote, raw_text)
        if grounded and grounded.casefold() != "not found":
            if normalize_evidence(grounded) in normalize_evidence(raw_text):
                grounded_quotes.append(grounded)

    result.overlooked_evidence = grounded_quotes

    # Paraphrased "evidence" is common in live mode — demote instead of failing the run.
    if result.recommend_second_look and not result.overlooked_evidence:
        result.recommend_second_look = False
        if result.strength == AdvocateStrength.STRONG:
            result.strength = AdvocateStrength.MODERATE
    return result


def advocate_candidate(
    job_description: str,
    profile: ParsedProfile,
    evaluation: EvaluationResult,
    raw_text: str,
    *,
    client: OpenAIClient | None = None,
    mock_response: tuple[dict, str] | None = None,
) -> tuple[AdvocateResult, AgentTrace]:
    user = f"""Job Description:
{job_description}

Parsed Profile:
{json.dumps(profile.model_dump(), indent=2)}

Evaluator Score: {evaluation.score_0_100}/100
Verdict: {evaluation.verdict_line}
Red Flags: {', '.join(evaluation.red_flags) or 'None'}

Requirement Breakdown:
{json.dumps([r.model_dump() for r in evaluation.requirements], indent=2)}

Original Resume (overlooked_evidence MUST be contiguous verbatim substrings copied from this text):
{raw_text}

Argue the best case for this candidate. If you cannot quote the resume verbatim, set recommend_second_look to false."""

    prompt = f"{ADVOCATE_SYSTEM}\n\n{user}"
    raw = ""
    parsed_result: AdvocateResult | None = None
    try:
        if mock_response:
            parsed_dict, raw = mock_response
            parsed_result = AdvocateResult.model_validate(parsed_dict)
        else:
            parsed_result, raw = call_with_model(
                AdvocateResult,
                system=ADVOCATE_SYSTEM,
                user=user,
                schema_name="advocate_result",
                schema=ADVOCATE_SCHEMA,
                client=client,
            )
        result = validate_advocate(parsed_result, raw_text)
        trace = AgentTrace(
            agent="ADVOCATE",
            prompt=prompt,
            response_raw=raw,
            parsed=result.model_dump(),
        )
        return result, trace
    except Exception as exc:
        raw = raw or getattr(exc, "raw_response", "")
        trace = AgentTrace(
            agent="ADVOCATE",
            prompt=prompt,
            response_raw=raw,
            parsed=parsed_result.model_dump() if parsed_result else None,
            error=str(exc),
        )
        raise AgentExecutionError(str(exc), trace) from exc
