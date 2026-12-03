import pytest
from fastapi.testclient import TestClient

from app import ai, auth, db
from app.main import app

USERNAME, PASSWORD = "faculty", "correct-horse-battery"


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Set every variable explicitly so a real .env can never leak into tests.
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("APP_USERNAME", USERNAME)
    monkeypatch.setenv("APP_PASSWORD", PASSWORD)
    monkeypatch.setenv("OPENROUTER_API_KEY", "")
    monkeypatch.setenv("AI_MODEL", "")
    monkeypatch.setenv("AI_BASE_URL", "")

    def no_real_ai(*args, **kwargs):
        raise AssertionError("tests must not call the real AI")

    monkeypatch.setattr(ai.openai, "OpenAI", no_real_ai)
    with TestClient(app) as c:
        yield c


@pytest.fixture
def signed_in(client):
    r = client.post("/api/login", json={"username": USERNAME, "password": PASSWORD})
    assert r.status_code == 200
    return client


@pytest.fixture
def other_user_card(client):
    """A second user with their own board. Returns one of their card ids."""
    conn = db.connect()
    with conn:
        other_id = auth.ensure_user(conn, "other", "other-password")
        card_id = db.get_board(conn, other_id)["columns"][0]["cards"][0]["id"]
    conn.close()
    return card_id


def card_by_title(board, title):
    for column in board["columns"]:
        for card in column["cards"]:
            if card["title"] == title:
                return column, card
    return None, None
