from __future__ import annotations

import json
import re
import time
from typing import Any, Callable, TypeVar

from openai import OpenAI
from pydantic import BaseModel, ValidationError

from backend.config import API_TIMEOUT_SECONDS, OPENAI_API_KEY, OPENAI_MODEL

T = TypeVar("T", bound=BaseModel)

FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


class ModelOutputError(ValueError):
    def __init__(self, message: str, raw_response: str = "") -> None:
        super().__init__(message)
        self.raw_response = raw_response


def strip_fences(text: str) -> str:
    return FENCE_RE.sub("", text.strip()).strip()


def parse_json_response(text: str) -> dict[str, Any]:
    cleaned = strip_fences(text)
    return json.loads(cleaned)


class OpenAIClient:
    """Defensive OpenAI client with structured JSON output."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        client: OpenAI | None = None,
    ) -> None:
        self.model = model or OPENAI_MODEL
        self._client = client or OpenAI(
            api_key=api_key or OPENAI_API_KEY,
            timeout=API_TIMEOUT_SECONDS,
        )

    def structured_call(
        self,
        *,
        system: str,
        user: str,
        schema_name: str,
        schema: dict[str, Any],
        retries: int = 1,
    ) -> tuple[dict[str, Any], str]:
        last_error: Exception | None = None
        raw = ""

        for attempt in range(retries + 1):
            try:
                response = self._client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": schema_name,
                            "strict": True,
                            "schema": schema,
                        },
                    },
                )
                raw = response.choices[0].message.content or ""
                parsed = parse_json_response(raw)
                return parsed, raw
            except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
                last_error = exc
                if attempt < retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise ModelOutputError(
                    f"Failed to parse model response: {exc}", raw
                ) from exc
            except Exception as exc:
                last_error = exc
                if attempt < retries and _is_retryable(exc):
                    time.sleep(min(2.0 * (attempt + 1), 10.0))
                    continue
                raise

        raise ValueError(f"OpenAI call failed: {last_error}")


def _is_retryable(exc: Exception) -> bool:
    name = type(exc).__name__.lower()
    text = str(exc).lower()
    return any(
        token in name or token in text
        for token in ("rate", "timeout", "connection", "server", "503", "429")
    )


def call_with_model(
    model_cls: type[T],
    *,
    system: str,
    user: str,
    schema_name: str,
    schema: dict[str, Any],
    client: OpenAIClient | None = None,
) -> tuple[T, str]:
    openai_client = client or OpenAIClient()
    raw_attempts: list[str] = []
    last_error: Exception | None = None

    for attempt in range(2):
        try:
            parsed, raw = openai_client.structured_call(
                system=system,
                user=user,
                schema_name=schema_name,
                schema=schema,
                retries=0,
            )
            raw_attempts.append(raw)
            model = model_cls.model_validate(parsed)
            return model, "\n\n--- retry ---\n\n".join(raw_attempts)
        except ModelOutputError as exc:
            last_error = exc
            if exc.raw_response:
                raw_attempts.append(exc.raw_response)
        except ValidationError as exc:
            last_error = exc
        except Exception as exc:
            last_error = exc
            if not _is_retryable(exc):
                raise
        if attempt == 0:
            time.sleep(0.5)

    raise ModelOutputError(
        f"Model output remained invalid after one retry: {last_error}",
        "\n\n--- retry ---\n\n".join(raw_attempts),
    ) from last_error


MockFn = Callable[..., tuple[dict[str, Any], str]]
