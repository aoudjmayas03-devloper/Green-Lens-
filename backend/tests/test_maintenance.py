from datetime import timedelta

from sqlalchemy import select

from app.core.security import utcnow
from app.db.models import PendingRegistration
from app.services.maintenance import purge_expired


def test_purge_removes_only_expired_pending(session_factory):
    now = utcnow()
    with session_factory() as db:
        for email, delta in [("old@example.com", timedelta(days=-2)), ("fresh@example.com", timedelta(minutes=3))]:
            db.add(PendingRegistration(email=email, password_hash="x", otp_hash="y", otp_expires_at=now + delta))
        db.commit()
        counts = purge_expired(db)
        left = [p.email for p in db.scalars(select(PendingRegistration))]
    assert counts["pending_registrations"] == 1 and left == ["fresh@example.com"]
