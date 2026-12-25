import json

import httpx
import psycopg
import pytest

from kummerkasten.config import settings
from kummerkasten.db import open_pool
from kummerkasten.ingest import ingest
from kummerkasten.llm import LanguageModel


@pytest.fixture(scope="session")
def pool():
    try:
        psycopg.connect(settings.database_url, connect_timeout=3).close()
    except psycopg.OperationalError:
        pytest.skip("needs the database: docker compose up -d db")
    with open_pool() as pool:
        ingest(pool)
        yield pool


@pytest.fixture
def scripted_model():
    """A language model that returns the given replies in order and remembers what it was asked."""

    def build(*replies: dict | int):
        asked, queue = [], list(replies)

        def handle(request: httpx.Request) -> httpx.Response:
            asked.append(json.loads(request.content))
            reply = queue.pop(0)
            if isinstance(reply, int):
                return httpx.Response(reply)
            return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(reply)}}]})

        model = LanguageModel(httpx.MockTransport(handle))
        model.asked = asked
        return model

    return build
