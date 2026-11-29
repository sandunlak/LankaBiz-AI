import pytest
from pydantic import SecretStr, ValidationError

from services.catalog.app.core.config import Settings
from services.catalog.app.db.session import get_engine


def test_settings_hide_database_url_in_representation() -> None:
    password = "not-a-real-password"
    settings = Settings(
        _env_file=None,
        database_url=SecretStr(
            f"postgresql+psycopg://user:{password}@localhost:5432/catalog"
        ),
    )

    assert password not in repr(settings)


def test_settings_reject_non_postgresql_database_url() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, database_url="sqlite:///not-postgresql.db")


def test_settings_load_prefixed_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CATALOG_LOG_LEVEL", "DEBUG")
    settings = Settings(_env_file=None)

    assert settings.log_level == "DEBUG"


def test_settings_load_dotenv_file(tmp_path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("CATALOG_LOG_LEVEL=WARNING\n", encoding="utf-8")

    settings = Settings(_env_file=env_file)

    assert settings.log_level == "WARNING"


def test_production_settings_reject_example_credentials() -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            environment="production",
            database_url=(
                "postgresql+psycopg://user:change-me@localhost:5432/catalog"
            ),
        )


def test_engine_uses_postgresql_and_connection_preflight() -> None:
    engine = get_engine(
        SecretStr("postgresql+psycopg://user:example@localhost:5432/catalog")
    )
    try:
        assert engine.dialect.name == "postgresql"
        assert engine.pool._pre_ping is True
    finally:
        engine.dispose()
