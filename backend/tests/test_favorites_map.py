from tests.test_auth import auth, full_signup
from tests.test_plants import P, ready_plant, team


def published(client, sender, sf):
    ed, rv = team(client, sender, sf)
    pid, sid = ready_plant(client, ed)
    client.post(f"{P}/plants/{pid}/distribution", headers=auth(ed),
                json={"region": "Blida", "latitude": 36.47, "longitude": 2.83})
    client.post(f"{P}/sources/{sid}/verify", headers=auth(rv))
    assert client.post(f"{P}/plants/{pid}/publish", headers=auth(rv)).status_code == 200
    return pid


def test_map_points_only_published_with_coordinates(client, sender, session_factory):
    assert client.get("/api/v1/map/points").json()["features"] == []
    pid = published(client, sender, session_factory)
    feats = client.get("/api/v1/map/points", params={"lang": "fr"}).json()["features"]
    assert len(feats) == 1 and feats[0]["properties"]["plant_id"] == pid
    assert feats[0]["properties"]["name"] == "olivier"
    assert feats[0]["geometry"]["coordinates"] == [2.83, 36.47]


def test_favorites_flow(client, sender, session_factory):
    pid = published(client, sender, session_factory)
    token = full_signup(client, sender, "fan@example.com")
    h = auth(token)
    assert client.get("/api/v1/favorites").status_code == 401
    assert client.put(f"/api/v1/favorites/{pid}", headers=h).status_code == 204
    assert client.put(f"/api/v1/favorites/{pid}", headers=h).status_code == 204  # idempotent
    favs = client.get("/api/v1/favorites", headers=h, params={"lang": "en"}).json()
    assert len(favs) == 1 and favs[0]["name"] == "olive"
    assert client.delete(f"/api/v1/favorites/{pid}", headers=h).status_code == 204
    assert client.get("/api/v1/favorites", headers=h).json() == []


def test_cannot_favorite_unpublished(client, sender, session_factory):
    ed, _ = team(client, sender, session_factory)
    pid, _ = ready_plant(client, ed)
    token = full_signup(client, sender, "fan2@example.com")
    r = client.put(f"/api/v1/favorites/{pid}", headers=auth(token))
    assert r.status_code == 404


def test_gbif_map_returns_global_occurrence_points(client, monkeypatch):
    from app.api import plants as plants_api

    class FakeResponse:
        def __init__(self, payload):
            self.payload = payload

        def raise_for_status(self):
            return None

        def json(self):
            return self.payload

    responses = iter([
        FakeResponse({
            "usageKey": 12345,
            "scientificName": "Olea europaea L.",
            "matchType": "EXACT",
        }),
        FakeResponse({
            "count": 2,
            "results": [
                {
                    "key": 987,
                    "decimalLatitude": 36.75,
                    "decimalLongitude": 3.05,
                    "country": "Algeria",
                    "year": 2024,
                    "basisOfRecord": "HUMAN_OBSERVATION",
                    "datasetName": "Test dataset",
                },
                {
                    "key": 988,
                    "decimalLatitude": None,
                    "decimalLongitude": None,
                },
            ],
        }),
    ])
    monkeypatch.setattr(plants_api.httpx, "get", lambda *args, **kwargs: next(responses))

    response = client.get("/api/v1/map/gbif", params={"name": "Olea europaea"})
    assert response.status_code == 200
    data = response.json()
    assert data["matched"] is True
    assert data["total"] == 2
    assert len(data["features"]) == 1
    feature = data["features"][0]
    assert feature["geometry"]["coordinates"] == [3.05, 36.75]
    assert feature["properties"]["source"] == "GBIF"
    assert feature["properties"]["occurrence_url"] == "https://www.gbif.org/occurrence/987"


def test_gbif_map_rejects_short_search(client):
    response = client.get("/api/v1/map/gbif", params={"name": "ab"})
    assert response.status_code == 422
