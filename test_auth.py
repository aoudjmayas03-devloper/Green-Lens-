import logging
from datetime import timedelta

from sqlalchemy import select

from app.core.security import utcnow
from app.db.models import PendingRegistration, SecurityEvent, User

PW = "Str0ng-pass-123"
A = "/api/v1/auth"


def reg(client, email="a@example.com", pw=PW):
    return client.post(f"{A}/register", json={"email": email, "password": pw, "language": "fr"})


def verify(client, email, code):
    return client.post(f"{A}/register/verify", json={"email": email, "code": code})


def full_signup(client, sender, email="a@example.com"):
    assert reg(client, email).status_code == 202
    r = verify(client, email, sender.codes[-1][1])
    assert r.status_code == 201
    return r.json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_cannot_login_before_verification(client):
    reg(client)
    r = client.post(f"{A}/login", json={"email": "a@example.com", "password": PW})
    assert r.status_code == 401


def test_verify_creates_account_and_session(client, sender):
    token = full_signup(client, sender)
    r = client.get(f"{A}/me", headers=auth(token))
    assert r.status_code == 200 and r.json()["email"] == "a@example.com"
    assert r.json()["role"] == "user"


def test_short_password_rejected(client):
    assert reg(client, pw="short").status_code == 422


def test_password_stored_as_argon2id(client, sender, session_factory):
    full_signup(client, sender)
    with session_factory() as db:
        h = db.scalar(select(User)).password_hash
    assert h.startswith("$argon2id$") and PW not in h


def test_five_wrong_attempts_then_blocked(client, sender):
    reg(client)
    good = sender.codes[-1][1]
    bad = "000000" if good != "000000" else "111111"
    for i in range(5):
        r = verify(client, "a@example.com", bad)
        assert r.status_code == 400 and r.json()["detail"]["attempts_left"] == 4 - i
    assert verify(client, "a@example.com", good).status_code == 429


def test_resend_invalidates_old_code_and_resets_attempts(client, sender):
    reg(client)
    old = sender.codes[-1][1]
    bad = "000000" if old != "000000" else "111111"
    for _ in range(3):
        verify(client, "a@example.com", bad)
    assert client.post(f"{A}/register/resend", json={"email": "a@example.com"}).status_code == 202
    new = sender.codes[-1][1]
    if new != old:
        assert verify(client, "a@example.com", old).status_code == 400
    assert verify(client, "a@example.com", new).status_code == 201


def test_expired_code_restarts_registration(client, sender, session_factory):
    reg(client)
    code = sender.codes[-1][1]
    with session_factory() as db:
        p = db.scalar(select(PendingRegistration))
        p.otp_expires_at = utcnow() - timedelta(seconds=1)
        db.commit()
    r = verify(client, "a@example.com", code)
    assert r.status_code == 410 and r.json()["detail"]["code"] == "code_expired_restart"
    with session_factory() as db:
        assert db.scalar(select(PendingRegistration)) is None
        assert db.scalar(select(User)) is None


def test_existing_email_gets_same_response_without_new_code(client, sender):
    full_signup(client, sender)
    n = len(sender.codes)
    r = reg(client)
    assert r.status_code == 202 and len(sender.codes) == n


def test_lockout_after_failed_logins_and_notice(client, sender, session_factory):
    full_signup(client, sender)
    for _ in range(5):
        r = client.post(f"{A}/login", json={"email": "a@example.com", "password": "wrong-password"})
        assert r.status_code == 401
    r = client.post(f"{A}/login", json={"email": "a@example.com", "password": PW})
    assert r.status_code == 429
    assert sender.notices == ["a@example.com"]
    with session_factory() as db:
        types = {e.event_type for e in db.scalars(select(SecurityEvent))}
    assert {"account_locked", "login_blocked_locked"} <= types


def test_logout_revokes_token(client, sender):
    token = full_signup(client, sender)
    assert client.post(f"{A}/logout", headers=auth(token)).status_code == 204
    assert client.get(f"{A}/me", headers=auth(token)).status_code == 401


def test_remote_session_revocation(client, sender):
    t1 = full_signup(client, sender)
    t2 = client.post(f"{A}/login", json={"email": "a@example.com", "password": PW}).json()[
        "access_token"
    ]
    sessions = client.get(f"{A}/sessions", headers=auth(t2)).json()
    assert len(sessions) == 2
    other = next(s for s in sessions if not s["current"])
    assert client.delete(f"{A}/sessions/{other['id']}", headers=auth(t2)).status_code == 204
    assert client.get(f"{A}/me", headers=auth(t1)).status_code == 401
    assert client.get(f"{A}/me", headers=auth(t2)).status_code == 200


def test_user_cannot_access_admin_api(client, sender):
    token = full_signup(client, sender)
    assert client.get("/api/v1/admin/ping").status_code == 401
    assert client.get("/api/v1/admin/ping", headers=auth(token)).status_code == 403


def test_no_secrets_in_logs(client, sender, caplog):
    caplog.set_level(logging.DEBUG)
    full_signup(client, sender)
    client.post(f"{A}/login", json={"email": "a@example.com", "password": "wrong-password-x"})
    code = sender.codes[-1][1]
    assert PW not in caplog.text and "wrong-password-x" not in caplog.text
    assert f"code={code}" not in caplog.text
