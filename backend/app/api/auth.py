import secrets
import uuid
from datetime import datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, client_ip, get_current_auth
from app.core.config import get_settings
from app.core.ratelimit import limiter
from app.core.security import (
    as_utc,
    burn_password_check,
    check_otp,
    generate_otp,
    hash_otp,
    hash_password,
    hash_token,
    new_token,
    utcnow,
    verify_password,
)
from app.db.models import LoginChallenge, PendingRegistration, User, UserSession
from app.db.session import get_db
from app.services.email import EmailSender, EmailSendError, get_email_sender
from app.services.google import GoogleVerifier, get_google_verifier
from app.services.security_events import log_event

router = APIRouter(prefix="/auth", tags=["auth"])

Lang = Literal["ar", "fr", "en"]
GENERIC = {"status": "otp_sent_if_eligible"}


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    language: Lang = "ar"


class VerifyIn(BaseModel):
    email: EmailStr
    code: str = Field(pattern=r"^\d{6}$")


class EmailIn(BaseModel):
    email: EmailStr


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime


class LoginOut(BaseModel):
    access_token: str | None = None
    token_type: str = "bearer"
    expires_at: datetime | None = None
    requires_2fa: bool = False
    challenge: str | None = None


def _norm(email: str) -> str:
    return email.strip().lower()


def _set_otp(p: PendingRegistration, code: str) -> None:
    """Nouveau code : invalide l'ancien, relance 5 min et remet le compteur à zéro."""
    s = get_settings()
    p.otp_hash = hash_otp(p.email, code)
    p.otp_expires_at = utcnow() + timedelta(seconds=s.otp_ttl_seconds)
    p.otp_attempts = 0


def _send_otp(sender: EmailSender, email: str, code: str, lang: str) -> None:
    try:
        sender.send_otp(email, code, lang)
    except EmailSendError:
        raise HTTPException(status_code=503, detail={"code": "email_send_failed"}) from None


def _create_session(db: Session, user: User, request: Request, mfa: bool = False) -> TokenOut:
    s = get_settings()
    token = new_token()
    expires = utcnow() + timedelta(days=s.session_ttl_days)
    db.add(
        UserSession(
            user_id=user.id,
            token_hash=hash_token(token),
            device=request.headers.get("user-agent", "")[:200],
            ip=client_ip(request),
            expires_at=expires,
            mfa_verified=mfa,
        )
    )
    return TokenOut(access_token=token, expires_at=expires)


@router.post("/register", status_code=202)
def register(
    body: RegisterIn,
    request: Request,
    db: Session = Depends(get_db),  # noqa: B008
    sender: EmailSender = Depends(get_email_sender),  # noqa: B008
):
    ip = client_ip(request)
    limiter.hit(f"register:ip:{ip}", 10, 3600)
    email = _norm(body.email)
    if db.scalar(select(User).where(User.email == email)):
        log_event(db, "register_existing_email", ip=ip)
        db.commit()
        return GENERIC  # même réponse : pas d'énumération de comptes
    pending = db.scalar(select(PendingRegistration).where(PendingRegistration.email == email))
    if pending is None:
        pending = PendingRegistration(email=email)
        db.add(pending)
    pending.password_hash = hash_password(body.password)
    pending.language = body.language
    code = generate_otp()
    _set_otp(pending, code)
    db.commit()
    _send_otp(sender, email, code, body.language)
    return GENERIC


@router.post("/register/resend", status_code=202)
def resend(
    body: EmailIn,
    request: Request,
    db: Session = Depends(get_db),  # noqa: B008
    sender: EmailSender = Depends(get_email_sender),  # noqa: B008
):
    ip = client_ip(request)
    email = _norm(body.email)
    limiter.hit(f"resend:email:{email}", 5, 600)
    limiter.hit(f"resend:ip:{ip}", 20, 600)
    pending = db.scalar(select(PendingRegistration).where(PendingRegistration.email == email))
    if pending is None:
        return GENERIC
    code = generate_otp()
    _set_otp(pending, code)
    db.commit()
    _send_otp(sender, email, code, pending.language)
    return GENERIC


