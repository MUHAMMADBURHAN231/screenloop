from __future__ import annotations

from backend.agents.prompts import PARSER_SYSTEM
from backend.agents.schemas import PARSER_SCHEMA
from backend.models import AgentExecutionError, AgentTrace, ParsedProfile
from backend.openai_client import OpenAIClient, call_with_model


def parse_resume(
    raw_text: str,
    *,
    client: OpenAIClient | None = None,
    mock_response: tuple[dict, str] | None = None,
) -> tuple[ParsedProfile, AgentTrace]:
    user = f"Resume text:\n\n{raw_text}"
    prompt = f"{PARSER_SYSTEM}\n\n{user}"
    raw = ""
    try:
        if mock_response:
            parsed_dict, raw = mock_response
            profile = ParsedProfile.model_validate(parsed_dict)
        else:
            profile, raw = call_with_model(
                ParsedProfile,
                system=PARSER_SYSTEM,
                user=user,
                schema_name="parsed_profile",
                schema=PARSER_SCHEMA,
                client=client,
            )
        trace = AgentTrace(
            agent="PARSER",
            prompt=prompt,
            response_raw=raw,
            parsed=profile.model_dump(),
        )
        return profile, trace
    except Exception as exc:
        raw = raw or getattr(exc, "raw_response", "")
        trace = AgentTrace(
            agent="PARSER",
            prompt=prompt,
            response_raw=raw,
            error=str(exc),
        )
        raise AgentExecutionError(str(exc), trace) from exc
