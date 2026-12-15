import base64
import json
import logging
import re
from dataclasses import dataclass

import httpx
from fastapi import HTTPException

from app.core.config import get_settings

# Les requêtes HTTP peuvent contenir des clés API : ne jamais les journaliser.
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
            "nb-results": 1,
        }
        url = f"{s.plantnet_base_url}/v2/identify/{s.plantnet_project}"
        try:
            with httpx.Client(timeout=s.ident_timeout_seconds, transport=self._transport) as c:
                r = c.post(url, params=params, files=files, data={"organs": organs})
        except httpx.TimeoutException:
            raise ProviderError("ai_timeout") from None
        except httpx.HTTPError:
            raise ProviderError("ai_unreachable") from None
        if r.status_code == 404:
            return ProviderResult([], None)
        if r.status_code == 429:
            raise ProviderError("ai_quota")
        if r.status_code >= 400:
            raise ProviderError("ai_error")
        try:
            data = r.json()
            cands = []
            for item in data.get("results", [])[:1]:
                sp = item["species"]
                fam = (sp.get("family") or {}).get("scientificNameWithoutAuthor")
                cands.append(
                    Candidate(sp["scientificNameWithoutAuthor"], float(item["score"]), fam)
                )
            return ProviderResult(cands, data.get("version"))
        except (KeyError, TypeError, ValueError):
            raise ProviderError("ai_error") from None


class CloudflareLlamaVisionProvider:
    """Second opinion visuel Llama 3.2 Vision ; la clé reste côté backend."""

    def __init__(self, transport: httpx.BaseTransport | None = None):
        self._transport = transport

    def identify(self, image: bytes) -> Candidate | None:
        s = get_settings()
        if not s.llama_vision_configured:
            raise ProviderError("ai_not_configured")

        image_uri = "data:image/jpeg;base64," + base64.b64encode(image).decode("ascii")
        prompt = (
            "You are assisting a botanical image identification system. Examine the plant in "
            "the attached image. Return ONLY valid JSON with exactly these keys: "
            '{"is_plant": true or false, "scientific_name": "Genus species" or null, "confidence": 0.0}. '
            "Use a binomial scientific name only when the visible features support a clear "
            "species-level identification. Do not guess. If the image is unclear, the subject "
            "is not a plant, or you cannot confidently distinguish the species, set "
            '"scientific_name" to null. Also return confidence as a number from 0 to 1 '
            "representing your estimated confidence in that exact species identification. "
            "Return confidence 0 when scientific_name is null."
        )
        body = {
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": image_uri}},
                    ],
                }
            ],
            "max_tokens": 120,
            "temperature": 0,
        }
        url = (
            "https://api.cloudflare.com/client/v4/accounts/"
            f"{s.cloudflare_account_id.strip()}/ai/run/{s.llama_vision_model}"
        )
        try:
            with httpx.Client(timeout=s.llama_timeout_seconds, transport=self._transport) as client:
                response = client.post(
                    url,
                    headers={
                        "Authorization": f"Bearer {s.cloudflare_api_token.get_secret_value()}",
                        "Content-Type": "application/json",
                    },
                    json=body,
                )
        except httpx.TimeoutException:
            raise ProviderError("ai_timeout") from None
        except httpx.HTTPError:
            raise ProviderError("ai_unreachable") from None

        if response.status_code == 429:
            raise ProviderError("ai_quota")
        if response.status_code in (401, 403):
            raise ProviderError("ai_not_configured")
        if response.status_code >= 400:
            raise ProviderError("ai_error")

        try:
            payload = response.json()
            result = payload.get("result", payload)
            raw = result.get("response") if isinstance(result, dict) else result
            if isinstance(raw, dict):
                parsed = raw
            elif isinstance(raw, str):
                match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
                parsed = json.loads(match.group(0)) if match else {}
            else:
                parsed = {}
            if not parsed.get("is_plant"):
                return None
            name = parsed.get("scientific_name")
            if not isinstance(name, str) or not name.strip():
                return None
            confidence = float(parsed.get("confidence", 0))
            if not 0 <= confidence <= 1:
                return None
            return Candidate(name.strip(), confidence)
        except (ValueError, TypeError, AttributeError):
            raise ProviderError("ai_error") from None


def _species_key(name: str | None) -> tuple[str, str] | None:
    if not isinstance(name, str) or not name.strip():
        return None
    words = re.findall(r"[a-z]+(?:-[a-z]+)?", name.casefold())
    return (words[0], words[1]) if len(words) >= 2 else None


class HybridPlantProvider:
    """Compare les avis PlantNet et Llama Vision et retient le score estimé le plus élevé."""

    def __init__(
        self,
        plantnet: PlantNetProvider | None = None,
        llama: CloudflareLlamaVisionProvider | None = None,
    ):
        self.plantnet = plantnet or PlantNetProvider()
        self.llama = llama
        self.name = "plantnet+llama-3.2-vision" if llama else "plantnet"

    def identify(self, images: list[bytes], organs: list[str], lang: str) -> ProviderResult:
        plantnet_result = self.plantnet.identify(images, organs, lang)
        llama_candidate = None
        llama_version = None
        if self.llama is not None and images:
            try:
                llama_candidate = self.llama.identify(images[0])
                if llama_candidate is not None:
                    llama_version = "llama-3.2-11b-vision"
            except ProviderError:
                # Llama is a second opinion; its outage must not disable PlantNet.
                llama_candidate = None

        plantnet_candidate = (
            plantnet_result.candidates[0] if plantnet_result.candidates else None
        )
        available = [c for c in (plantnet_candidate, llama_candidate) if c is not None]
        if not available:
            return ProviderResult([], f"{plantnet_result.model_version or 'plantnet'}+llama-no-result")

        # Both services provide model-estimated scores. They are not scientifically
        # calibrated against each other; the higher estimate is used as requested.
        winner = max(available, key=lambda candidate: candidate.score)
        if plantnet_candidate and llama_candidate:
            version = (
                f"{plantnet_result.model_version or 'plantnet'}+llama-3.2-11b-vision"
                f"-compared-{ 'agreement' if _species_key(plantnet_candidate.scientific_name) == _species_key(llama_candidate.scientific_name) else 'different' }"
            )
        elif llama_candidate:
            version = f"llama-3.2-11b-vision-only"
        else:
            version = plantnet_result.model_version or "plantnet"
        return ProviderResult([winner], version)


def get_provider() -> HybridPlantProvider:
    s = get_settings()
    if not s.plantnet_api_key.get_secret_value():
        raise HTTPException(status_code=503, detail={"code": "ai_not_configured"})
    # Llama is optional: if its credentials or license settings are incomplete,
    # keep the primary PlantNet identification service available.
    llama = CloudflareLlamaVisionProvider() if s.llama_vision_configured else None
    return HybridPlantProvider(llama=llama)
