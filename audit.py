from sqlalchemy.orm import Session

from app.db.models import AuditLog


def audit(db: Session, admin_id, action: str, entity_type: str, entity_id="", result="success", **detail):
    """Le commit est fait par l'appelant. Ne jamais passer de secrets/données sensibles."""
    db.add(
        AuditLog(
            admin_id=admin_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            result=result,
            detail=detail or None,
        )
    )
