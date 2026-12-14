import time
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, client_ip, get_current_auth, get_optional_auth
from app.core.config import get_settings
from app.core.ratelimit import limiter
from app.db.models import IdentificationJob, Plant
from app.db.session import get_db
from app.services.botanical_research import research_candidates
from app.services.images import ImageError, sanitize
from app.services.provider import PlantNetProvider, ProviderError, get_provider
from app.services.storage import LocalStorage, get_storage

router = APIRouter(prefix="/identifications", tags=["identify"])

ORGANS = {"auto", "leaf", "flower", "fruit", "bark", "habit", "other"}
HTTP_FOR = {"ai_timeout": 504, "ai_quota": 503, "ai_unreachable": 502, "ai_error": 502, "ai_not_configured": 503}
MAX_REQUEST_BYTES = 45_000_000


def _level(score: float) -> str:
    s = get_settings()
    return "high" if score >= s.ident_high else "medium" if score >= s.ident_medium else "low"


def _owned_job(db: Session, job_id: uuid.UUID, ctx: AuthContext) -> IdentificationJob:
    job = db.get(IdentificationJob, job_id)
    if job is None or job.user_id != ctx.user.id:
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    return job


def _public(job: IdentificationJob) -> dict:
    stored_candidates = job.candidates or []
    top = stored_candidates[0]["score"] if stored_candidates else 0.0
    certain = bool(stored_candidates) and top >= get_settings().ident_high
    cands = stored_candidates[:1] if certain else []
    return {
        "job_id": str(job.id),
        "status": job.status,
        "certain": certain,
        "message_key": None if certain else "result_uncertain_try_clearer_photos",
        "candidates": cands,
        "images_kept": bool(job.keep_images and job.image_keys),
        "disclaimer_key": "confidence_is_model_estimate_not_scientific_confirmation",
    }


@router.post("")
def identify(
    request: Request,
    images: list[UploadFile] = File(...),  # noqa: B008
    organs: list[str] = Form(default=[]),  # noqa: B008
    lang: Literal["ar", "fr", "en"] = Form("fr"),  # noqa: B008
    keep: bool = Form(False),  # noqa: B008
    allow_training: bool = Form(False),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    provider: PlantNetProvider = Depends(get_provider),  # noqa: B008
    ctx: AuthContext | None = Depends(get_optional_auth),  # noqa: B008
    storage: LocalStorage = Depends(get_storage),  # noqa: B008
):
    s = get_settings()
    limiter.hit(f"ident:ip:{client_ip(request)}", 20, 3600)
    if int(request.headers.get("content-length", "0") or 0) > MAX_REQUEST_BYTES:
        raise HTTPException(status_code=413, detail={"code": "request_too_large"})
    if not 1 <= len(images) <= s.max_images:
        raise HTTPException(status_code=422, detail={"code": "images_count_1_to_5"})
    if keep and ctx is None:
        raise HTTPException(status_code=401, detail={"code": "login_required_to_keep"})
    if allow_training and not keep:
        raise HTTPException(status_code=422, detail={"code": "training_consent_requires_keep"})
    if len(organs) > len(images) or any(o not in ORGANS for o in organs):
        raise HTTPException(status_code=422, detail={"code": "invalid_organs"})
    organs = organs + ["auto"] * (len(images) - len(organs))

    clean: list[bytes] = []
    for f in images:
        raw = f.file.read(s.max_image_bytes + 1)
        if len(raw) > s.max_image_bytes:
            raise HTTPException(status_code=413, detail={"code": "image_too_large"})
        try:
            clean.append(sanitize(raw))
        except ImageError as e:
            raise HTTPException(status_code=400, detail={"code": e.code}) from None

    limiter.hit("ident:global", s.ident_daily_cap, 86400)  # protège le quota gratuit
    job = IdentificationJob(
        user_id=ctx.user.id if ctx else None,
        provider=provider.name,
        image_count=len(clean),
        keep_images=keep,
        training_consent=bool(allow_training and keep),
    )
    db.add(job)
    db.flush()
    t0 = time.monotonic()
    try:
        result = provider.identify(clean, organs, lang)
    except ProviderError as e:
        job.status, job.error_code = "failed", e.code
        job.duration_ms = int((time.monotonic() - t0) * 1000)
        db.commit()
        raise HTTPException(status_code=HTTP_FOR.get(e.code, 502), detail={"code": e.code}) from None
    job.duration_ms = int((time.monotonic() - t0) * 1000)
    job.model_version = result.model_version

    candidates = result.candidates[:1]
    names = [c.scientific_name.lower() for c in candidates]
    matched: dict[str, uuid.UUID] = {}
    if names:
        rows = db.execute(
            select(Plant.scientific_name, Plant.id).where(
                Plant.status == "published", func.lower(Plant.scientific_name).in_(names)
            )
        ).all()
        matched = {n.lower(): i for n, i in rows}
    research = research_candidates(names) if s.app_env != "test" else {}
    job.candidates = [
        {
            "scientific_name": c.scientific_name,
            "family": c.family,
            "score": round(c.score, 4),
            "level": _level(c.score),
            "in_database": c.scientific_name.lower() in matched,
            "plant_id": str(matched[c.scientific_name.lower()])
            if c.scientific_name.lower() in matched
            else None,
            "research": research.get(c.scientific_name.lower()),
        }
        for c in candidates
    ]
    top = candidates[0].score if candidates else 0.0
    job.status = "succeeded" if top >= s.ident_high else "uncertain"
    if keep:
        keys = []
        for i, data in enumerate(clean):
            key = f"jobs/{job.id}/{i}.jpg"
            storage.save(key, data)
            keys.append(key)
        job.image_keys = keys
    db.commit()
    return _public(job)


@router.get("")
def history(ctx: AuthContext = Depends(get_current_auth), db: Session = Depends(get_db)):  # noqa: B008
    jobs = db.scalars(
        select(IdentificationJob)
        .where(IdentificationJob.user_id == ctx.user.id)
        .order_by(IdentificationJob.created_at.desc())
        .limit(100)
    ).all()
    return [{**_public(j), "created_at": j.created_at} for j in jobs]


@router.get("/{job_id}")
def get_job(
    job_id: uuid.UUID,
    ctx: AuthContext = Depends(get_current_auth),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    return _public(_owned_job(db, job_id, ctx))


@router.delete("/{job_id}/images", status_code=204)
def delete_images(
    job_id: uuid.UUID,
    ctx: AuthContext = Depends(get_current_auth),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    storage: LocalStorage = Depends(get_storage),  # noqa: B008
):
    job = _owned_job(db, job_id, ctx)
    storage.delete_dir(f"jobs/{job.id}")
    job.image_keys, job.keep_images, job.training_consent = None, False, False
    db.commit()


@router.delete("/{job_id}", status_code=204)
def delete_job(
    job_id: uuid.UUID,
    ctx: AuthContext = Depends(get_current_auth),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    storage: LocalStorage = Depends(get_storage),  # noqa: B008
):
    job = _owned_job(db, job_id, ctx)
    storage.delete_dir(f"jobs/{job.id}")
    db.delete(job)
    db.commit()
