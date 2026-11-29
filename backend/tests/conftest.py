import asyncio
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture
def permission_keys(tmp_path: Path) -> tuple[str, Path]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    public_path = tmp_path / "permission-context-public.pem"
    public_path.write_bytes(public_pem)
    return private_pem, public_path


@pytest.fixture
def token_factory(permission_keys: tuple[str, Path]) -> Callable[..., str]:
    private_pem, _ = permission_keys

    def create_token(
        permissions: list[str],
        *,
        issuer: str = "https://authorization.test",
        audience: str = "lankabiz-catalog",
        lifetime_seconds: int = 300,
    ) -> str:
        now = datetime.now(timezone.utc)
        return jwt.encode(
            {
                "iss": issuer,
                "aud": audience,
                "sub": "test-user-1",
                "permissions": permissions,
                "iat": now,
                "exp": now + timedelta(seconds=lifetime_seconds),
            },
            private_pem,
            algorithm="RS256",
        )

    return create_token


def install_sqlite_session_override(
    app: Any,
    base: Any,
    dependency: Callable[..., Any],
) -> tuple[Any, sessionmaker[Session]]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_session():
        with factory() as session:
            yield session

    app.dependency_overrides[dependency] = override_session
    return engine, factory


def http_request(
    app: Any,
    method: str,
    path: str,
    *,
    token: str | None = None,
    json: dict[str, Any] | None = None,
) -> httpx.Response:
    async def perform_request() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            headers = {"Authorization": f"Bearer {token}"} if token else {}
            return await client.request(method, path, headers=headers, json=json)

    return asyncio.run(perform_request())
