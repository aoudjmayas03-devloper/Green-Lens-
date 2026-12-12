"""Création des tables (dev/MVP). Alembic à adopter avant la production."""
from app.db import models  # noqa: F401
from app.db.models import Base
from app.db.session import get_engine

if __name__ == "__main__":
    Base.metadata.create_all(get_engine())
    print("Tables créées.")
