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
