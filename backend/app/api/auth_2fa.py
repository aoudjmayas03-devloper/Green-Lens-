import hmac
import secrets
import time

import pyotp
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.auth import LoginOut, _create_session
from app.api.deps import ADMIN_ROLES, AuthContext, client_ip, get_current_auth
from app.core.crypto import decrypt, encrypt
from app.core.ratelimit import limiter
from app.core.security import as_utc, hash_token, utcnow, verify_password
from app.db.models import LoginChallenge, RecoveryCode, User
from app.db.session import get_db
from app.services.security_events import log_event

router = APIRouter(prefix="/auth", tags=["auth-2fa"])

MAX_CHALLENGE_ATTEMPTS = 5


class CodeIn(BaseModel):
    code: str = Field(pattern=r"^\d{6}$")


class DisableIn(BaseModel):
    password: str = Field(min_length=1, max_length=128)
    code: str = Field(pattern=r"^\d{6}$")


class Login2FAIn(BaseModel):
    challenge: str = Field(min_length=10, max_length=200)
    code: str | None = Field(default=None, pattern=r"^\d{6}$")
    recovery_code: str | None = Field(default=None, max_length=32)


def _verify_totp(user: User, code: str) -> bool:
    """Accepte ±1 pas de 30 s et refuse tout pas déjà utilisé (anti-rejeu)."""
    totp = pyotp.TOTP(decrypt(user.totp_secret_enc or ""))
    current = int(time.time() // 30)
    for step in (current - 1, current, current + 1):
        if step > user.totp_last_step and hmac.compare_digest(totp.at(step * 30), code):
            user.totp_last_step = step
            return True
    return False


def _norm_recovery(code: str) -> str:
    return code.strip().lower().replace(" ", "")


@router.post("/2fa/setup")
def setup(ctx: AuthContext = Depends(get_current_auth), db: Session = Depends(get_db)):  # noqa: B008
    u = ctx.user
    if u.totp_enabled:
        raise HTTPException(status_code=409, detail={"code": "2fa_already_enabled"})
    secret = pyotp.random_base32()
    u.totp_secret_enc = encrypt(secret)  # chiffré au repos
    db.commit()
    uri = pyotp.TOTP(secret).provisioning_uri(name=u.email, issuer_name="GreenLens DZ")
    return {"secret": secret, "otpauth_uri": uri}


@router.post("/2fa/enable")
def enable(
    body: CodeIn,
    ctx: AuthContext = Depends(get_current_auth),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    u = ctx.user
    if u.totp_enabled:
        raise HTTPException(status_code=409, detail={"code": "2fa_already_enabled"})
    if not u.totp_secret_enc:
        raise HTTPException(status_code=400, detail={"code": "2fa_setup_required"})
    limiter.hit(f"2fa:enable:{u.id}", 10, 600)
    if not _verify_totp(u, body.code):
        raise HTTPException(status_code=400, detail={"code": "invalid_code"})
    u.totp_enabled = True
    ctx.session.mfa_verified = True
    codes = []
    for _ in range(8):
        raw = secrets.token_hex(5)
        code = f"{raw[:5]}-{raw[5:]}"
        codes.append(code)
        db.add(RecoveryCode(user_id=u.id, code_hash=hash_token(_norm_recovery(code))))
    log_event(db, "2fa_enabled", user_id=u.id)
    db.commit()
    return {"recovery_codes": codes}  # affichés une seule fois


@router.post("/login/2fa", response_model=LoginOut)
def login_2fa(
    body: Login2FAIn,
    request: Request,
    db: Session = Depends(get_db),  # noqa: B008
):
    ip = client_ip(request)
    limiter.hit(f"login2fa:ip:{ip}", 30, 600)
    if (body.code is None) == (body.recovery_code is None):
        raise HTTPException(status_code=422, detail={"code": "code_or_recovery_required"})
    now = utcnow()
    ch = db.scalar(
        select(LoginChallenge).where(LoginChallenge.token_hash == hash_token(body.challenge))
    )
    invalid = HTTPException(status_code=401, detail={"code": "invalid_challenge"})
    if ch is None:
        raise invalid
    if as_utc(ch.expires_at) <= now:
        db.delete(ch)
        db.commit()
        raise invalid
    if ch.attempts >= MAX_CHALLENGE_ATTEMPTS:
        db.delete(ch)
        db.commit()
        raise HTTPException(status_code=429, detail={"code": "too_many_attempts"})
    user = db.get(User, ch.user_id)
    if user is None or user.status != "active" or not user.totp_enabled:
        raise invalid
    ok = False
    if body.code is not None:
        ok = _verify_totp(user, body.code)
    else:
        rc = db.scalar(
            select(RecoveryCode).where(
                RecoveryCode.user_id == user.id,
                RecoveryCode.code_hash == hash_token(_norm_recovery(body.recovery_code or "")),
                RecoveryCode.used_at.is_(None),
            )
        )
        if rc is not None:
            rc.used_at = now
            ok = True
    if not ok:
        ch.attempts += 1
        log_event(db, "2fa_failed", user_id=user.id, ip=ip)
        db.commit()
        raise HTTPException(status_code=400, detail={"code": "invalid_code"})
    db.delete(ch)
    token = _create_session(db, user, request, mfa=True)
    log_event(db, "login_success_2fa", user_id=user.id, ip=ip)
    db.commit()
    return LoginOut(**token.model_dump())


@router.post("/2fa/disable", status_code=204)
def disable(
    body: DisableIn,
    ctx: AuthContext = Depends(get_current_auth),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    u = ctx.user
    if u.role in ADMIN_ROLES:
        raise HTTPException(status_code=403, detail={"code": "admin_2fa_mandatory"})
    if not u.totp_enabled:
        raise HTTPException(status_code=409, detail={"code": "2fa_not_enabled"})
    limiter.hit(f"2fa:disable:{u.id}", 10, 600)
    if not verify_password(u.password_hash, body.password) or not _verify_totp(u, body.code):
        raise HTTPException(status_code=400, detail={"code": "invalid_credentials_or_code"})
    u.totp_enabled = False
    u.totp_secret_enc = None
    u.totp_last_step = 0
    db.execute(delete(RecoveryCode).where(RecoveryCode.user_id == u.id))
    log_event(db, "2fa_disabled", user_id=u.id)
    db.commit()
