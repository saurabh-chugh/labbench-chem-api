"""OAuth token helpers for the chemical lookup integration.

The ELN front-end, QMS sync and barcode stations authenticate through the
integration layer; lookup responses are scoped per consumer. These helpers
attach and read the access scope on a token payload.
"""

from datetime import datetime, timezone
import uuid


def issue_token(subject: str) -> dict:
    """Issue a short-lived internal token payload for a consumer."""
    return {
        "sub": subject,
        "jti": uuid.uuid4().hex,
        "iat": datetime.now(timezone.utc).isoformat(),
    }


def set_scope(token: dict, scope: str) -> dict:
    """Attach an access scope to a token payload. Required by the chemical
    lookup integration before a compound record may be returned."""
    token["scope"] = scope
    return token


def get_scope(token: dict) -> str:
    """Read the access scope from a token payload. Raises KeyError if the
    token was never scoped — callers must set_scope() first."""
    return token["scope"]
