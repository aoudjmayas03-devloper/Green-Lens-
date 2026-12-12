import uuid
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, require_permission
from app.core.security import utcnow
from app.db.models import IdentificationJob, UserReport
from app.db.session import get_db
from app.services.audit import audit

router = APIRouter(prefix="/admin", tags=["admin-ai"])
READ = Depends(require_permission("plants:read"))
REVIEW = Depends(require_permission("plants:review"))
DB = Depends(get_db)


class ReportStatusIn(BaseModel):
    status: Literal["open", "accepted", "rejected", "resolved"]


@router.get("/ai/stats")
def ai_stats(ctx: AuthContext = READ, db: Session = DB):
    by_status = dict(
        db.execute(select(IdentificationJob.status, func.count()).group_by(IdentificationJob.status)).all()
    )
    errors = dict(
        db.execute(
            select(IdentificationJob.error_code, func.count())
            .where(IdentificationJob.error_code.is_not(None))
            .group_by(IdentificationJob.error_code)
        ).all()
    )
    avg_ms = db.scalar(select(func.avg(IdentificationJob.duration_ms)))
    since = utcnow() - timedelta(hours=24)
    last_24h = db.scalar(
        select(func.count()).select_from(IdentificationJob).where(IdentificationJob.created_at >= since)
    )
    open_reports = db.scalar(
        select(func.count()).select_from(UserReport).where(UserReport.status == "open")
    )
    return {
        "jobs_by_status": by_status,  # « uncertain » = résultats à faible confiance
        "errors_by_code": errors,
        "avg_duration_ms": round(avg_ms) if avg_ms else None,
        "jobs_last_24h": last_24h,
        "open_reports": open_reports,
    }


@router.get("/reports")
def list_reports(
    status: str | None = Query(default=None, max_length=16),
    ctx: AuthContext = READ,
    db: Session = DB,
):
    stmt = select(UserReport).order_by(UserReport.created_at.desc()).limit(200)
    if status:
        stmt = stmt.where(UserReport.status == status)
    return [
        {
            "id": str(r.id),
            "kind": r.kind,
            "job_id": str(r.job_id) if r.job_id else None,
            "suggested_name": r.suggested_name,
            "note": r.note,
            "has_image": bool(r.image_key),
            "status": r.status,
            "created_at": r.created_at,
        }
        for r in db.scalars(stmt)
    ]


@router.post("/reports/{report_id}/status")
def set_report_status(report_id: uuid.UUID, body: ReportStatusIn, ctx: AuthContext = REVIEW,
                      db: Session = DB):
    r = db.get(UserReport, report_id)
    if r is None:
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    r.status = body.status
    audit(db, ctx.user.id, "report_status", "report", r.id, status=body.status)
    db.commit()
    return {"id": str(r.id), "status": r.status}
