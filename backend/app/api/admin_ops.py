import uuid
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.api.admin_plants import _edited, _plant
from app.api.deps import AuthContext, require_permission
from app.core.security import utcnow
from app.db.models import (
    AuditLog,
    DistributionRecord,
    IdentificationJob,
    Plant,
    PlantImage,
    PlantSource,
    PlantTranslation,
    Source,
    User,
    UserReport,
    UserSession,
)
from app.db.session import get_db
from app.services.audit import audit
from app.services.publishing import publish_blockers

router = APIRouter(prefix="/admin", tags=["admin-ops"])
READ = Depends(require_permission("plants:read"))
WRITE = Depends(require_permission("plants:write"))
USERS_READ = Depends(require_permission("users:read"))
USERS_WRITE = Depends(require_permission("users:write"))
USERS_ROLES = Depends(require_permission("users:roles"))
AUDIT_READ = Depends(require_permission("audit:read"))
DB = Depends(get_db)

Role = Literal["user", "editor", "reviewer", "admin", "superadmin"]


@router.get("/plants/{plant_id}")
def plant_detail(plant_id: uuid.UUID, ctx: AuthContext = READ, db: Session = DB):
    p = _plant(db, plant_id)
    trs = db.scalars(select(PlantTranslation).where(PlantTranslation.plant_id == p.id)).all()
    srcs = db.execute(
        select(Source, PlantSource.info_type)
        .join(PlantSource, PlantSource.source_id == Source.id)
        .where(PlantSource.plant_id == p.id)
    ).all()
    imgs = db.scalars(select(PlantImage).where(PlantImage.plant_id == p.id)).all()
    dist = db.scalars(select(DistributionRecord).where(DistributionRecord.plant_id == p.id)).all()
    return {
        "id": str(p.id),
        "scientific_name": p.scientific_name,
        "family": p.family,
        "habit": p.habit,
        "origin_status": p.origin_status,
        "habitat": p.habitat,
        "flowering_months": p.flowering_months,
        "status": p.status,
        "reviewed_at": p.reviewed_at,
        "translations": [
            {"id": str(t.id), "lang": t.lang, "name": t.name, "description": t.description,
             "is_primary": t.is_primary, "region": t.region}
            for t in trs
        ],
        "sources": [
            {"source_id": str(s.id), "title": s.title, "verified": s.verified,
             "license": s.license, "info_type": info}
            for s, info in srcs
        ],
        "images": [
            {"id": str(i.id), "url": i.url, "rights_holder": i.rights_holder, "license": i.license,
             "attribution": i.attribution, "status": i.status}
            for i in imgs
        ],
        "distribution": [
            {"id": str(d.id), "region": d.region, "latitude": d.latitude, "longitude": d.longitude,
             "precision_m": d.precision_m, "record_year": d.record_year}
            for d in dist
        ],
        "publish_blockers": publish_blockers(db, p),
    }


@router.get("/sources")
def list_sources(ctx: AuthContext = READ, db: Session = DB):
    rows = db.scalars(select(Source).order_by(Source.created_at.desc()).limit(500)).all()
    return [
        {"id": str(s.id), "title": s.title, "publisher": s.publisher, "url": s.url,
         "license": s.license, "attribution": s.attribution, "verified": s.verified,
         "verified_at": s.verified_at}
        for s in rows
    ]