@router.post("/register/verify", status_code=201, response_model=TokenOut)
def verify(
    body: VerifyIn,
    request: Request,
    db: Session = Depends(get_db),  # noqa: B008
):
    s = get_settings()
    ip = client_ip(request)
    limiter.hit(f"verify:ip:{ip}", 30, 600)
    email = _norm(body.email)
    pending = db.scalar(select(PendingRegistration).where(PendingRegistration.email == email))
    if pending is None:
        raise HTTPException(status_code=404, detail={"code": "registration_not_found"})
    if as_utc(pending.otp_expires_at) <= utcnow():
        db.delete(pending)  # inscription incomplète : l'utilisateur recommence
        db.commit()
        raise HTTPException(status_code=410, detail={"code": "code_expired_restart"})
    if pending.otp_attempts >= s.otp_max_attempts:
        raise HTTPException(status_code=429, detail={"code": "too_many_attempts_resend"})
    if not check_otp(email, body.code, pending.otp_hash):
        pending.otp_attempts += 1
        left = max(s.otp_max_attempts - pending.otp_attempts, 0)
        log_event(db, "otp_failed", ip=ip)
        db.commit()
        raise HTTPException(status_code=400, detail={"code": "invalid_code", "attempts_left": left})
    user = User(
        email=email, password_hash=pending.password_hash, language=pending.language, role="user"
    )
    db.add(user)
    db.delete(pending)
    db.flush()
    token = _create_session(db, user, request)
    log_event(db, "registration_completed", user_id=user.id, ip=ip)
    db.commit()
    return token


@router.post("/login", response_model=LoginOut)
def login(
    body: LoginIn,
    request: Request,
    db: Session = Depends(get_db),  # noqa: B008
    sender: EmailSender = Depends(get_email_sender),  # noqa: B008
):
    s = get_settings()
    ip = client_ip(request)
    limiter.hit(f"login:ip:{ip}", 30, 600)
    email = _norm(body.email)
    now = utcnow()
    invalid = HTTPException(status_code=401, detail={"code": "invalid_credentials"})
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        burn_password_check(body.password)
        log_event(db, "login_failed_unknown", ip=ip)
        db.commit()
        raise invalid
    if user.locked_until is not None and as_utc(user.locked_until) > now:
        log_event(db, "login_blocked_locked", user_id=user.id, ip=ip)
        db.commit()
        raise HTTPException(status_code=429, detail={"code": "account_temporarily_locked"})
    if user.status != "active":
        raise invalid
    if not verify_password(user.password_hash, body.password):
        user.failed_login_count += 1
        locked = user.failed_login_count >= s.login_max_failures
        if locked:
            user.locked_until = now + timedelta(minutes=s.lockout_minutes)
            user.failed_login_count = 0
            log_event(db, "account_locked", user_id=user.id, ip=ip)
        else:
            log_event(db, "login_failed", user_id=user.id, ip=ip)
        db.commit()
        if locked:
            try:
                sender.send_lockout_notice(user.email, user.language)
            except EmailSendError:
                pass  # l'alerte est best-effort ; l'événement est déjà journalisé
        raise invalid
    user.failed_login_count = 0
    user.locked_until = None
    if user.totp_enabled:
        raw = new_token()
        db.add(
            LoginChallenge(
                user_id=user.id,
                token_hash=hash_token(raw),
                expires_at=now + timedelta(seconds=s.otp_ttl_seconds),
            )
        )
        log_event(db, "login_password_ok_2fa_required", user_id=user.id, ip=ip)
        db.commit()
        return LoginOut(requires_2fa=True, challenge=raw)
    token = _create_session(db, user, request)
    log_event(db, "login_success", user_id=user.id, ip=ip)
    db.commit()
    return LoginOut(**token.model_dump())


