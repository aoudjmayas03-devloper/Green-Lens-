import io
import json

import httpx
import pytest
from PIL import Image
from sqlalchemy import select

from app.core.config import get_settings
from app.db.models import IdentificationJob
from app.main import app
from app.services.provider import (Candidate, CloudflareLlamaVisionProvider, HybridPlantProvider, PlantNetProvider, ProviderError, ProviderResult, get_provider)
from tests.test_auth import auth, full_signup
from tests.test_plants import P, ready_plant, team

URL = "/api/v1/identifications"


def png(size=(200, 200)):
    b = io.BytesIO()
    Image.new("RGB", size, (10, 120, 40)).save(b, "PNG")
    return b.getvalue()


def jpeg_with_exif():
    ex = Image.Exif()
    ex[0x010F] = "TestCam"
    ex[0x0132] = "2026:01:01 10:00:00"
    b = io.BytesIO()
    Image.new("RGB", (200, 200), (1, 2, 3)).save(b, "JPEG", exif=ex)
    return b.getvalue()


class FakeProvider:
    name = "plantnet"

    def __init__(self):
        self.calls = []
        self.error = None
        self.result = ProviderResult(
            [Candidate("Olea europaea", 0.91, "Oleaceae"), Candidate("Olea cuspidata", 0.05),
             Candidate("Ligustrum vulgare", 0.02)],
            "v-test",
        )

    def identify(self, images, organs, lang):
        self.calls.append((images, organs, lang))
        if self.error:
            raise ProviderError(self.error)
        return self.result


@pytest.fixture
def provider(client):
    p = FakeProvider()
    app.dependency_overrides[get_provider] = lambda: p
    return p


@pytest.fixture
def uploads(tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "upload_dir", str(tmp_path))
    return tmp_path


def post(client, n=2, headers=None, data=None, content=None):
    files = [("images", (f"{i}.png", content or png(), "image/png")) for i in range(n)]
    return client.post(URL, files=files, data=data or {"lang": "fr"}, headers=headers or {})


def test_guest_identify_top3_with_levels(client, provider, session_factory):
    r = post(client, data={"lang": "fr", "organs": ["leaf", "flower"]})
    assert r.status_code == 200
    j = r.json()
    assert [c["level"] for c in j["candidates"]] == ["high"]
    assert j["certain"] is True and j["disclaimer_key"]
    assert provider.calls[0][1] == ["leaf", "flower"]
    with session_factory() as db:
        job = db.scalar(select(IdentificationJob))
    assert job.user_id is None and job.image_keys is None and job.status == "succeeded"


def test_uncertain_result_message(client, provider):
    provider.result = ProviderResult([Candidate("Olea europaea", 0.5)], "v")
    mid = post(client).json()
    assert mid["certain"] is False and mid["candidates"] == []
    provider.result = ProviderResult([Candidate("Olea europaea", 0.2)], "v")
    j = post(client).json()
    assert j["certain"] is False and j["message_key"] == "result_uncertain_try_clearer_photos"
    provider.result = ProviderResult([], None)
    j = post(client).json()
    assert j["certain"] is False and j["candidates"] == []


def test_database_match_only_for_published(client, sender, session_factory, provider):
    ed, rv = team(client, sender, session_factory)
    pid, sid = ready_plant(client, ed)  # Olea europaea
    ready_plant(client, ed, sci="Olea cuspidata")  # reste en revue, non publiée
    client.post(f"{P}/sources/{sid}/verify", headers=auth(rv))
    assert client.post(f"{P}/plants/{pid}/publish", headers=auth(rv)).status_code == 200
    c = post(client).json()["candidates"]
    assert len(c) == 1
    assert c[0]["in_database"] is True and c[0]["plant_id"] == pid


def test_validation_errors(client, provider):
    assert post(client, n=6).status_code == 422
    r = client.post(URL, files=[("images", ("a.txt", b"not an image", "text/plain"))])
    assert r.status_code == 400 and r.json()["detail"]["code"] == "invalid_image"
    assert post(client, content=png((50, 50))).json()["detail"]["code"] == "image_too_small"
    assert post(client, data={"organs": ["x", "y"]}).status_code == 422
    assert provider.calls == []