def _delete_child(db: Session, ctx: AuthContext, model, item_id: uuid.UUID, action: str):
    item = db.get(model, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    p = _plant(db, item.plant_id)
    db.delete(item)
    _edited(p)
    audit(db, ctx.user.id, action, "plant", p.id)
    db.commit()


@router.delete("/translations/{item_id}", status_code=204)
def delete_translation(item_id: uuid.UUID, ctx: AuthContext = WRITE, db: Session = DB):
    _delete_child(db, ctx, PlantTranslation, item_id, "translation_delete")


@router.delete("/distribution/{item_id}", status_code=204)
def delete_distribution(item_id: uuid.UUID, ctx: AuthContext = WRITE, db: Session = DB):
    _delete_child(db, ctx, DistributionRecord, item_id, "distribution_delete")


@router.delete("/images/{item_id}", status_code=204)
def delete_image(item_id: uuid.UUID, ctx: AuthContext = WRITE, db: Session = DB):
    _delete_child(db, ctx, PlantImage, item_id, "image_delete")


@router.delete("/plants/{plant_id}/sources/{source_id}", status_code=204)
def unlink_source(plant_id: uuid.UUID, source_id: uuid.UUID, ctx: AuthContext = WRITE,
                  db: Session = DB):
    p = _plant(db, plant_id)
    db.execute(
        PlantSource.__table__.delete().where(
            PlantSource.plant_id == p.id, PlantSource.source_id == source_id
        )
    )
    _edited(p)
    audit(db, ctx.user.id, "plant_source_unlink", "plant", p.id)
    db.commit()


@router.get("/analytics")
def analytics(ctx: AuthContext = READ, db: Session = DB):
    now = utcnow()
    week = now - timedelta(days=7)
    day = now - timedelta(hours=24)
    by_status = dict(db.execute(select(Plant.status, func.count()).group_by(Plant.status)).all())
    return {
        "users_total": db.scalar(select(func.count()).select_from(User)),
        "users_7d": db.scalar(select(func.count()).select_from(User).where(User.created_at >= week)),
        "plants_by_status": by_status,
        "identifications_total": db.scalar(select(func.count()).select_from(IdentificationJob)),
        "identifications_24h": db.scalar(
            select(func.count()).select_from(IdentificationJob).where(IdentificationJob.created_at >= day)
        ),
        "open_reports": db.scalar(
            select(func.count()).select_from(UserReport).where(UserReport.status == "open")
        ),
    }


@router.get("/audit")
def audit_log(
    action: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = AUDIT_READ,
    db: Session = DB,
):
    stmt = (
        select(AuditLog, User.email)
        .outerjoin(User, User.id == AuditLog.admin_id)
        .order_by(AuditLog.id.desc())
        .limit(limit)
        .offset(offset)
    )
    if action:
        stmt = stmt.where(AuditLog.action == action)
    return [
        {"id": a.id, "admin_id": str(a.admin_id), "admin_email": email, "action": a.action,
         "entity_type": a.entity_type, "entity_id": a.entity_id, "result": a.result,
         "detail": a.detail, "created_at": a.created_at}
        for a, email in db.execute(stmt)
    ]


@router.get("/users")
def list_users(
    q: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = USERS_READ,
    db: Session = DB,
):
    stmt = select(User).order_by(User.created_at.desc()).limit(limit).offset(offset)
    if q and q.strip():
        pat = "%" + q.strip().lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        stmt = stmt.where(func.lower(User.email).like(pat, escape="\\"))
    return [
        {"id": str(u.id), "email": u.email, "role": u.role, "status": u.status,
         "two_factor": bool(u.totp_enabled), "created_at": u.created_at}
        for u in db.scalars(stmt)
    ]


class StatusIn(BaseModel):
    status: Literal["active", "suspended"]


class RoleIn(BaseModel):
    role: Role


def _target_user(db: Session, ctx: AuthContext, user_id: uuid.UUID) -> User:
    u = db.get(User, user_id)
    if u is None:
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    if u.id == ctx.user.id:
        raise HTTPException(status_code=409, detail={"code": "cannot_modify_self"})
    return u


def _revoke_sessions(db: Session, user_id: uuid.UUID) -> None:
    db.execute(
        update(UserSession)
        .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )


@router.post("/users/{user_id}/status")
def set_user_status(user_id: uuid.UUID, body: StatusIn, ctx: AuthContext = USERS_WRITE,
                    db: Session = DB):
    u = _target_user(db, ctx, user_id)
    if u.role == "superadmin" and ctx.user.role != "superadmin":
        raise HTTPException(status_code=403, detail={"code": "forbidden"})
    u.status = body.status
    if body.status == "suspended":
        _revoke_sessions(db, u.id)
    audit(db, ctx.user.id, "user_status", "user", u.id, status=body.status)
    db.commit()
    return {"id": str(u.id), "status": u.status}


@router.post("/users/{user_id}/role")
def set_user_role(user_id: uuid.UUID, body: RoleIn, ctx: AuthContext = USERS_ROLES,
                  db: Session = DB):
    u = _target_user(db, ctx, user_id)
    u.role = body.role
    _revoke_sessions(db, u.id)  # l'utilisateur se reconnecte avec ses nouveaux droits (et son 2FA)
    audit(db, ctx.user.id, "user_role", "user", u.id, role=body.role)
    db.commit()
    return {"id": str(u.id), "role": u.role}
