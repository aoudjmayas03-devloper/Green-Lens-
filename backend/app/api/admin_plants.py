import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, require_permission
from app.core.security import utcnow
from app.db.models import (
    DistributionRecord,
    Plant,
    PlantImage,
    PlantSource,
    PlantTranslation,
    Source,
)
from app.db.session import get_db
from app.services.audit import audit
from app.services.publishing import publish_blockers

router = APIRouter(prefix="/admin", tags=["admin-plants"])

READ = Depends(require_permission("plants:read"))
WRITE = Depends(require_permission("plants:write"))
REVIEW = Depends(require_permission("plants:review"))
SRC_WRITE = Depends(require_permission("sources:write"))
DB = Depends(get_db)

Origin = Literal["native", "endemic", "introduced", "naturalized", "cultivated", "unknown"]
Habit = Literal["tree", "shrub", "herb", "grass", "climber", "succulent", "aquatic", "other"]
Month = Annotated[int, Field(ge=1, le=12)]


class PlantIn(BaseModel):
    scientific_name: str = Field(min_length=3, max_length=200)
    family: str | None = Field(default=None, max_length=100)
    habit: Habit = "other"
    origin_status: Origin = "unknown"
    habitat: str | None = Field(default=None, max_length=2000)
    flowering_months: list[Month] | None = None


class PlantPatch(BaseModel):
    family: str | None = Field(default=None, max_length=100)
    habit: Habit | None = None
    origin_status: Origin | None = None
    habitat: str | None = Field(default=None, max_length=2000)
    flowering_months: list[Month] | None = None


class TranslationIn(BaseModel):
    lang: Literal["ar", "fr", "en", "ber"]
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    is_primary: bool = False
    region: str | None = Field(default=None, max_length=100)  # requis pour ber
    source_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _ber_needs_region_and_source(self):
        if self.lang == "ber" and not (self.region and self.source_id):
            raise ValueError("amazigh: region et source obligatoires (aucun nom inventé)")
        return self


class SourceIn(BaseModel):
    title: str = Field(min_length=2, max_length=300)
    publisher: str = Field(default="", max_length=200)
    url: str = Field(default="", max_length=1000, pattern=r"^(https?://.*)?$")
    license: str = Field(default="", max_length=200)
    attribution: str = Field(default="", max_length=500)
    accessed_at: datetime | None = None
    notes: str | None = Field(default=None, max_length=2000)


class LinkSourceIn(BaseModel):
    source_id: uuid.UUID
    info_type: str = Field(default="general", max_length=50)


class ImageIn(BaseModel):
    url: str = Field(pattern=r"^https://.+", max_length=1000)
    rights_holder: str = Field(min_length=1, max_length=200)
    license: str = Field(min_length=1, max_length=200)
    attribution: str = Field(min_length=1, max_length=500)
    source_id: uuid.UUID | None = None


