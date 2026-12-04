import time

import pyotp
from sqlalchemy import select

from app.db.models import User
from tests.test_auth import A, PW, auth, full_signup, reg, verify


def enable_2fa(client, token):
    secret = client.post(f"{A}/2fa/setup", headers=auth(token)).json()["secret"]
    code = pyotp.TOTP(secret).now()
    r = client.post(f"{A}/2fa/enable", headers=auth(token), json={"code": code})
    assert r.status_code == 200
    return secret, r.json()["recovery_codes"]


def login(client, email="a@example.com"):
    return client.post(f"{A}/login", json={"email": email, "password": PW}).json()


def test_reregister_sends_new_code_and_invalidates_old(client, sender):
    reg(client)
    old = sender.codes[-1][1]
    reg(client)
    new = sender.codes[-1][1]
    assert len(sender.codes) == 2
    if new != old:
        assert verify(client, "a@example.com", old).status_code == 400
    assert verify(client, "a@example.com", new).status_code == 201


def test_2fa_login_flow_and_replay_protection(client, sender):
    token = full_signup(client, sender)
    secret, _ = enable_2fa(client, token)
    out = login(client)
    assert out["requires_2fa"] is True and out["access_token"] is None
    code = pyotp.TOTP(secret).at(time.time() + 30)  # pas suivant, jamais utilisé
    r = client.post(f"{A}/login/2fa", json={"challenge": out["challenge"], "code": code})
    assert r.status_code == 200 and r.json()["access_token"]
    out2 = login(client)
    r = client.post(f"{A}/login/2fa", json={"challenge": out2["challenge"], "code": code})
    assert r.status_code == 400  # rejeu refusé


def test_2fa_wrong_codes_exhaust_challenge(client, sender):
    token = full_signup(client, sender)
    secret, _ = enable_2fa(client, token)
    ch = login(client)["challenge"]
    good = pyotp.TOTP(secret).at(time.time() + 30)
    bad = "000000" if good != "000000" else "111111"
    for _ in range(5):
        assert client.post(f"{A}/login/2fa", json={"challenge": ch, "code": bad}).status_code == 400
    r = client.post(f"{A}/login/2fa", json={"challenge": ch, "code": good})
    assert r.status_code == 429


def test_recovery_code_works_once(client, sender):
    token = full_signup(client, sender)
    _, codes = enable_2fa(client, token)
    ch = login(client)["challenge"]
    r = client.post(f"{A}/login/2fa", json={"challenge": ch, "recovery_code": codes[0]})
    assert r.status_code == 200
    ch2 = login(client)["challenge"]
    r = client.post(f"{A}/login/2fa", json={"challenge": ch2, "recovery_code": codes[0]})
    assert r.status_code == 400


def test_admin_requires_2fa(client, sender, session_factory):
    token = full_signup(client, sender)
    with session_factory() as db:
        db.scalar(select(User)).role = "admin"
        db.commit()
    r = client.get("/api/v1/admin/ping", headers=auth(token))
    assert r.status_code == 403 and r.json()["detail"]["code"] == "mfa_required"
    enable_2fa(client, token)
    assert client.get("/api/v1/admin/ping", headers=auth(token)).status_code == 200


def test_admin_cannot_disable_2fa(client, sender, session_factory):
    token = full_signup(client, sender)
    secret, _ = enable_2fa(client, token)
    with session_factory() as db:
        db.scalar(select(User)).role = "admin"
        db.commit()
    r = client.post(
        f"{A}/2fa/disable",
        headers=auth(token),
        json={"password": PW, "code": pyotp.TOTP(secret).at(time.time() + 30)},
    )
    assert r.status_code == 403


def test_user_can_disable_2fa(client, sender):
    token = full_signup(client, sender)
    secret, _ = enable_2fa(client, token)
    r = client.post(
        f"{A}/2fa/disable",
        headers=auth(token),
        json={"password": PW, "code": pyotp.TOTP(secret).at(time.time() + 30)},
    )
    assert r.status_code == 204
    assert login(client)["access_token"]


def test_totp_secret_encrypted_at_rest(client, sender, session_factory):
    token = full_signup(client, sender)
    secret = client.post(f"{A}/2fa/setup", headers=auth(token)).json()["secret"]
    with session_factory() as db:
        stored = db.scalar(select(User)).totp_secret_enc
    assert stored and secret not in stored
