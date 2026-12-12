"""Fiches de DÉMONSTRATION en brouillon (aucune publication automatique).

Noms scientifiques et familles : classification courante. Statut d'origine laissé à
« unknown » et AUCUNE source : un relecteur doit compléter/vérifier avant publication.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Plant, PlantTranslation
from app.db.session import get_engine

DEMO = [
    ("Olea europaea", "Oleaceae", "tree", {"ar": "الزيتون", "fr": "Olivier", "en": "Olive"}),
    ("Quercus suber", "Fagaceae", "tree",
     {"ar": "البلوط الفليني", "fr": "Chêne-liège", "en": "Cork oak"}),
    ("Cedrus atlantica", "Pinaceae", "tree",
     {"ar": "أرز الأطلس", "fr": "Cèdre de l'Atlas", "en": "Atlas cedar"}),
    ("Pinus halepensis", "Pinaceae", "tree",
     {"ar": "صنوبر حلب", "fr": "Pin d'Alep", "en": "Aleppo pine"}),
    ("Opuntia ficus-indica", "Cactaceae", "succulent",
     {"ar": "التين الشوكي", "fr": "Figuier de Barbarie", "en": "Prickly pear"}),
]


def seed() -> int:
    created = 0
    with Session(get_engine()) as db:
        for sci, family, habit, names in DEMO:
            if db.scalar(select(Plant).where(Plant.scientific_name == sci)):
                continue
            p = Plant(scientific_name=sci, family=family, habit=habit, status="draft")
            db.add(p)
            db.flush()
            for lang, name in names.items():
                db.add(PlantTranslation(plant_id=p.id, lang=lang, name=name, is_primary=True))
            created += 1
        db.commit()
    return created
