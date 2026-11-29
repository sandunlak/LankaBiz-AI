from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Callable

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWTError


@dataclass(frozen=True)
class PermissionContextConfig:
    issuer: str | None
    audience: str
    public_key_path: Path | None
    maximum_lifetime_seconds: int = 300


@dataclass(frozen=True)
class Principal:
    subject: str
    permissions: frozenset[str]


bearer_scheme = HTTPBearer(auto_error=False)


def require_permission(permission: str) -> Callable[..., Principal]:
    def dependency(
        request: Request,
        credentials: Annotated[
            HTTPAuthorizationCredentials | None,
            Depends(bearer_scheme),
        ],
    ) -> Principal:
        if credentials is None:
            raise HTTPException(
                status_code=401,
                detail="Bearer permission context required.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        config: PermissionContextConfig = request.app.state.permission_context
        if not config.issuer or not config.public_key_path:
            raise HTTPException(
                status_code=503,
                detail="Authorization is not configured.",
            )

        try:
            public_key = config.public_key_path.read_text(encoding="utf-8")
        except OSError as error:
            raise HTTPException(
                status_code=503,
                detail="Authorization is not configured.",
            ) from error

        try:
            claims = jwt.decode(
                credentials.credentials,
                public_key,
                algorithms=["RS256"],
                audience=config.audience,
                issuer=config.issuer,
                options={"require": ["exp", "iat", "sub", "permissions"]},
            )
        except PyJWTError as error:
            raise HTTPException(
                status_code=401,
                detail="Invalid bearer permission context.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from error

        subject = claims.get("sub")
        permissions = claims.get("permissions")
        issued_at = claims.get("iat")
        expires_at = claims.get("exp")
        if (
            not isinstance(subject, str)
            or not subject.strip()
            or not isinstance(permissions, list)
            or any(not isinstance(value, str) or not value for value in permissions)
            or isinstance(issued_at, bool)
            or not isinstance(issued_at, (int, float))
            or isinstance(expires_at, bool)
            or not isinstance(expires_at, (int, float))
            or expires_at <= issued_at
            or expires_at - issued_at > config.maximum_lifetime_seconds
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid bearer permission context.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        principal = Principal(subject=subject, permissions=frozenset(permissions))
        if permission not in principal.permissions:
            raise HTTPException(
                status_code=403,
                detail="Insufficient permission.",
            )
        return principal

    return dependency
