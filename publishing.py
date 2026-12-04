from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Plant, PlantSource, PlantTranslation, Source

REQUIRED_LANGS = ("ar", "fr", "en")


def publish_blockers(db: Session, plant: Plant) -> list[str]:
    """Conditions du guide : revue scientifique, sources vérifiées avec licence, rien d'inventé."""
    blockers: list[str] = []
    if plant.status != "in_review":
        blockers.append("must_be_in_review")
    if not plant.family:
        blockers.append("missing_family")
    if plant.origin_status == "unknown":
        blockers.append("origin_status_unknown")
    langs = set(
        db.scalars(select(PlantTranslation.lang).where(PlantTranslation.plant_id == plant.id))
    )
    blockers += [f"missing_name_{lang}" for lang in REQUIRED_LANGS if lang not in langs]
    sources = db.scalars(
        select(Source)
        .join(PlantSource, PlantSource.source_id == Source.id)
        .where(PlantSource.plant_id == plant.id)
    ).all()
    if not any(s.verified and s.license.strip() for s in sources):
        blockers.append("no_verified_source_with_license")
    return blockers
