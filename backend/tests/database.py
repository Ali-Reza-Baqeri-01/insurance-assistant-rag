"""Makes a new database with the made-up data. Used by the tests and by the evaluation."""

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.orm import Session

from app.config import settings
from app.seed import seed


def new_database(name: str):
    """An empty database with the tables and the made-up data. Returns its engine."""
    url = make_url(settings.database_url)
    with create_engine(url, isolation_level="AUTOCOMMIT").connect() as connection:
        connection.execute(text(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)"))
        connection.execute(text(f"CREATE DATABASE {name}"))
    url = url.set(database=name)
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", url.render_as_string(hide_password=False))
    command.upgrade(config, "head")
    engine = create_engine(url)
    with Session(engine) as session:
        seed(session)
    return engine
