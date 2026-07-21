from __future__ import annotations

from backend.agents.prompts import REQUIREMENTS_SYSTEM
from backend.agents.schemas import REQUIREMENTS_SCHEMA
from backend.models import AgentTrace, RequirementExtraction
from backend.openai_client import OpenAIClient, call_with_model
from backend.pdf_extract import extract_requirements_heuristic


def _normalize_requirements(requirements: list[str]) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()
    for item in requirements:
        text = " ".join(str(item).split()).strip()
        if len(text) < 8:
            continue
        key = text.casefold()
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(text)
    return cleaned[:12]


def extract_requirements(
    jd_text: str,
    *,
    client: OpenAIClient | None = None,
    mock_response: tuple[dict, str] | None = None,
    allow_model: bool = True,
) -> tuple[list[str], AgentTrace]:
    """Extract JD requirements via structured GPT call, with heuristic fallback.

    This is preprocessing for the three screening agents — not a fourth product agent.
    """
    user = f"Job description:\n\n{jd_text}"
    prompt = f"{REQUIREMENTS_SYSTEM}\n\n{user}"
    raw = ""
    model_error: str | None = None

    if mock_response is not None:
        parsed_dict, raw = mock_response
        result = RequirementExtraction.model_validate(parsed_dict)
        requirements = _normalize_requirements(result.requirements)
        if not requirements:
            raise ValueError("Requirement extraction mock returned no usable requirements.")
        trace = AgentTrace(
            agent="REQUIREMENTS",
            prompt=prompt,
            response_raw=raw,
            parsed={"source": "mock", "requirements": requirements},
        )
        return requirements, trace

    if allow_model:
        try:
            result, raw = call_with_model(
                RequirementExtraction,
                system=REQUIREMENTS_SYSTEM,
                user=user,
                schema_name="requirement_extraction",
                schema=REQUIREMENTS_SCHEMA,
                client=client,
            )
            requirements = _normalize_requirements(result.requirements)
            if requirements:
                trace = AgentTrace(
                    agent="REQUIREMENTS",
                    prompt=prompt,
                    response_raw=raw,
                    parsed={"source": "structured", "requirements": requirements},
                )
                return requirements, trace
            model_error = "Structured extraction returned no usable requirements."
        except Exception as exc:
            raw = getattr(exc, "raw_response", "") or raw
            model_error = str(exc)

    fallback = _normalize_requirements(extract_requirements_heuristic(jd_text))
    if not fallback:
        fallback = [
            "Relevant experience matching the job description",
            "Core skills described in the job description",
            "Communication and collaboration ability",
        ]
    trace = AgentTrace(
        agent="REQUIREMENTS",
        prompt=prompt,
        response_raw=raw,
        parsed={"source": "fallback", "requirements": fallback},
        error=model_error,
    )
    return fallback, trace
