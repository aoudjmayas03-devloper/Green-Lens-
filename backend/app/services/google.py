from collections.abc import Callable
from dataclasses import dataclass

from fastapi import HTTPException

from app.core.config import get_settings


@dataclass
class GoogleIdentity:
    sub: str
    email: str
    email_verified: bool


GoogleVerifier = Callable[[str], GoogleIdentity]


def _verify(credential: str) -> GoogleIdentity:
    """Vérifie côté serveur le jeton d'identité Google (signature, émetteur, expiration, audience)."""
    client_id = get_settings().google_client_id
    if not client_id:
        raise HTTPException(status_code=503, detail={"code": "google_not_configured"})
    from google.auth.transport import requests as grequests
    from google.oauth2 import id_token

    try:
        info = id_token.verify_oauth2_token(credential, grequests.Request(), client_id)
    except ValueError:
        raise HTTPException(status_code=401, detail={"code": "invalid_google_token"}) from None
    return GoogleIdentity(
        sub=str(info["sub"]),
        email=str(info.get("email", "")).strip().lower(),
        email_verified=bool(info.get("email_verified")),
    )


def get_google_verifier() -> GoogleVerifier:
    return _verify
