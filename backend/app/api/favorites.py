import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, get_current_auth
from app.api.plants import _display_name
from app.db.models import Favorite, Plant, PlantTranslation
from app.db.session import get_db

router = APIRouter(prefix="/favorites", tags=["favorites"])


@router.get("")
def list_favorites(
    lang: Literal["ar", "fr", "en"] = "ar",
    ctx: AuthContext = Depends(get_current_auth),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    plants = db.scalars(
        select(Plant)
        .join(Favorite, Favorite.plant_id == Plant.id)
        .where(Favorite.user_id == ctx.user.id, Plant.status == "published")
        .order_by(Favorite.created_at.desc())
    ).all()
    out = []
    for p in plants:
        trs = list(db.scalars(select(PlantTranslation).where(PlantTranslation.plant_id == p.id)))
        out.append(
            {"plant_id": str(p.id), "scientific_name": p.scientific_name,
             "name": _display_name(trs, lang)}
        )
    return out


@router.put("/{plant_id}", status_code=204)
def add_favorite(
    plant_id: uuid.UUID,
    ctx: AuthContext = Depends(get_current_auth),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    p = db.get(Plant, plant_id)
    if p is None or p.status != "published":
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    exists = db.scalar(
        select(Favorite).where(Favorite.user_id == ctx.user.id, Favorite.plant_id == plant_id)
    )
    if exists is None:
        db.add(Favorite(user_id=ctx.user.id, plant_id=plant_id))
        db.commit()


@router.delete("/{plant_id}", status_code=204)
def remove_favorite(
    plant_id: uuid.UUID,
    ctx: AuthContext = Depends(get_current_auth),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    fav = db.scalar(
        select(Favorite).where(Favorite.user_id == ctx.user.id, Favorite.plant_id == plant_id)
    )
    if fav is not None:
        db.delete(fav)
        db.commit()
