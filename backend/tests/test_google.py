import time

import pyotp
import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.db.models import PendingRegistration, User
from app.main import app
from app.services.google import GoogleIdentity, get_google_verifier
from tests.test_2fa import enable_2fa
from tests.test_auth import A, PW, auth, full_signup, reg

CRED = "x" * 40  # le contenu n'a pas d'importance : le vérificateur est simulé


@pytest.fixture
def google(client):
    state = {"identity": GoogleIdentity("sub-1", "g@gmail.com", True), "error": None}

    def verify(credential):
        if state["error"]:
            raise HTTPException(status_code=401, detail={"code": state["error"]})
        return state["identity"]

    app.dependency_overrides[get_google_verifier] = lambda: verify
    return state


def go(client, lang="fr"):
    return client.post(f"{A}/google", json={"credential": CRED, "language": lang})


def test_new_google_user_is_created_and_logged_in(client, google, session_factory):
    r = go(client)
    assert r.status_code == 200 and r.json()["access_token"]
    me = client.get(f"{A}/me", headers=auth(r.json()["access_token"])).json()
    assert me["email"] == "g@gmail.com"
    with session_factory() as db:
        assert db.scalar(select(User)).google_sub == "sub-1"
    assert go(client).status_code == 200  # reconnexion avec le même compte Google


def test_google_login_links_existing_password_account(client, sender, google, session_factory):
    full_signup(client, sender, "g@gmail.com")
    assert go(client).status_code == 200
    with session_factory() as db:
        users = db.scalars(select(User)).all()
    assert len(users) == 1 and users[0].google_sub == "sub-1"
    r = client.post(f"{A}/login", json={"email": "g@gmail.com", "password": PW})
    assert r.status_code == 200  # le mot de passe d'origine fonctionne toujours


def test_google_signup_discards_pending_registration(client, sender, google, session_factory):
    reg(client, "g@gmail.com")
    assert go(client).status_code == 200
    with session_factory() as db:
        assert db.scalar(select(PendingRegistration)) is None


def test_unverified_or_invalid_google_identity_rejected(client, google):
    google["identity"] = GoogleIdentity("sub-1", "g@gmail.com", False)
    assert go(client).status_code == 401
    google["error"] = "invalid_google_token"
    r = go(client)
    assert r.status_code == 401 and r.json()["detail"]["code"] == "invalid_google_token"


def test_different_google_account_for_same_email_refused(client, google):
    assert go(client).status_code == 200
    google["identity"] = GoogleIdentity("sub-OTHER", "g@gmail.com", True)
    assert go(client).status_code == 409


def test_google_login_still_requires_2fa(client, sender, google):
    token = full_signup(client, sender, "g@gmail.com")
    secret, _ = enable_2fa(client, token)
    r = go(client).json()
    assert r["requires_2fa"] is True and r["access_token"] is None
    code = pyotp.TOTP(secret).at(time.time() + 30)
    r2 = client.post(f"{A}/login/2fa", json={"challenge": r["challenge"], "code": code})
    assert r2.status_code == 200 and r2.json()["access_token"]


def test_suspended_account_cannot_use_google(client, google, session_factory):
    assert go(client).status_code == 200
    with session_factory() as db:
        db.scalar(select(User)).status = "suspended"
        db.commit()
    assert go(client).status_code == 403


def test_google_not_configured_returns_503(client):
    app.dependency_overrides.pop(get_google_verifier, None)
    r = go(client)
    assert r.status_code == 503 and r.json()["detail"]["code"] == "google_not_configured"
