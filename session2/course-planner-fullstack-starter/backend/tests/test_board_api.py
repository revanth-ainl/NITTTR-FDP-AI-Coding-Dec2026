import pytest

from tests.conftest import card_by_title

UNAUTHENTICATED = [
    ("get", "/api/board", None),
    ("patch", "/api/board", {"title": "x"}),
    ("patch", "/api/columns/1", {"name": "x"}),
    ("post", "/api/cards", {"column_id": 1, "title": "x", "type": "Lab"}),
    ("patch", "/api/cards/1", {"title": "x"}),
    ("post", "/api/cards/1/move", {"column_id": 2}),
    ("delete", "/api/cards/1", None),
    ("post", "/api/chat", {"message": "hi"}),
]


@pytest.mark.parametrize("method,url,body", UNAUTHENTICATED)
def test_requires_session(client, method, url, body):
    kwargs = {"json": body} if body is not None else {}
    assert client.request(method.upper(), url, **kwargs).status_code == 401


def test_new_user_gets_sample_board(signed_in):
    board = signed_in.get("/api/board").json()
    assert board["title"] == "Web Technologies (CS-301)"
    assert [c["name"] for c in board["columns"]] == ["Planned", "Preparing", "Ready", "Delivered", "Reviewed"]
    assert sum(len(c["cards"]) for c in board["columns"]) == 9


def test_set_title(signed_in):
    assert signed_in.patch("/api/board", json={"title": "  DBMS  "}).json()["title"] == "DBMS"
    assert signed_in.patch("/api/board", json={"title": ""}).status_code == 422


def test_rename_column(signed_in):
    column_id = signed_in.get("/api/board").json()["columns"][0]["id"]
    board = signed_in.patch(f"/api/columns/{column_id}", json={"name": "Ideas"}).json()
    assert board["columns"][0]["name"] == "Ideas"
    assert signed_in.patch("/api/columns/9999", json={"name": "x"}).status_code == 404


def test_create_card(signed_in):
    column_id = signed_in.get("/api/board").json()["columns"][1]["id"]
    r = signed_in.post("/api/cards", json={"column_id": column_id, "title": "Lab 5", "type": "Lab", "notes": "APIs"})
    assert r.status_code == 201
    column, card = card_by_title(r.json(), "Lab 5")
    assert column["id"] == column_id and column["cards"][-1] == card and card["notes"] == "APIs"


def test_create_card_rejects_bad_input(signed_in):
    column_id = signed_in.get("/api/board").json()["columns"][0]["id"]
    bad = [
        {"column_id": column_id, "title": "x", "type": "Seminar"},
        {"column_id": column_id, "title": "", "type": "Lab"},
        {"column_id": column_id, "title": "x" * 81, "type": "Lab"},
        {"column_id": column_id, "title": "x", "type": "Lab", "notes": "n" * 201},
    ]
    for body in bad:
        assert signed_in.post("/api/cards", json=body).status_code == 422


def test_update_card(signed_in):
    _, card = card_by_title(signed_in.get("/api/board").json(), "Mini project brief")
    board = signed_in.patch(f"/api/cards/{card['id']}", json={"title": "Mini project", "type": "Lab"}).json()
    _, updated = card_by_title(board, "Mini project")
    assert updated["type"] == "Lab" and updated["notes"] == card["notes"]


def test_move_card_between_and_within_columns(signed_in):
    board = signed_in.get("/api/board").json()
    _, card = card_by_title(board, "Introduction to React")
    ready = board["columns"][2]
    board = signed_in.post(f"/api/cards/{card['id']}/move", json={"column_id": ready["id"], "position": 1}).json()
    assert [c["title"] for c in board["columns"][2]["cards"]] == [
        "Quiz 2: CSS layout", "Introduction to React", "Lab 3: Responsive layouts"]
    assert [c["title"] for c in board["columns"][0]["cards"]] == ["Mini project brief"]
    board = signed_in.post(f"/api/cards/{card['id']}/move", json={"column_id": ready["id"], "position": 0}).json()
    assert board["columns"][2]["cards"][0]["title"] == "Introduction to React"


def test_delete_card(signed_in):
    _, card = card_by_title(signed_in.get("/api/board").json(), "Quiz 1: HTML basics")
    board = signed_in.delete(f"/api/cards/{card['id']}").json()
    assert card_by_title(board, "Quiz 1: HTML basics") == (None, None)
    assert signed_in.delete(f"/api/cards/{card['id']}").status_code == 404


def test_cannot_touch_another_users_card(signed_in, other_user_card):
    own_column = signed_in.get("/api/board").json()["columns"][0]["id"]
    assert signed_in.patch(f"/api/cards/{other_user_card}", json={"title": "x"}).status_code == 404
    assert signed_in.delete(f"/api/cards/{other_user_card}").status_code == 404
    r = signed_in.post(f"/api/cards/{other_user_card}/move", json={"column_id": own_column})
    assert r.status_code == 404
    titles = [c["id"] for col in signed_in.get("/api/board").json()["columns"] for c in col["cards"]]
    assert other_user_card not in titles


def test_board_survives_restart(signed_in):
    from fastapi.testclient import TestClient
    from app.main import app
    signed_in.patch("/api/board", json={"title": "Persisted"})
    with TestClient(app) as fresh:  # runs startup again on the same database file
        fresh.post("/api/login", json={"username": "faculty", "password": "correct-horse-battery"})
        assert fresh.get("/api/board").json()["title"] == "Persisted"
