from functools import lru_cache

from fastapi import Request
from pydantic import SecretStr
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from services.retail_operations.app.core.config import Settings


@lru_cache
def _create_engine(database_url: str) -> Engine:
    return create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 3},
    )


def get_engine(database_url: SecretStr) -> Engine:
    return _create_engine(database_url.get_secret_value())


@lru_cache
def _create_session_factory(database_url: str) -> sessionmaker[Session]:
    return sessionmaker(
        bind=_create_engine(database_url),
        autoflush=False,
        expire_on_commit=False,
    )


def get_db_session(request: Request):
    settings: Settings = request.app.state.settings
    session = _create_session_factory(
        settings.database_url.get_secret_value()
    )()
    try:
        yield session
    finally:
        session.close()
