"""Only for the demo."""

from fastapi import APIRouter, Depends
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_session
from app.models import Client
from app.routes.shared import client_name
from app.schemas import ClientName, Health
from app.seed import reset

router = APIRouter(prefix="/api", tags=["demo"])


@router.get("/health")
def health(session: Session = Depends(get_session)) -> Health:
    session.execute(text("SELECT 1"))
    return Health(
        database="ok",
        ai="real" if settings.openrouter_api_key else "sample",
        model=settings.ai_model,
        daily_limit=settings.ai_daily_limit,
        daily_full_reads=settings.ai_daily_full_reads,
    )


@router.get("/demo/clients")
def read_demo_clients(session: Session = Depends(get_session)) -> list[ClientName]:
    return [client_name(client) for client in session.scalars(select(Client).order_by(Client.position))]


@router.post("/demo/reset", status_code=204)
def reset_demo(session: Session = Depends(get_session)) -> None:
    reset(session)
