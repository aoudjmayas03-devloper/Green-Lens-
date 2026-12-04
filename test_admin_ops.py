from sqlalchemy import select

from app.db.models import User
from tests.test_auth import A, PW, auth, full_signup
from tests.test_plants import P, ready_plant, staff, team


def test_plant_detail_includes_blockers_and_children(client, sender, session_factory):
    ed, rv = team(client, sender, session_factory)
    pid, sid = ready_plant(client, ed)
    d = client.get(f"{P}/plants/{pid}", headers=auth(rv)).json()
    assert d["scientific_name"] == "Olea europaea" and len(d["translations"]) == 3
    assert d["publish_blockers"] == ["no_verified_source_with_license"]
    assert d["sources"][0]["verified"] is False
    assert client.get(f"{P}/plants/{pid}").status_code == 401


def test_delete_translation_unpublishes(client, sender, session_factory):
    ed, rv = team(client, sender, session_factory)
    pid, sid = ready_plant(client, ed)
    client.post(f"{P}/sources/{sid}/verify", headers=auth(rv))
    client.post(f"{P}/plants/{pid}/publish", headers=auth(rv))
    d = client.get(f"{P}/plants/{pid}", headers=auth(rv)).json()
    tid = next(t["id"] for t in d["translations"] if t["lang"] == "en")
    assert client.delete(f"{P}/translations/{tid}", headers=auth(ed)).status_code == 204
    d = client.get(f"{P}/plants/{pid}", headers=auth(rv)).json()
    assert d["status"] == "in_review" and "missing_name_en" in d["publish_blockers"]


def test_users_endpoints_restricted_to_admins(client, sender, session_factory):
    ed, rv = team(client, sender, session_factory)
    assert client.get(f"{P}/users", headers=auth(ed)).status_code == 403
    assert client.get(f"{P}/audit", headers=auth(rv)).status_code == 403
    adm = staff(client, sender, session_factory, "admin", "adm@example.com")
    users = client.get(f"{P}/users", headers=auth(adm)).json()
    assert {u["email"] for u in users} >= {"ed@example.com", "rv@example.com"}
    assert client.get(f"{P}/audit", headers=auth(adm)).status_code == 200


def test_suspend_revokes_sessions_and_blocks_login(client, sender, session_factory):
    victim = full_signup(client, sender, "victim@example.com")
    adm = staff(client, sender, session_factory, "admin", "adm@example.com")
    uid = next(u["id"] for u in client.get(f"{P}/users", headers=auth(adm)).json()
               if u["email"] == "victim@example.com")
    r = client.post(f"{P}/users/{uid}/status", headers=auth(adm), json={"status": "suspended"})
    assert r.status_code == 200
    assert client.get(f"{A}/me", headers=auth(victim)).status_code == 401
    r = client.post(f"{A}/login", json={"email": "victim@example.com", "password": PW})
    assert r.status_code == 401
    log = client.get(f"{P}/audit", headers=auth(adm), params={"action": "user_status"}).json()
    assert log[0]["admin_email"] == "adm@example.com" and log[0]["result"] == "success"


def test_cannot_modify_self_and_role_change_is_superadmin_only(client, sender, session_factory):
    full_signup(client, sender, "target@example.com")
    adm = staff(client, sender, session_factory, "admin", "adm@example.com")
    sup = staff(client, sender, session_factory, "superadmin", "sup@example.com")
    with session_factory() as db:
        me = db.scalar(select(User).where(User.email == "adm@example.com")).id
        target = db.scalar(select(User).where(User.email == "target@example.com")).id
    assert client.post(f"{P}/users/{me}/status", headers=auth(adm), json={"status": "suspended"}).status_code == 409
    assert client.post(f"{P}/users/{target}/role", headers=auth(adm), json={"role": "editor"}).status_code == 403
    assert client.post(f"{P}/users/{target}/role", headers=auth(sup), json={"role": "editor"}).status_code == 200
    with session_factory() as db:
        assert db.get(User, target).role == "editor"


def test_analytics_and_sources_list(client, sender, session_factory):
    ed, rv = team(client, sender, session_factory)
    ready_plant(client, ed)
    a = client.get(f"{P}/analytics", headers=auth(rv)).json()
    assert a["users_total"] == 2 and a["plants_by_status"]["in_review"] == 1
    s = client.get(f"{P}/sources", headers=auth(rv)).json()
    assert len(s) == 1 and s[0]["verified"] is False
