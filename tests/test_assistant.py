import asyncio

import pytest

from kummerkasten.assistant import Assistant
from kummerkasten.llm import ModelUnavailable

QUESTION = "How long are deleted files kept in the trash bin?"
GOOD = {"answered": True, "answer": "At least 30 days.", "sources": [1]}
INVENTED = {"answered": True, "answer": "Exactly 4711 days.", "sources": [1]}
UNKNOWN = {"answered": False, "answer": "", "sources": []}


def ask(pool, model):
    return asyncio.run(Assistant(pool, model).answer(QUESTION, "en"))


def test_answer_comes_with_its_source(pool, scripted_model):
    reply = ask(pool, scripted_model(GOOD))
    assert reply.answered
    assert reply.sources[0].page == "files/deleted_file_management"
    assert reply.sources[0].url.startswith("https://docs.nextcloud.com/")


def test_bad_answer_gets_one_more_try(pool, scripted_model):
    model = scripted_model(INVENTED, GOOD)
    assert ask(pool, model).answer == "At least 30 days."
    assert "4711" in model.asked[1]["messages"][1]["content"]


def test_two_bad_answers_become_i_dont_know(pool, scripted_model):
    reply = ask(pool, scripted_model(INVENTED, INVENTED))
    assert not reply.answered
    assert reply.answer == ""
    assert len(reply.related) == 3


def test_not_knowing_does_not_retry(pool, scripted_model):
    model = scripted_model(UNKNOWN)
    assert not ask(pool, model).answered
    assert len(model.asked) == 1


def test_model_failure_is_reported(pool, scripted_model):
    with pytest.raises(ModelUnavailable):
        ask(pool, scripted_model(500))
