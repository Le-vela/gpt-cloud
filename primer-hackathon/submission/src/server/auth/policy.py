from __future__ import annotations

import base64
from dataclasses import dataclass
import hashlib
import hmac
import json
import os
import time
from typing import Iterable


VALID_ROLES = {"public", "investor", "operator"}


class AuthorizationError(PermissionError):
    """Raised when a caller is not authorized for a protected tool."""


def _encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def create_access_token(
    subject: str,
    role: str,
    secret: str,
    expires_in_seconds: int = 3600,
) -> str:
    if role not in {"investor", "operator"}:
        raise ValueError("Authenticated role must be investor or operator")
    if not subject.strip() or not secret:
        raise ValueError("subject and secret are required")

    payload = {
        "sub": subject,
        "role": role,
        "exp": int(time.time()) + expires_in_seconds,
    }
    encoded_payload = _encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    signature = hmac.new(
        secret.encode("utf-8"), encoded_payload.encode("ascii"), hashlib.sha256
    ).digest()
    return f"{encoded_payload}.{_encode(signature)}"


def _verify_access_token(token: str, secret: str) -> dict[str, object]:
    try:
        encoded_payload, encoded_signature = token.split(".", 1)
        supplied_signature = _decode(encoded_signature)
        expected_signature = hmac.new(
            secret.encode("utf-8"), encoded_payload.encode("ascii"), hashlib.sha256
        ).digest()
        if not hmac.compare_digest(supplied_signature, expected_signature):
            raise AuthorizationError("Invalid access-token signature")
        payload = json.loads(_decode(encoded_payload).decode("utf-8"))
    except (ValueError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise AuthorizationError("Malformed access token") from exc

    role = str(payload.get("role", ""))
    subject = str(payload.get("sub", ""))
    expires_at = int(payload.get("exp", 0))
    if role not in {"investor", "operator"} or not subject:
        raise AuthorizationError("Access token has invalid claims")
    if expires_at <= int(time.time()):
        raise AuthorizationError("Access token has expired")
    return payload


@dataclass(frozen=True)
class AuthContext:
    role: str = "public"
    subject: str | None = None
    authenticated: bool = False
    error: str | None = None

    @classmethod
    def from_environment(cls) -> "AuthContext":
        token = os.getenv("FOMO_SHIELD_ACCESS_TOKEN", "").strip()
        if not token:
            return cls()

        secret = os.getenv("FOMO_SHIELD_AUTH_SECRET", "")
        if not secret:
            return cls(error="FOMO_SHIELD_AUTH_SECRET is required for authentication")
        try:
            payload = _verify_access_token(token, secret)
        except AuthorizationError as exc:
            return cls(error=str(exc))
        return cls(
            role=str(payload["role"]),
            subject=str(payload["sub"]),
            authenticated=True,
        )

    def require(self, allowed_roles: Iterable[str]) -> None:
        allowed = set(allowed_roles)
        if self.error:
            raise AuthorizationError(self.error)
        if not self.authenticated or self.role not in allowed:
            raise AuthorizationError(
                f"This tool requires one of these roles: {', '.join(sorted(allowed))}"
            )

    def require_subject(self) -> str:
        self.require({"investor", "operator"})
        if not self.subject:
            raise AuthorizationError("Authenticated subject is required")
        return self.subject