def test_oversized_image_rejected(client, provider, monkeypatch):
    monkeypatch.setattr(get_settings(), "max_image_bytes", 500)
    assert post(client, n=1).status_code == 413


def test_exif_is_stripped_before_sending(client, provider):
    files = [("images", ("a.jpg", jpeg_with_exif(), "image/jpeg"))]
    assert client.post(URL, files=files).status_code == 200
    sent = provider.calls[0][0][0]
    assert len(Image.open(io.BytesIO(sent)).getexif()) == 0


def test_keep_requires_login_and_training_requires_keep(client, sender, provider, uploads):
    assert post(client, data={"keep": "true"}).status_code == 401
    token = full_signup(client, sender)
    h = auth(token)
    assert post(client, headers=h, data={"allow_training": "true"}).status_code == 422
    assert not list(uploads.rglob("*.jpg"))


def test_keep_then_delete_images_and_job(client, sender, provider, uploads):
    token = full_signup(client, sender)
    h = auth(token)
    j = post(client, headers=h, data={"keep": "true"}).json()
    assert j["images_kept"] is True and len(list(uploads.rglob("*.jpg"))) == 2
    assert client.delete(f"{URL}/{j['job_id']}/images", headers=h).status_code == 204
    assert not list(uploads.rglob("*.jpg"))
    assert client.get(f"{URL}/{j['job_id']}", headers=h).json()["images_kept"] is False
    assert client.delete(f"{URL}/{j['job_id']}", headers=h).status_code == 204
    assert client.get(f"{URL}/{j['job_id']}", headers=h).status_code == 404


def test_history_is_private(client, sender, provider):
    t1 = full_signup(client, sender, "u1@example.com")
    t2 = full_signup(client, sender, "u2@example.com")
    j = post(client, headers=auth(t1)).json()
    assert len(client.get(URL, headers=auth(t1)).json()) == 1
    assert client.get(URL, headers=auth(t2)).json() == []
    assert client.get(f"{URL}/{j['job_id']}", headers=auth(t2)).status_code == 404
    assert client.get(URL).status_code == 401


@pytest.mark.parametrize("code,http", [("ai_timeout", 504), ("ai_quota", 503), ("ai_error", 502)])
def test_provider_errors_are_mapped_and_logged(client, provider, session_factory, code, http):
    provider.error = code
    r = post(client)
    assert r.status_code == http and r.json()["detail"]["code"] == code
    with session_factory() as db:
        job = db.scalar(select(IdentificationJob))
    assert job.status == "failed" and job.error_code == code


def test_not_configured_returns_503(client):
    app.dependency_overrides.pop(get_provider, None)
    r = post(client)
    assert r.status_code == 503 and r.json()["detail"]["code"] == "ai_not_configured"


def test_provider_falls_back_to_plantnet_when_llama_is_incomplete(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "plantnet_api_key", type(settings.secret_key)("plantnet-test-key"))
    monkeypatch.setattr(settings, "llama_vision_enabled", True)
    monkeypatch.setattr(settings, "llama_license_accepted", True)
    monkeypatch.setattr(settings, "cloudflare_account_id", "")
    monkeypatch.setattr(settings, "cloudflare_api_token", type(settings.secret_key)(""))

    provider = get_provider()
    assert provider.llama is None
    assert provider.name == "plantnet"


def test_plantnet_response_parsing_and_errors(monkeypatch):
    monkeypatch.setattr(get_settings(), "plantnet_api_key", type(get_settings().secret_key)("k"))
    body = {"version": "2026-01", "results": [
        {"score": 0.8, "species": {"scientificNameWithoutAuthor": "Olea europaea",
                                   "family": {"scientificNameWithoutAuthor": "Oleaceae"}}}]}
    seen = {}

    def handler(request: httpx.Request):
        seen["url"] = str(request.url)
        return httpx.Response(200, json=body)

    p = PlantNetProvider(transport=httpx.MockTransport(handler))
    res = p.identify([png()], ["auto"], "fr")
    assert res.candidates[0].scientific_name == "Olea europaea" and res.model_version == "2026-01"
    assert "/v2/identify/" in seen["url"]
    for status, expect in [(429, "ai_quota"), (500, "ai_error")]:
        p = PlantNetProvider(transport=httpx.MockTransport(lambda r, s=status: httpx.Response(s)))
        with pytest.raises(ProviderError) as e:
            p.identify([png()], ["auto"], "fr")
        assert e.value.code == expect
    p = PlantNetProvider(transport=httpx.MockTransport(lambda r: httpx.Response(404)))
    assert p.identify([png()], ["auto"], "fr").candidates == []



