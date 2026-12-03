from app import db
from tests.conftest import PASSWORD, USERNAME


def test_password_is_stored_hashed(client):
    conn = db.connect()
    stored = db.get_user_by_name(conn, USERNAME)["password_hash"]
    conn.close()
    assert stored.startswith("$argon2")
    assert PASSWORD not in stored


def test_wrong_password_rejected(client):
    r = client.post("/api/login", json={"username": USERNAME, "password": "wrong"})
    assert r.status_code == 401
    assert "session" not in r.cookies


def test_unknown_user_rejected(client):
    r = client.post("/api/login", json={"username": "nobody", "password": PASSWORD})
    assert r.status_code == 401


def test_login_sets_http_only_cookie(client):
    r = client.post("/api/login", json={"username": USERNAME, "password": PASSWORD})
    assert r.status_code == 200
    cookie = r.headers["set-cookie"]
    assert "session=" in cookie and "HttpOnly" in cookie and "SameSite=lax" in cookie


def test_me(signed_in):
    assert signed_in.get("/api/me").json() == {"username": USERNAME}


def test_me_requires_session(client):
    assert client.get("/api/me").status_code == 401


def test_logout_requires_session(client):
    assert client.post("/api/logout").status_code == 401


def test_logout_ends_session(signed_in):
    token = signed_in.cookies.get("session")
    assert signed_in.post("/api/logout").status_code == 200
    signed_in.cookies.set("session", token)  # replay the old cookie
    assert signed_in.get("/api/me").status_code == 401
