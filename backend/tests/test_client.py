"""The real client, but nothing leaves the computer: the network is replaced."""

import httpx
import pytest
from sqlalchemy import select

from app.ai.client import AiError, OpenRouter
from app.ai.shapes import Understood
from app.config import settings
from app.models import AiCall


@pytest.fixture
def network(monkeypatch):
    """Counts the requests, and always gives the same answer."""
    requests = []

    def post(url, **request):
        requests.append(request["json"])
        content = '{"kind": "contract", "search": "bicycle"}'
        data = {
            "choices": [{"message": {"content": content}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20, "cost": 0.00002},
        }
        return httpx.Response(200, json=data, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    return requests


def ask(session, question="Is my bike covered?", purpose="answer"):
    return OpenRouter(session).ask(purpose, "system", question, Understood, question=question)


def test_the_same_request_is_paid_only_once(session, network):
    assert ask(session) == ask(session)
    assert len(network) == 1
    ask(session, "Is my car covered?")
    assert len(network) == 2


def test_the_cost_of_a_call_is_saved(session, network):
    ask(session)
    call = session.scalars(select(AiCall)).one()
    assert (call.tokens_in, call.tokens_out, call.dollars) == (100, 20, 0.00002)


def test_full_reads_have_their_own_limit(session, network, monkeypatch):
    monkeypatch.setattr(settings, "ai_daily_full_reads", 1)
    ask(session, "One", "full_answer")
    with pytest.raises(AiError):
        ask(session, "Two", "full_answer")
    # A first look still works, and so does an answer we already have.
    ask(session, "Two", "answer")
    ask(session, "One", "full_answer")


def test_the_daily_limit_stops_everything(session, network, monkeypatch):
    monkeypatch.setattr(settings, "ai_daily_limit", 0)
    with pytest.raises(AiError):
        ask(session)
    assert network == []
