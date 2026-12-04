import logging
from dataclasses import dataclass

import httpx
from fastapi import HTTPException

from app.core.config import get_settings

# La clé API voyage dans l'URL du service : on empêche toute journalisation des requêtes.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)


class ProviderError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass
class Candidate:
    scientific_name: str
    score: float
    family: str | None = None


@dataclass
class ProviderResult:
    candidates: list[Candidate]
    model_version: str | None = None


class PlantNetProvider:
    name = "plantnet"

    def __init__(self, transport: httpx.BaseTransport | None = None):
        self._transport = transport

    def identify(self, images: list[bytes], organs: list[str], lang: str) -> ProviderResult:
        s = get_settings()
        files = [("images", (f"img{i}.jpg", b, "image/jpeg")) for i, b in enumerate(images)]
        params = {
            "api-key": s.plantnet_api_key.get_secret_value(),
            "lang": lang,
            "nb-results": 3,
        }
        url = f"{s.plantnet_base_url}/v2/identify/{s.plantnet_project}"
        try:
            with httpx.Client(timeout=s.ident_timeout_seconds, transport=self._transport) as c:
                r = c.post(url, params=params, files=files, data={"organs": organs})
        except httpx.TimeoutException:
            raise ProviderError("ai_timeout") from None
        except httpx.HTTPError:
            raise ProviderError("ai_unreachable") from None
        if r.status_code == 404:  # aucune espèce trouvée
            return ProviderResult([], None)
        if r.status_code == 429:
            raise ProviderError("ai_quota")
        if r.status_code >= 400:
            raise ProviderError("ai_error")
        try:
            data = r.json()
            cands = []
            for item in data.get("results", [])[:3]:
                sp = item["species"]
                fam = (sp.get("family") or {}).get("scientificNameWithoutAuthor")
                cands.append(
                    Candidate(sp["scientificNameWithoutAuthor"], float(item["score"]), fam)
                )
            return ProviderResult(cands, data.get("version"))
        except (KeyError, TypeError, ValueError):
            raise ProviderError("ai_error") from None


def get_provider() -> PlantNetProvider:
    if not get_settings().plantnet_api_key.get_secret_value():
        raise HTTPException(status_code=503, detail={"code": "ai_not_configured"})
    return PlantNetProvider()
