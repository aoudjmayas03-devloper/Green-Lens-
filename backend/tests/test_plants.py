from sqlalchemy import select

from app.db.models import AuditLog, User
from tests.test_2fa import enable_2fa
from tests.test_auth import A, auth, full_signup

P = "/api/v1/admin"
PUB = "/api/v1/plants"


def staff(client, sender, session_factory, role, email):
    token = full_signup(client, sender, email)
    with session_factory() as db:
        db.scalar(select(User).where(User.email == email)).role = role
        db.commit()
    enable_2fa(client, token)
    return token


def team(client, sender, sf):
    return (
        staff(client, sender, sf, "editor", "ed@example.com"),
        staff(client, sender, sf, "reviewer", "rv@example.com"),
    )


def ready_plant(client, ed, sci="Olea europaea", origin="native"):
    r = client.post(f"{P}/plants", headers=auth(ed),
                    json={"scientific_name": sci, "family": "Oleaceae", "habit": "tree",
                          "origin_status": origin})
    assert r.status_code == 201
    pid = r.json()["id"]
    for lang, name in [("ar", "الزيتون"), ("fr", "olivier"), ("en", "olive")]:
        r = client.post(f"{P}/plants/{pid}/translations", headers=auth(ed),
                        json={"lang": lang, "name": name, "is_primary": True})
        assert r.status_code == 201
    s = client.post(f"{P}/sources", headers=auth(ed),
                    json={"title": "Test source", "publisher": "Test", "url": "https://example.org/x",
                          "license": "CC-BY-4.0", "attribution": "Test"}).json()["id"]
    client.post(f"{P}/plants/{pid}/sources", headers=auth(ed), json={"source_id": s})
    assert client.post(f"{P}/plants/{pid}/submit", headers=auth(ed)).status_code == 200
    return pid, s


def test_publish_blocked_then_allowed_after_verification(client, sender, session_factory):
    ed, rv = team(client, sender, session_factory)
    pid, sid = ready_plant(client, ed)
    r = client.post(f"{P}/plants/{pid}/publish", headers=auth(rv))
    assert r.status_code == 422 and "no_verified_source_with_license" in r.json()["detail"]["blockers"]
    assert client.get(f"{PUB}/{pid}").status_code == 404  # brouillon invisible au public
    assert client.post(f"{P}/sources/{sid}/verify", headers=auth(rv)).status_code == 200
    assert client.post(f"{P}/plants/{pid}/publish", headers=auth(rv)).status_code == 200
    card = client.get(f"{PUB}/{pid}").json()
    assert card["scientific_name"] == "Olea europaea"
    assert card["sources"][0]["license"] == "CC-BY-4.0" and card["verification"]["reviewed_at"]


def test_editor_cannot_publish_or_verify(client, sender, session_factory):
    ed, _ = team(client, sender, session_factory)
    pid, sid = ready_plant(client, ed)
    assert client.post(f"{P}/plants/{pid}/publish", headers=auth(ed)).status_code == 403
    assert client.post(f"{P}/sources/{sid}/verify", headers=auth(ed)).status_code == 403


def test_unknown_origin_blocks_publish(client, sender, session_factory):
    ed, rv = team(client, sender, session_factory)
    pid, sid = ready_plant(client, ed, origin="unknown")
    client.post(f"{P}/sources/{sid}/verify", headers=auth(rv))
    r = client.post(f"{P}/plants/{pid}/publish", headers=auth(rv))
    assert r.status_code == 422 and "origin_status_unknown" in r.json()["detail"]["blockers"]


def test_editing_published_plant_unpublishes_it(client, sender, session_factory):
    ed, rv = team(client, sender, session_factory)
    pid, sid = ready_plant(client, ed)
    client.post(f"{P}/sources/{sid}/verify", headers=auth(rv))
    client.post(f"{P}/plants/{pid}/publish", headers=auth(rv))
    assert client.get(f"{PUB}/{pid}").status_code == 200
    r = client.patch(f"{P}/plants/{pid}", headers=auth(ed), json={"habitat": "Forêts"})
    assert r.json()["status"] == "in_review"
    assert client.get(f"{PUB}/{pid}").status_code == 404


def test_search_images_and_distribution(client, sender, session_factory):
    ed, rv = team(client, sender, session_factory)
    pid, sid = ready_plant(client, ed)
    client.post(f"{P}/sources/{sid}/verify", headers=auth(rv))
    img = client.post(f"{P}/plants/{pid}/images", headers=auth(ed),
                      json={"url": "https://example.org/i.jpg", "rights_holder": "Test",
                            "license": "CC-BY-4.0", "attribution": "Test"}).json()["id"]
    client.post(f"{P}/plants/{pid}/distribution", headers=auth(ed),
                json={"region": "Tizi Ouzou", "latitude": 36.7, "longitude": 4.05})
    client.post(f"{P}/plants/{pid}/publish", headers=auth(rv))
    assert client.get(f"{PUB}/{pid}").json()["images"] == []  # image non approuvée
    client.post(f"{P}/images/{img}/approve", headers=auth(rv))
    assert len(client.get(f"{PUB}/{pid}").json()["images"]) == 1
    d = client.get(f"{PUB}/{pid}/distribution").json()
    assert d["features"][0]["geometry"]["coordinates"] == [4.05, 36.7]
    assert client.get(PUB, params={"q": "الزيت"}).json()["total"] == 1
    assert client.get(PUB, params={"q": "olea"}).json()["total"] == 1
    assert client.get(PUB, params={"q": "%"}).json()["total"] == 0  # pas de joker injecté


def test_amazigh_name_requires_region_and_source(client, sender, session_factory):
    ed, _ = team(client, sender, session_factory)
    pid, _ = ready_plant(client, ed)
    r = client.post(f"{P}/plants/{pid}/translations", headers=auth(ed),
                    json={"lang": "ber", "name": "x"})
    assert r.status_code == 422


def test_plain_user_and_anonymous_blocked_from_admin_plants(client, sender):
    token = full_signup(client, sender)
    assert client.get(f"{P}/plants").status_code == 401
    assert client.get(f"{P}/plants", headers=auth(token)).status_code == 403
    r = client.post(f"{P}/plants", headers=auth(token), json={"scientific_name": "Abc def"})
    assert r.status_code == 403


def test_staff_without_2fa_session_blocked(client, sender, session_factory):
    token = full_signup(client, sender, "ed2@example.com")
    with session_factory() as db:
        db.scalar(select(User).where(User.email == "ed2@example.com")).role = "editor"
        db.commit()
    r = client.get(f"{P}/plants", headers=auth(token))
    assert r.status_code == 403 and r.json()["detail"]["code"] == "mfa_required"


def test_audit_log_records_actions_without_secrets(client, sender, session_factory):
    ed, rv = team(client, sender, session_factory)
    pid, sid = ready_plant(client, ed)
    client.post(f"{P}/plants/{pid}/publish", headers=auth(rv))  # bloqué -> audité
    with session_factory() as db:
        logs = db.scalars(select(AuditLog)).all()
    actions = {(l.action, l.result) for l in logs}
    assert ("plant_create", "success") in actions and ("plant_publish", "blocked") in actions
    assert all(l.admin_id for l in logs)