class DistributionIn(BaseModel):
    region: str = Field(min_length=1, max_length=100)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    precision_m: int | None = Field(default=None, ge=0)
    record_year: int | None = Field(default=None, ge=1500, le=2100)
    source_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _coords_together(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("latitude et longitude vont ensemble")
        return self


def _plant(db: Session, plant_id: uuid.UUID) -> Plant:
    p = db.get(Plant, plant_id)
    if p is None:
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    return p


def _edited(p: Plant) -> None:
    """Toute modification de contenu retire la fiche de la publication jusqu'à nouvelle revue."""
    p.updated_at = utcnow()
    if p.status == "published":
        p.status = "in_review"
        p.published_at = None


def _fk_exists(db: Session, model, id_: uuid.UUID | None) -> None:
    if id_ is not None and db.get(model, id_) is None:
        raise HTTPException(status_code=404, detail={"code": "source_not_found"})


@router.get("/plants")
def list_all(
    status: str | None = Query(default=None, max_length=16),
    ctx: AuthContext = READ,
    db: Session = DB,
):
    stmt = select(Plant).order_by(Plant.updated_at.desc()).limit(200)
    if status:
        stmt = stmt.where(Plant.status == status)
    return [
        {"id": str(p.id), "scientific_name": p.scientific_name, "status": p.status,
         "updated_at": p.updated_at}
        for p in db.scalars(stmt)
    ]


@router.post("/plants", status_code=201)
def create_plant(body: PlantIn, ctx: AuthContext = WRITE, db: Session = DB):
    name = body.scientific_name.strip()
    if db.scalar(select(Plant).where(Plant.scientific_name == name)):
        raise HTTPException(status_code=409, detail={"code": "plant_exists"})
    p = Plant(**body.model_dump(exclude={"scientific_name"}), scientific_name=name,
              created_by=ctx.user.id)
    db.add(p)
    db.flush()
    audit(db, ctx.user.id, "plant_create", "plant", p.id)
    db.commit()
    return {"id": str(p.id), "status": p.status}


@router.patch("/plants/{plant_id}")
def patch_plant(plant_id: uuid.UUID, body: PlantPatch, ctx: AuthContext = WRITE, db: Session = DB):
    p = _plant(db, plant_id)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    _edited(p)
    audit(db, ctx.user.id, "plant_update", "plant", p.id)
    db.commit()
    return {"id": str(p.id), "status": p.status}


@router.post("/plants/{plant_id}/translations", status_code=201)
def add_translation(plant_id: uuid.UUID, body: TranslationIn, ctx: AuthContext = WRITE,
                    db: Session = DB):
    p = _plant(db, plant_id)
    _fk_exists(db, Source, body.source_id)
    tr = db.scalar(
        select(PlantTranslation).where(
            PlantTranslation.plant_id == p.id,
            PlantTranslation.lang == body.lang,
            PlantTranslation.name == body.name,
        )
    )
    if tr is None:
        tr = PlantTranslation(plant_id=p.id, lang=body.lang, name=body.name)
        db.add(tr)
    tr.description = body.description
    tr.region = body.region
    tr.source_id = body.source_id
    if body.is_primary:
        db.execute(
            update(PlantTranslation)
            .where(PlantTranslation.plant_id == p.id, PlantTranslation.lang == body.lang)
            .values(is_primary=False)
        )
    tr.is_primary = body.is_primary
    _edited(p)
    audit(db, ctx.user.id, "translation_upsert", "plant", p.id, lang=body.lang)
    db.commit()
    return {"status": "ok"}


@router.post("/sources", status_code=201)
def create_source(body: SourceIn, ctx: AuthContext = SRC_WRITE, db: Session = DB):
    s = Source(**body.model_dump())
    db.add(s)
    db.flush()
    audit(db, ctx.user.id, "source_create", "source", s.id)
    db.commit()
    return {"id": str(s.id), "verified": s.verified}


@router.post("/sources/{source_id}/verify")
def verify_source(source_id: uuid.UUID, ctx: AuthContext = REVIEW, db: Session = DB):
    s = db.get(Source, source_id)
    if s is None:
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    if not s.license.strip():
        audit(db, ctx.user.id, "source_verify", "source", s.id, result="blocked",
              reason="missing_license")
        db.commit()
        raise HTTPException(status_code=422, detail={"code": "source_license_required"})
    s.verified, s.verified_by, s.verified_at = True, ctx.user.id, utcnow()
    audit(db, ctx.user.id, "source_verify", "source", s.id)
    db.commit()
    return {"id": str(s.id), "verified": True}


@router.post("/plants/{plant_id}/sources", status_code=201)
def link_source(plant_id: uuid.UUID, body: LinkSourceIn, ctx: AuthContext = WRITE,
                db: Session = DB):
    p = _plant(db, plant_id)
    _fk_exists(db, Source, body.source_id)
    exists = db.scalar(
        select(PlantSource).where(
            PlantSource.plant_id == p.id,
            PlantSource.source_id == body.source_id,
            PlantSource.info_type == body.info_type,
        )
    )
    if exists is None:
        db.add(PlantSource(plant_id=p.id, source_id=body.source_id, info_type=body.info_type))
    _edited(p)
    audit(db, ctx.user.id, "plant_source_link", "plant", p.id)
    db.commit()
    return {"status": "ok"}


@router.post("/plants/{plant_id}/images", status_code=201)
def add_image(plant_id: uuid.UUID, body: ImageIn, ctx: AuthContext = WRITE, db: Session = DB):
    p = _plant(db, plant_id)
    _fk_exists(db, Source, body.source_id)
    img = PlantImage(plant_id=p.id, **body.model_dump())
    db.add(img)
    db.flush()
    audit(db, ctx.user.id, "image_add", "plant", p.id)
    db.commit()
    return {"id": str(img.id), "status": img.status}


@router.post("/images/{image_id}/approve")
def approve_image(image_id: uuid.UUID, ctx: AuthContext = REVIEW, db: Session = DB):
    img = db.get(PlantImage, image_id)
    if img is None:
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    img.status, img.approved_by = "approved", ctx.user.id
    audit(db, ctx.user.id, "image_approve", "image", img.id)
    db.commit()
    return {"status": "approved"}


@router.post("/plants/{plant_id}/distribution", status_code=201)
def add_distribution(plant_id: uuid.UUID, body: DistributionIn, ctx: AuthContext = WRITE,
                     db: Session = DB):
    p = _plant(db, plant_id)
    _fk_exists(db, Source, body.source_id)
    db.add(DistributionRecord(plant_id=p.id, **body.model_dump()))
    _edited(p)
    audit(db, ctx.user.id, "distribution_add", "plant", p.id)
    db.commit()
    return {"status": "ok"}


@router.post("/plants/{plant_id}/submit")
def submit_for_review(plant_id: uuid.UUID, ctx: AuthContext = WRITE, db: Session = DB):
    p = _plant(db, plant_id)
    if p.status != "draft":
        raise HTTPException(status_code=409, detail={"code": "not_draft"})
    p.status = "in_review"
    p.updated_at = utcnow()
    audit(db, ctx.user.id, "plant_submit", "plant", p.id)
    db.commit()
    return {"status": p.status}


@router.post("/plants/{plant_id}/publish")
def publish(plant_id: uuid.UUID, ctx: AuthContext = REVIEW, db: Session = DB):
    p = _plant(db, plant_id)
    blockers = publish_blockers(db, p)
    if blockers:
        audit(db, ctx.user.id, "plant_publish", "plant", p.id, result="blocked",
              blockers=blockers)
        db.commit()
        raise HTTPException(
            status_code=422, detail={"code": "publish_blocked", "blockers": blockers}
        )
    now = utcnow()
    p.status, p.reviewed_by, p.reviewed_at, p.published_at = "published", ctx.user.id, now, now
    audit(db, ctx.user.id, "plant_publish", "plant", p.id)
    db.commit()
    return {"status": p.status}


@router.post("/plants/{plant_id}/unpublish")
def unpublish(plant_id: uuid.UUID, ctx: AuthContext = REVIEW, db: Session = DB):
    p = _plant(db, plant_id)
    p.status, p.published_at = "in_review", None
    audit(db, ctx.user.id, "plant_unpublish", "plant", p.id)
    db.commit()
    return {"status": p.status}
