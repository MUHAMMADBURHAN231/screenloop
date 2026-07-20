from __future__ import annotations

import json

from backend.agents.prompts import ADVOCATE_SYSTEM
from backend.agents.schemas import ADVOCATE_SCHEMA
from backend.models import AdvocateResult, AgentTrace, EvaluationResult, ParsedProfile
from backend.openai_client import OpenAIClient, call_with_model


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

Original Resume (for quote verification):
{raw_text}

Argue the best case for this candidate."""

    if mock_response:
        parsed_dict, raw = mock_response
        result = AdvocateResult.model_validate(parsed_dict)
        trace = AgentTrace(
            agent="ADVOCATE",
            prompt=f"{ADVOCATE_SYSTEM}\n\n{user}",
            response_raw=raw,
            parsed=result.model_dump(),
        )
        return result, trace

    result, raw = call_with_model(
        AdvocateResult,
        system=ADVOCATE_SYSTEM,
        user=user,
        schema_name="advocate_result",
        schema=ADVOCATE_SCHEMA,
        client=client,
    )
    trace = AgentTrace(
        agent="ADVOCATE",
        prompt=f"{ADVOCATE_SYSTEM}\n\n{user}",
        response_raw=raw,
        parsed=result.model_dump(),
    )
    return result, trace
