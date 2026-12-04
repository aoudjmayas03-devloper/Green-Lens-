import uuid
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, client_ip, get_optional_auth
from app.core.config import get_settings
from app.core.ratelimit import limiter
from app.db.models import IdentificationJob, UserReport
from app.db.session import get_db
from app.services.images import ImageError, sanitize
from app.services.storage import LocalStorage, get_storage

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("", status_code=201)
def create_report(
    request: Request,
    kind: Literal["wrong_identification", "suggest_name", "other"] = Form(...),  # noqa: B008
    job_id: uuid.UUID | None = Form(default=None),  # noqa: B008
    suggested_name: str | None = Form(default=None, max_length=200),  # noqa: B008
    note: str | None = Form(default=None, max_length=1000),  # noqa: B008
    image: UploadFile | None = File(default=None),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    ctx: AuthContext | None = Depends(get_optional_auth),  # noqa: B008
    storage: LocalStorage = Depends(get_storage),  # noqa: B008
):
    limiter.hit(f"report:ip:{client_ip(request)}", 10, 3600)
    if job_id is not None:
        job = db.get(IdentificationJob, job_id)
        owner_ok = job is not None and (job.user_id is None or (ctx and job.user_id == ctx.user.id))
        if not owner_ok:
            raise HTTPException(status_code=404, detail={"code": "job_not_found"})
    rep = UserReport(
        user_id=ctx.user.id if ctx else None,
        job_id=job_id,
        kind=kind,
        suggested_name=(suggested_name or "").strip() or None,
        note=(note or "").strip() or None,
    )
    db.add(rep)
    db.flush()
    if image is not None:
        raw = image.file.read(get_settings().max_image_bytes + 1)
        if len(raw) > get_settings().max_image_bytes:
            raise HTTPException(status_code=413, detail={"code": "image_too_large"})
        try:
            data = sanitize(raw)
        except ImageError as e:
            raise HTTPException(status_code=400, detail={"code": e.code}) from None
        rep.image_key = f"reports/{rep.id}.jpg"
        storage.save(rep.image_key, data)
    db.commit()
    return {"id": str(rep.id), "status": rep.status}
