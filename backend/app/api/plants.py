import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.models import (
    DistributionRecord,
    Plant,
    PlantImage,
    PlantSource,
    PlantTranslation,
    Source,
)
from app.db.session import get_db

router = APIRouter(prefix="/plants", tags=["plants"])
Lang = Literal["ar", "fr", "en"]
FALLBACK = ("en", "fr", "ar")


def _escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _display_name(trs: list[PlantTranslation], lang: str) -> str | None:
    for code in (lang, *FALLBACK):
        cands = [t for t in trs if t.lang == code]
        if cands:
            return next((t for t in cands if t.is_primary), cands[0]).name
    return None


def _published_or_404(db: Session, plant_id: uuid.UUID) -> Plant:
    p = db.get(Plant, plant_id)
    if p is None or p.status != "published":
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    return p


@router.get("")
def list_plants(
    q: str | None = Query(default=None, max_length=100),
    lang: Lang = "ar",
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
):
    stmt = select(Plant).where(Plant.status == "published")
    if q and q.strip():
        pat = f"%{_escape(q.strip().lower())}%"
        by_name = select(PlantTranslation.plant_id).where(
            func.lower(PlantTranslation.name).like(pat, escape="\\")
        )
        stmt = stmt.where(
            or_(func.lower(Plant.scientific_name).like(pat, escape="\\"), Plant.id.in_(by_name))
        )
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    plants = db.scalars(stmt.order_by(Plant.scientific_name).limit(limit).offset(offset)).all()
    items = []
    for p in plants:
        trs = db.scalars(select(PlantTranslation).where(PlantTranslation.plant_id == p.id)).all()
        items.append(
            {
                "id": str(p.id),
                "scientific_name": p.scientific_name,
                "family": p.family,
                "habit": p.habit,
                "origin_status": p.origin_status,
                "name": _display_name(list(trs), lang),
            }
        )
    return {"total": total, "items": items}


@router.get("/{plant_id}")
def plant_card(plant_id: uuid.UUID, db: Session = Depends(get_db)):  # noqa: B008
    p = _published_or_404(db, plant_id)
    trs = db.scalars(select(PlantTranslation).where(PlantTranslation.plant_id == p.id)).all()
    srcs = db.execute(
        select(Source, PlantSource.info_type)
        .join(PlantSource, PlantSource.source_id == Source.id)
        .where(PlantSource.plant_id == p.id)
    ).all()
    imgs = db.scalars(
        select(PlantImage).where(PlantImage.plant_id == p.id, PlantImage.status == "approved")
    ).all()
    return {
        "id": str(p.id),
        "scientific_name": p.scientific_name,
        "family": p.family,
        "habit": p.habit,
        "origin_status": p.origin_status,
        "habitat": p.habitat,
        "flowering_months": p.flowering_months,
        "names": [
            {
                "lang": t.lang,
                "name": t.name,
                "description": t.description,
                "is_primary": t.is_primary,
                "region": t.region,
            }
            for t in trs
        ],
        "verification": {
            "status": "scientifically_reviewed",
            "reviewed_at": p.reviewed_at,
        },
        "sources": [
            {
                "title": s.title,
                "publisher": s.publisher,
                "url": s.url,
                "license": s.license,
                "attribution": s.attribution,
                "accessed_at": s.accessed_at,
                "verified": s.verified,
                "info_type": info,
            }
            for s, info in srcs
        ],
        "images": [
            {"url": i.url, "rights_holder": i.rights_holder, "license": i.license,
             "attribution": i.attribution}
            for i in imgs
        ],
        "disclaimer_key": "not_medical_or_edibility_advice",
    }


@router.get("/{plant_id}/distribution")
def distribution(plant_id: uuid.UUID, db: Session = Depends(get_db)):  # noqa: B008
    p = _published_or_404(db, plant_id)
    recs = db.scalars(select(DistributionRecord).where(DistributionRecord.plant_id == p.id)).all()
    features = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [r.longitude, r.latitude]},
            "properties": {
                "region": r.region,
                "precision_m": r.precision_m,
                "record_year": r.record_year,
            },
        }
        for r in recs
        if r.latitude is not None and r.longitude is not None
    ]
    regions = sorted({r.region for r in recs})
    return {"type": "FeatureCollection", "features": features, "regions": regions}


# Carte : points de distribution des fiches publiées (route séparée, avant /plants/{id}).
map_router = APIRouter(prefix="/map", tags=["map"])


@map_router.get("/points")
def map_points(
    lang: Lang = "ar",
    q: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),  # noqa: B008
):
    stmt = (
        select(DistributionRecord, Plant)
        .join(Plant, Plant.id == DistributionRecord.plant_id)
        .where(
            Plant.status == "published",
            DistributionRecord.latitude.is_not(None),
            DistributionRecord.longitude.is_not(None),
        )
    )
    if q and q.strip():
        pat = f"%{_escape(q.strip().lower())}%"
        by_name = select(PlantTranslation.plant_id).where(
            func.lower(PlantTranslation.name).like(pat, escape="\\")
        )
        stmt = stmt.where(
            or_(
                func.lower(Plant.scientific_name).like(pat, escape="\\")
                , Plant.id.in_(by_name)
            )
        )
    rows = db.execute(stmt.limit(2000)).all()
    ids = {p.id for _, p in rows}
    trs: dict[uuid.UUID, list[PlantTranslation]] = {i: [] for i in ids}
    if ids:
        for t in db.scalars(select(PlantTranslation).where(PlantTranslation.plant_id.in_(ids))):
            trs[t.plant_id].append(t)
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [r.longitude, r.latitude]},
                "properties": {
                    "plant_id": str(p.id),
                    "scientific_name": p.scientific_name,
                    "name": _display_name(trs[p.id], lang),
                    "region": r.region,
                    "origin_status": p.origin_status,
                },
            }
            for r, p in rows
        ],
    }
