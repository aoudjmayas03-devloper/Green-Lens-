import httpx

from app.services.botanical_research import research_candidates, research_species


def test_gbif_match_and_algeria_occurrences():
    def handler(request: httpx.Request):
        if request.url.path.endswith("/species/match"):
            return httpx.Response(
                200,
                json={
                    "usageKey": 123,
                    "scientificName": "Olea europaea L.",
                    "rank": "SPECIES",
                    "family": "Oleaceae",
                    "confidence": 98,
                    "matchType": "EXACT",
                },
            )
        return httpx.Response(200, json={"count": 42, "results": []})

    original = httpx.Client

    class FakeClient:
        def __init__(self, *args, **kwargs):
            self.client = original(*args, **kwargs, transport=httpx.MockTransport(handler))

        def __enter__(self):
            return self.client

        def __exit__(self, *args):
            self.client.close()

    import app.services.botanical_research as module

    module.httpx.Client = FakeClient
    try:
        data = research_species("Olea europaea")
    finally:
        module.httpx.Client = original

    assert data["matched"] is True
    assert data["accepted_name"] == "Olea europaea L."
    assert data["algeria_occurrences"] == 42
    assert any(source["name"] == "Plants of the World Online (Kew)" for source in data["sources"])


def test_research_candidates_limits_and_handles_duplicate_names(monkeypatch):
    import app.services.botanical_research as module

    calls = []

    def fake(name):
        calls.append(name)
        return {"queried_name": name, "matched": False, "sources": []}

    monkeypatch.setattr(module, "research_species", fake)
    result = research_candidates(
        ["Olea europaea", "Olea europaea", "Pinus halepensis", "Quercus ilex", "Vitis vinifera"]
    )
    assert len(result) == 3
    assert len(calls) == 3