def test_llama_vision_reads_image_and_returns_scientific_name(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "cloudflare_account_id", "test-account")
    monkeypatch.setattr(settings, "cloudflare_api_token", type(settings.secret_key)("test-token"))
    monkeypatch.setattr(settings, "llama_vision_enabled", True)
    monkeypatch.setattr(settings, "llama_license_accepted", True)
    seen = {}

    def handler(request: httpx.Request):
        seen["url"] = str(request.url)
        seen["authorization"] = request.headers.get("authorization")
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={"result": {"response": '{"is_plant": true, "scientific_name": "Olea europaea", "confidence": 0.89}'}},
        )

    vision = CloudflareLlamaVisionProvider(transport=httpx.MockTransport(handler))
    assert vision.identify(png()).scientific_name == "Olea europaea"
    assert vision.identify(png()).score == 0.89
    assert "/ai/run/@cf/meta/llama-3.2-11b-vision-instruct" in seen["url"]
    assert seen["authorization"] == "Bearer test-token"
    image_part = seen["body"]["messages"][0]["content"][1]
    assert image_part["type"] == "image_url"
    assert image_part["image_url"]["url"].startswith("data:image/jpeg;base64,")


def test_hybrid_provider_selects_highest_confidence_from_both_engines():
    class StubPlantNet:
        name = "plantnet"

        def identify(self, images, organs, lang):
            return ProviderResult([Candidate("Olea europaea", 0.93, "Oleaceae")], "plantnet-test")

    class StubLlama:
        def __init__(self, name, score=0.88):
            self.name = name
            self.score = score

        def identify(self, image):
            return Candidate(self.name, self.score) if self.name else None

    agreed = HybridPlantProvider(plantnet=StubPlantNet(), llama=StubLlama("Olea europaea"))
    result = agreed.identify([png()], ["leaf"], "fr")
    assert len(result.candidates) == 1
    assert "llama-3.2-11b-vision-compared-agreement" in result.model_version

    disagreed_lower = HybridPlantProvider(plantnet=StubPlantNet(), llama=StubLlama("Olea cuspidata", 0.72))
    result = disagreed_lower.identify([png()], ["leaf"], "fr")
    assert result.candidates[0].scientific_name == "Olea europaea"

    disagreed_higher = HybridPlantProvider(plantnet=StubPlantNet(), llama=StubLlama("Olea cuspidata", 0.97))
    result = disagreed_higher.identify([png()], ["leaf"], "fr")
    assert result.candidates[0].scientific_name == "Olea cuspidata"
    assert result.candidates[0].score == 0.97

    unclear = HybridPlantProvider(plantnet=StubPlantNet(), llama=StubLlama(None))
    result = unclear.identify([png()], ["leaf"], "fr")
    assert result.candidates[0].scientific_name == "Olea europaea"


def test_reports_and_admin_monitoring(client, sender, session_factory, provider, uploads):
    ed, rv = team(client, sender, session_factory)
    job = post(client).json()["job_id"]
    r = client.post(
        "/api/v1/reports",
        data={"kind": "wrong_identification", "job_id": job, "suggested_name": "Olea cuspidata",
              "note": "feuilles étroites"},
        files={"image": ("r.png", png(), "image/png")},
    )
    assert r.status_code == 201
    assert len(list(uploads.rglob("reports/*.jpg"))) == 1
    reports = client.get(f"{P}/reports", headers=auth(rv)).json()
    assert reports[0]["has_image"] is True and reports[0]["status"] == "open"
    rid = reports[0]["id"]
    assert client.post(f"{P}/reports/{rid}/status", headers=auth(ed), json={"status": "resolved"}).status_code == 403
    assert client.post(f"{P}/reports/{rid}/status", headers=auth(rv), json={"status": "resolved"}).status_code == 200
    stats = client.get(f"{P}/ai/stats", headers=auth(rv)).json()
    assert stats["jobs_by_status"]["succeeded"] == 1 and stats["open_reports"] == 0
    assert client.get(f"{P}/ai/stats").status_code == 401
