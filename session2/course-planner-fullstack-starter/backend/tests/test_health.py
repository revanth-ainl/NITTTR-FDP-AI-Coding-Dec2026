def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_frontend_is_served(client):
    assert "<html" in client.get("/").text
    assert client.get("/app.js").status_code == 200
    assert client.get("/login.html").status_code == 200
