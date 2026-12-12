import uuid

from sqlalchemy.orm import Session

from app.db.models import SecurityEvent


def log_event(
    db: Session, event_type: str, user_id: uuid.UUID | None = None, ip: str = "", **detail
) -> None:
    """Ajoute un événement (le commit est fait par l'appelant). Aucun secret ici."""
    db.add(SecurityEvent(event_type=event_type, user_id=user_id, ip=ip, detail=detail or None))
