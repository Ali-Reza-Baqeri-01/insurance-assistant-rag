"""Talks to the AI service. Everything else in the app uses the small "Ai" interface below."""

import hashlib
import json
import time
from datetime import UTC, datetime, timedelta
from typing import Protocol, TypeVar

import httpx
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.shapes import Shape
from app.config import settings
from app.models import AiCall

S = TypeVar("S", bound=Shape)

# These read every document.
FULL_READS = ("full_answer", "suggest")
KEEP_ANSWERS = timedelta(days=7)


class AiError(Exception):
    """The AI service did not give a usable answer."""


class Ai(Protocol):
    """Anything that can answer: OpenRouter, the samples, or a fake one in the tests."""

    embedding_model: str

    def ask(self, purpose: str, system: str, user: str, shape: type[S], question: str) -> S: ...

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class OpenRouter:
    def __init__(self, session: Session):
        self.session = session
        self.embedding_model = settings.embedding_model

    def ask(self, purpose: str, system: str, user: str, shape: type[S], question: str) -> S:
        body = {
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": 4000,
            # Sorting a question is easy. Reading rules needs a little thinking.
            "reasoning": {"effort": "none" if purpose == "understand" else "medium"},
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": purpose, "strict": True, "schema": shape.model_json_schema()},
            },
            "provider": {
                # Only providers that support the fixed shape and do not keep our data.
                "require_parameters": True,
                "data_collection": "deny",
                # The most we accept to pay, in dollars for 1 million tokens.
                "max_price": {"prompt": 0.12, "completion": 0.6},
            },
        }
        # The request holds the question, the rules and the approved answers. If one of them changes, the hash changes.
        request_hash = hashlib.sha256(json.dumps([settings.ai_model, body], sort_keys=True).encode()).hexdigest()
        if saved := self._saved_answer(request_hash):
            return shape.model_validate_json(saved)

        data, call = self._call(purpose, settings.ai_model, "chat/completions", body)
        try:
            text = data["choices"][0]["message"]["content"]
            answer = shape.model_validate_json(text)
        except (KeyError, IndexError, TypeError, ValidationError) as error:
            raise AiError("The AI answer has the wrong shape") from error
        call.request_hash, call.saved_answer = request_hash, text
        self.session.commit()
        return answer

    def embed(self, texts: list[str]) -> list[list[float]]:
        data, _ = self._call(
            "embed", settings.embedding_model, "embeddings", {"input": texts, "provider": {"data_collection": "deny"}}
        )
        try:
            rows = sorted(data["data"], key=lambda row: row["index"])
            return [row["embedding"] for row in rows]
        except (KeyError, TypeError) as error:
            raise AiError("The AI service sent no vectors") from error

    def _saved_answer(self, request_hash: str) -> str | None:
        newest_first = select(AiCall.saved_answer).order_by(AiCall.id.desc()).limit(1)
        since = datetime.now(UTC) - KEEP_ANSWERS
        return self.session.scalar(newest_first.where(AiCall.request_hash == request_hash, AiCall.created_at > since))

    def _call(self, purpose: str, model: str, path: str, body: dict) -> tuple[dict, AiCall]:
        self._stop_at_daily_limit(purpose)
        started, problem, usage = time.monotonic(), None, {}
        try:
            response = httpx.post(
                f"https://openrouter.ai/api/v1/{path}",
                json={"model": model, **body},
                headers={"Authorization": f"Bearer {settings.openrouter_api_key}"},
                timeout=60,
            )
            response.raise_for_status()
            data = response.json()
            usage = data.get("usage") or {}
        except (httpx.HTTPError, ValueError) as error:
            problem = type(error).__name__
            raise AiError(f"The AI service failed: {problem}") from error
        finally:
            spent = round((time.monotonic() - started) * 1000)
            call = AiCall(
                purpose=purpose,
                model=model,
                milliseconds=spent,
                error=problem,
                tokens_in=usage.get("prompt_tokens") or 0,
                tokens_out=usage.get("completion_tokens") or 0,
                dollars=usage.get("cost") or 0,
            )
            self.session.add(call)
            self.session.commit()
        return data, call

    def _stop_at_daily_limit(self, purpose: str) -> None:
        since = datetime.now(UTC) - timedelta(hours=24)
        calls = select(func.count()).select_from(AiCall).where(AiCall.created_at > since)
        if self.session.scalar(calls) >= settings.ai_daily_limit:
            raise AiError("The daily limit of AI calls is reached")
        if purpose in FULL_READS:
            if self.session.scalar(calls.where(AiCall.purpose.in_(FULL_READS))) >= settings.ai_daily_full_reads:
                raise AiError("The daily limit for reading all the documents is reached")
