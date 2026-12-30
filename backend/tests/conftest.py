"""The tests use their own database, and never call the real AI."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.client import AiError
from app.ai.samples import SampleAi
from app.ai.shapes import Draft, Understood
from app.db import get_session
from app.main import app
from app.models import Client
from app.routes.shared import get_ai
from app.search import make_missing_vectors
from tests.database import new_database


class FakeAi(SampleAi):
    """Gives the answers that a test prepared, one after the other. It remembers what it was sent."""

    def __init__(self):
        self.answers: list[Draft | AiError] = []
        self.kind = "contract"
        self.sent: list[str] = []
        self.is_down = False

    def ask(self, purpose, system, user, shape, question):
        self.sent.append(user)
        if self.is_down:
            raise AiError("down")
        if shape is Understood:
            return Understood(kind=self.kind, search=question)
        answer = self.answers.pop(0)
        if isinstance(answer, AiError):
            raise answer
        return answer

    def embed(self, texts):
        self.sent.extend(texts)
        if self.is_down:
            raise AiError("down")
        return super().embed(texts)


@pytest.fixture(scope="session")
def engine():
    engine = new_database("insurance_test")
    with Session(engine) as session:
        make_missing_vectors(session, SampleAi())
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    """Each test works in a transaction that is undone at the end, even after a commit."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def ai():
    return FakeAi()


@pytest.fixture
def api(session, ai):
    """The app without a server. TestClient calls the routes directly."""
    app.dependency_overrides = {get_session: lambda: session, get_ai: lambda: ai}
    # Without "with", the start-up code does not run. The tests do not need it.
    yield TestClient(app)
    app.dependency_overrides = {}


@pytest.fixture
def clients(session):
    return {name: session.get(Client, name) for name in ("giulia", "lena", "marco", "ana")}
