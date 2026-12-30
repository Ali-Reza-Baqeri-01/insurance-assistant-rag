"""Small parts that several routes need."""

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.ai.client import Ai, OpenRouter
from app.ai.samples import SampleAi
from app.config import settings
from app.db import get_session
from app.models import Client
from app.schemas import ClientName


def get_ai(session: Session = Depends(get_session)) -> Ai:
    """The real AI if there is a key. If not, the sample answers."""
    return OpenRouter(session) if settings.openrouter_api_key else SampleAi()


def get_me(x_demo_client: str = Header("giulia"), session: Session = Depends(get_session)) -> Client:
    """Who is asking. The demo has no login: the page sends the name in a header.
    A real app would read it from a login session. Everything after this line would stay the same."""
    client = session.get(Client, x_demo_client)
    if client is None:
        raise HTTPException(404, "This client does not exist")
    return client


def client_name(client: Client) -> ClientName:
    return ClientName(id=client.id, name=client.name, first_name=client.first_name, colour=client.colour)
