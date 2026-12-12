from datetime import timedelta

from sqlalchemy import delete, or_
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.db.models import LoginChallenge, PendingRegistration, UserSession


def purge_expired(db: Session) -> dict[str, int]:
    """Supprime les données techniques périmées (inscriptions non terminées, défis 2FA, vieilles sessions)."""
    now = utcnow()
    old = now - timedelta(days=30)
    r1 = db.execute(
        delete(PendingRegistration).where(PendingRegistration.otp_expires_at < now - timedelta(days=1))
    )
    r2 = db.execute(delete(LoginChallenge).where(LoginChallenge.expires_at < now))
    r3 = db.execute(
        delete(UserSession).where(
            or_(UserSession.expires_at < old, UserSession.revoked_at < old)
        )
    )
    db.commit()
    return {"pending_registrations": r1.rowcount, "login_challenges": r2.rowcount, "sessions": r3.rowcount}
