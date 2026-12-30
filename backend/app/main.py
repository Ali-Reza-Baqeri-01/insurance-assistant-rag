from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.db import SessionLocal
from app.routes import admin, customer, demo
from app.routes.shared import get_ai
from app.search import make_missing_vectors

# The built pages. Docker puts them here.
PAGES = Path("/pages")


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Runs once when the server starts."""
    with SessionLocal() as session:
        make_missing_vectors(session, get_ai(session))
    yield


app = FastAPI(title="Insurance Assistant", lifespan=lifespan)
app.include_router(customer.router)
app.include_router(admin.router)
app.include_router(demo.router)

if PAGES.exists():
    app.mount("/assets", StaticFiles(directory=PAGES / "assets"), name="assets")


@app.get("/{path:path}", include_in_schema=False)
def page(path: str) -> FileResponse:
    """Every other address gets the same page. The Vue router then shows the right screen."""
    if path.startswith("api/") or not PAGES.exists():
        raise HTTPException(404)
    return FileResponse(PAGES / ("icon.svg" if path == "icon.svg" else "index.html"))
