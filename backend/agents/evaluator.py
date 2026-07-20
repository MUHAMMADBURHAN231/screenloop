from __future__ import annotations

import json

from backend.agents.prompts import EVALUATOR_SYSTEM, RESCORE_EVALUATOR_SYSTEM
from backend.agents.schemas import EVALUATOR_SCHEMA
from backend.models import AgentTrace, EvaluationResult, ParsedProfile
from backend.openai_client import OpenAIClient, call_with_model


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

    if mock_response:
        parsed_dict, raw = mock_response
        result = EvaluationResult.model_validate(parsed_dict)
        trace = AgentTrace(
            agent=agent_name,
            prompt=f"{system}\n\n{user}",
            response_raw=raw,
            parsed=result.model_dump(),
        )
        return result, trace

    result, raw = call_with_model(
        EvaluationResult,
        system=system,
        user=user,
        schema_name="evaluation_result",
        schema=EVALUATOR_SCHEMA,
        client=client,
    )
    trace = AgentTrace(
        agent=agent_name,
        prompt=f"{system}\n\n{user}",
        response_raw=raw,
        parsed=result.model_dump(),
    )
    return result, trace
