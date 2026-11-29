from functools import lru_cache

from pydantic import SecretStr
from sqlalchemy import Engine, create_engine


@lru_cache
def _create_engine(database_url: str) -> Engine:
    return create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 3},
    )


def get_engine(database_url: SecretStr) -> Engine:
    return _create_engine(database_url.get_secret_value())
