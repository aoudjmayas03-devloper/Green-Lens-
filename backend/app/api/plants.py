import re
import uuid
from typing import Literal
from urllib.parse import quote

import httpx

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
from app.services.botanical_research import research_species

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


@router.get("/research")
def plant_research(name: str = Query(min_length=3, max_length=200)):
    """Build a sourced plant report using GBIF, Kew/Google search links and Commons images."""
    query = name.strip()
    if len(query) < 3:
        raise HTTPException(status_code=422, detail={"code": "name_too_short"})

    taxonomy = research_species(query)
    encoded = quote(query)
    images = []
    try:
        response = httpx.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": f'filetype:bitmap "{query}"',
                "gsrnamespace": 6,
                "gsrlimit": 5,
                "prop": "imageinfo",
                "iiprop": "url|extmetadata",
                "iiurlwidth": 1000,
                "format": "json",
            },
            headers={"User-Agent": "GreenLensDZ/1.0 (botanical information viewer)"},
            timeout=8.0,
        )
        response.raise_for_status()
        pages = response.json().get("query", {}).get("pages", {})
        for page in pages.values():
            info = (page.get("imageinfo") or [{}])[0]
            meta = info.get("extmetadata") or {}

            def meta_text(key: str) -> str | None:
                value = meta.get(key, {}).get("value")
                if not value:
                    return None
                # Commons metadata may contain HTML; keep the report text-only.
                return re.sub(r"<[^>]*>", "", str(value)).strip()[:500]

            title = page.get("title", "")
            images.append(
                {
                    "title": title,
                    "url": info.get("url"),
                    "thumbnail": info.get("thumburl") or info.get("url"),
                    "license": meta_text("LicenseShortName"),
                    "artist": meta_text("Artist"),
                    "description": meta_text("ImageDescription"),
                    "source_url": (
                        "https://commons.wikimedia.org/wiki/"
                        + quote(title.replace(" ", "_"), safe="()_")
                    ),
                }
            )
    except (httpx.HTTPError, ValueError, TypeError):
        # Image search is optional; the report remains usable without it.
        images = []

    return {
        "queried_name": query,
        "scientific_name": taxonomy.get("accepted_name") or query,
        "matched": taxonomy.get("matched", False),
        "family": taxonomy.get("family"),
        "kingdom": taxonomy.get("kingdom"),
        "phylum": taxonomy.get("phylum"),
        "class": taxonomy.get("class"),
        "order": taxonomy.get("order"),
        "genus": taxonomy.get("genus"),
        "species": taxonomy.get("species"),
        "rank": taxonomy.get("rank"),
        "match_confidence": taxonomy.get("match_confidence"),
        "algeria_occurrences": taxonomy.get("algeria_occurrences"),
        "gbif_taxon_key": taxonomy.get("gbif_taxon_key"),
        "images": images,
        "google_search_url": f"https://www.google.com/search?q={encoded}+plant",
        "google_images_url": f"https://www.google.com/search?tbm=isch&q={encoded}+plant",
        "kew_search_url": f"https://powo.science.kew.org/results?q={encoded}",
        "gbif_search_url": f"https://www.gbif.org/species/search?q={encoded}",
        "sources": taxonomy.get("sources", []),
    }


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


@map_router.get("/gbif")
def gbif_map_points(
    name: str = Query(min_length=3, max_length=200),
    limit: int = Query(default=200, ge=1, le=300),
):
    """Return georeferenced GBIF occurrences for a searched plant taxon."""
    query = name.strip()
    if len(query) < 3:
        raise HTTPException(status_code=422, detail={"code": "name_too_short"})

    try:
        match_response = httpx.get(
            "https://api.gbif.org/v1/species/match",
            params={"name": query},
            timeout=6.0,
        )
        match_response.raise_for_status()
        match = match_response.json()
        taxon_key = match.get("usageKey") or match.get("acceptedUsageKey")
        if not taxon_key or match.get("matchType") == "NONE":
            return {
                "type": "FeatureCollection",
                "features": [],
                "matched": False,
                "total": 0,
                "source": "GBIF",
            }

        occurrence_response = httpx.get(
            "https://api.gbif.org/v1/occurrence/search",
            params={
                "taxonKey": taxon_key,
                "hasCoordinate": "true",
                "limit": limit,
                "offset": 0,
            },
            timeout=10.0,
        )
        occurrence_response.raise_for_status()
        occurrence_data = occurrence_response.json()
    except (httpx.HTTPError, ValueError, TypeError):
        raise HTTPException(
            status_code=502,
            detail={"code": "gbif_unavailable"},
        ) from None

    accepted_name = match.get("scientificName") or match.get("canonicalName") or query
    features = []
    for record in occurrence_data.get("results", []):
        latitude = record.get("decimalLatitude")
        longitude = record.get("decimalLongitude")
        if latitude is None or longitude is None:
            continue
        try:
            latitude, longitude = float(latitude), float(longitude)
        except (TypeError, ValueError):
            continue
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            continue

        occurrence_id = record.get("key")
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [longitude, latitude],
                },
                "properties": {
                    "source": "GBIF",
                    "scientific_name": accepted_name,
                    "region": (
                        record.get("locality")
                        or record.get("stateProvince")
                        or record.get("country")
                    ),
                    "country": record.get("country"),
                    "year": record.get("year"),
                    "basis_of_record": record.get("basisOfRecord"),
                    "dataset_name": record.get("datasetName"),
                    "occurrence_id": occurrence_id,
                    "occurrence_url": (
                        f"https://www.gbif.org/occurrence/{occurrence_id}"
                        if occurrence_id
                        else None
                    ),
                },
            }
        )

    return {
        "type": "FeatureCollection",
        "features": features,
        "matched": True,
        "scientific_name": accepted_name,
        "taxon_key": taxon_key,
        "total": occurrence_data.get("count", len(features)),
        "source": "GBIF",
    }
