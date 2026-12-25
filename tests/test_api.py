import json

import pytest
from fastapi.testclient import TestClient

from kummerkasten.api import create_app
from kummerkasten.assistant import Assistant

MCP_HEADERS = {"Accept": "application/json, text/event-stream", "Host": "localhost:8000"}


@pytest.fixture(scope="module")
def client(pool):
    with TestClient(create_app(), base_url="http://localhost:8000") as client:
        yield client


def use(client, model):
    client.app.state.model = model
    client.app.state.assistant = Assistant(client.app.state.pool, model)


def test_ask(client, scripted_model):
    use(client, scripted_model({"answered": True, "answer": "Mindestens 30 Tage.", "sources": [1]}))
    reply = client.post("/api/ask", json={"text": "Wie lange bleibt Gelöschtes im Papierkorb?", "lang": "de"})
    assert reply.status_code == 200
    assert reply.json()["answered"]
    assert "/de/" in reply.json()["sources"][0]["url"]


@pytest.mark.parametrize(
    "body",
    [{"text": "  ", "lang": "de"}, {"text": "x" * 501, "lang": "de"}, {"text": "Hallo?", "lang": "fr"}],
)
def test_bad_questions_are_refused(client, body):
    assert client.post("/api/ask", json=body).status_code == 422


def test_model_down_gives_503(client, scripted_model):
    use(client, scripted_model(500))
    assert client.post("/api/ask", json={"text": "Hello there?", "lang": "en"}).status_code == 503


def test_ticket(client, scripted_model):
    draft = {
        "subject": "Sync stopped",
        "description": "It stopped today.",
        "category": "sync",
        "missing": ["Which device?"],
    }
    use(client, scripted_model(draft))
    reply = client.post("/api/ticket", json={"text": "sync broken since today", "lang": "en"})
    assert reply.json() == draft


def call_tool(client, name, arguments):
    message = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    }
    return client.post("/mcp/", json=message, headers=MCP_HEADERS).json()["result"]


def test_mcp_search_and_read(client):
    result = call_tool(
        client, "search_manual", {"question": "How do I share a file?", "language": "en", "limit": 2}
    )
    assert len(result["content"]) == 2
    page = json.loads(result["content"][0]["text"])["page"]
    text = call_tool(client, "read_manual_page", {"page": page, "language": "en"})["content"][0]["text"]
    assert text.startswith("## ")


def test_mcp_unknown_page_is_an_error(client):
    assert call_tool(client, "read_manual_page", {"page": "nope", "language": "en"})["isError"]


def test_mcp_refuses_unknown_hosts(client):
    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    reply = client.post("/mcp/", json=message, headers=MCP_HEADERS | {"Host": "evil.example"})
    assert reply.status_code == 421
