"""Client for any server that speaks the OpenAI chat API. Every reply has to fit a Pydantic model."""

import httpx
from pydantic import BaseModel, ValidationError

from .config import settings


class ModelUnavailable(Exception):
    """The language model did not answer, or answered with something unusable."""


class LanguageModel:
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None):
        headers = {"Authorization": f"Bearer {settings.llm_key}"} if settings.llm_key else {}
        self._http = httpx.AsyncClient(
            base_url=settings.llm_url.rstrip("/") + "/",
            headers=headers,
            timeout=settings.llm_timeout,
            transport=transport,
        )

    async def ask[T: BaseModel](self, system: str, user: str, reply: type[T], max_tokens: int = 500) -> T:
        body = {
            "model": settings.llm_model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0,
            "max_tokens": max_tokens,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": reply.__name__, "schema": reply.model_json_schema(), "strict": True},
            },
            **settings.llm_extra,
        }
        try:
            response = await self._http.post("chat/completions", json=body)
            response.raise_for_status()
            return reply.model_validate_json(response.json()["choices"][0]["message"]["content"])
        except (httpx.HTTPError, ValidationError, KeyError, IndexError, ValueError) as error:
            raise ModelUnavailable(type(error).__name__) from error

    async def is_up(self) -> bool:
        try:
            return (await self._http.get("models", timeout=3)).is_success
        except httpx.HTTPError:
            return False

    async def close(self) -> None:
        await self._http.aclose()