@router.post("/logout", status_code=204)
def logout(ctx: AuthContext = Depends(get_current_auth), db: Session = Depends(get_db)):  # noqa: B008
    ctx.session.revoked_at = utcnow()
    db.commit()


@router.get("/me")
def me(ctx: AuthContext = Depends(get_current_auth)):  # noqa: B008
    u = ctx.user
    return {
        "id": str(u.id),
        "email": u.email,
        "language": u.language,
        "role": u.role,
        "two_factor": bool(u.totp_enabled),
    }


@router.get("/sessions")
def list_sessions(
    ctx: AuthContext = Depends(get_current_auth),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    now = utcnow()
    rows = db.scalars(
        select(UserSession).where(
            UserSession.user_id == ctx.user.id, UserSession.revoked_at.is_(None)
        )
    ).all()
    return [
        {
            "id": str(r.id),
            "device": r.device,
            "created_at": r.created_at,
            "last_seen_at": r.last_seen_at,
            "current": r.id == ctx.session.id,
        }
        for r in rows
        if as_utc(r.expires_at) > now
    ]


@router.delete("/sessions/{session_id}", status_code=204)
def revoke_session(
    session_id: uuid.UUID,
    ctx: AuthContext = Depends(get_current_auth),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    target = db.get(UserSession, session_id)
    if target is None or target.user_id != ctx.user.id:
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    target.revoked_at = utcnow()
    log_event(db, "session_revoked", user_id=ctx.user.id, ip="")
    db.commit()


class GoogleIn(BaseModel):
    credential: str = Field(min_length=20, max_length=4096)
    language: Lang = "ar"


@router.post("/google", response_model=LoginOut)
def google_login(
    body: GoogleIn,
    request: Request,
    db: Session = Depends(get_db),  # noqa: B008
    verify: GoogleVerifier = Depends(get_google_verifier),  # noqa: B008
):
    """Connexion / création de compte avec Google. Google certifie l'e-mail (email_verified) ;
    le 2FA éventuel du compte reste exigé, et un compte suspendu reste refusé."""
    s = get_settings()
    ip = client_ip(request)
    limiter.hit(f"google:ip:{ip}", 30, 600)
    ident = verify(body.credential)
    if not ident.email or not ident.email_verified:
        raise HTTPException(status_code=401, detail={"code": "google_email_not_verified"})

    user = db.scalar(select(User).where(User.google_sub == ident.sub))
    if user is None:
        user = db.scalar(select(User).where(User.email == ident.email))
        if user is not None and user.google_sub not in (None, ident.sub):
            raise HTTPException(status_code=409, detail={"code": "google_account_mismatch"})
    if user is None:
        user = User(
            email=ident.email,
            # mot de passe aléatoire inutilisable : le compte se connecte via Google
            password_hash=hash_password(secrets.token_urlsafe(32)),
            language=body.language,
            google_sub=ident.sub,
        )
        db.add(user)
        pending = db.scalar(select(PendingRegistration).where(PendingRegistration.email == ident.email))
        if pending is not None:
            db.delete(pending)
        db.flush()
        log_event(db, "registration_completed_google", user_id=user.id, ip=ip)
    elif user.google_sub is None:
        user.google_sub = ident.sub
        log_event(db, "google_linked", user_id=user.id, ip=ip)
    if user.status != "active":
        raise HTTPException(status_code=403, detail={"code": "account_suspended"})
    if user.totp_enabled:
        raw = new_token()
        db.add(
            LoginChallenge(
                user_id=user.id,
                token_hash=hash_token(raw),
                expires_at=utcnow() + timedelta(seconds=s.otp_ttl_seconds),
            )
        )
        log_event(db, "login_google_2fa_required", user_id=user.id, ip=ip)
        db.commit()
        return LoginOut(requires_2fa=True, challenge=raw)
    token = _create_session(db, user, request)
    log_event(db, "login_success_google", user_id=user.id, ip=ip)
    db.commit()
    return LoginOut(**token.model_dump())
