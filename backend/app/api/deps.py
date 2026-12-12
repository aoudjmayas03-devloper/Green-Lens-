from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import as_utc, hash_token, utcnow
from app.db.models import User, UserSession
from app.db.session import get_db

_bearer = HTTPBearer(auto_error=False)
_ALL = {"plants:read", "plants:write", "plants:review", "sources:write"}
ROLE_PERMISSIONS: dict[str, set[str]] = {
    "superadmin": set(_ALL) | {"users:read", "users:write", "users:roles", "audit:read"},
    "admin": set(_ALL) | {"users:read", "users:write", "audit:read"},
    "editor": {"plants:read", "plants:write", "sources:write"},
    "reviewer": {"plants:read", "plants:review"},
}
ADMIN_ROLES = tuple(ROLE_PERMISSIONS)


@dataclass
class AuthContext:
    user: User
    session: UserSession


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def get_current_auth(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> AuthContext:
    unauthorized = HTTPException(status_code=401, detail={"code": "unauthorized"})
    if creds is None:
        raise unauthorized
    now = utcnow()
    s = db.scalar(select(UserSession).where(UserSession.token_hash == hash_token(creds.credentials)))
    if s is None or s.revoked_at is not None or as_utc(s.expires_at) <= now:
        raise unauthorized
    user = db.get(User, s.user_id)
    if user is None or user.status != "active":
        raise unauthorized
    s.last_seen_at = now
    db.commit()
    return AuthContext(user=user, session=s)


def get_optional_auth(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> AuthContext | None:
    """Usage sans compte autorisé ; un jeton fourni mais invalide reste refusé."""
    if creds is None:
        return None
    return get_current_auth(creds, db)


def require_roles(*roles: str):
    """RBAC appliqué côté serveur : le rôle vient de la base, jamais du client."""

    def dependency(ctx: AuthContext = Depends(get_current_auth)) -> AuthContext:  # noqa: B008
        if ctx.user.role not in roles:
            raise HTTPException(status_code=403, detail={"code": "forbidden"})
        return ctx

    return dependency


def require_admin(ctx: AuthContext = Depends(require_roles(*ADMIN_ROLES))) -> AuthContext:  # noqa: B008
    """Admin : rôle vérifié côté serveur ET 2FA obligatoire validé pour cette session."""
    if not (ctx.user.totp_enabled and ctx.session.mfa_verified):
        raise HTTPException(status_code=403, detail={"code": "mfa_required"})
    return ctx


def require_permission(perm: str):
    """Permission vérifiée côté serveur + 2FA validé pour la session."""

    def dependency(ctx: AuthContext = Depends(get_current_auth)) -> AuthContext:  # noqa: B008
        if perm not in ROLE_PERMISSIONS.get(ctx.user.role, set()):
            raise HTTPException(status_code=403, detail={"code": "forbidden"})
        if not (ctx.user.totp_enabled and ctx.session.mfa_verified):
            raise HTTPException(status_code=403, detail={"code": "mfa_required"})
        return ctx

    return dependency
