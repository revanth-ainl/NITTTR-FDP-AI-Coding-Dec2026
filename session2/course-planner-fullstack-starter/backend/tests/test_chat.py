import json

import pytest

from app import ai
from tests.conftest import card_by_title


@pytest.fixture
def fake_ai(monkeypatch):
    """Replace the AI with a function returning a fixed answer. Records what it was sent."""
    calls = []

    def install(answer):
        def fake_complete(messages, json_mode=False):
            calls.append(messages)
            return answer if isinstance(answer, str) else json.dumps(answer)
        monkeypatch.setattr(ai, "complete", fake_complete)
        return calls
    return install


def ids(client):
    board = client.get("/api/board").json()
    return board, {c["name"]: c["id"] for c in board["columns"]}


def test_chat_without_key_says_not_configured(signed_in):
    r = signed_in.post("/api/chat", json={"message": "hello"})
    assert r.status_code == 503
    assert r.json()["detail"] == "AI is not configured"


def test_chat_question_sends_board(signed_in, fake_ai):
    calls = fake_ai({"reply": "You have 2 labs.", "actions": []})
    r = signed_in.post("/api/chat", json={"message": "How many labs?", "history": [
        {"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]})
    assert r.status_code == 200
    assert r.json()["reply"] == "You have 2 labs." and r.json()["applied"] == []
    sent = json.dumps(calls[0])
    assert "Lab 4: Form validation" in sent and "How many labs?" in sent


def test_chat_create(signed_in, fake_ai):
    _, cols = ids(signed_in)
    fake_ai({"reply": "Added.", "actions": [
        {"action": "create", "column_id": cols["Planned"], "title": "Lab 6: Fetch API", "type": "Lab", "notes": "JSON"}]})
    body = signed_in.post("/api/chat", json={"message": "add lab 6"}).json()
    column, card = card_by_title(body["board"], "Lab 6: Fetch API")
    assert column["name"] == "Planned" and card["type"] == "Lab" and len(body["applied"]) == 1


def test_chat_edit(signed_in, fake_ai):
    board, _ = ids(signed_in)
    _, card = card_by_title(board, "Quiz 2: CSS layout")
    fake_ai({"reply": "Done.", "actions": [{"action": "edit", "card_id": card["id"], "notes": "25 minutes now."}]})
    body = signed_in.post("/api/chat", json={"message": "make quiz 2 longer"}).json()
    assert card_by_title(body["board"], "Quiz 2: CSS layout")[1]["notes"] == "25 minutes now."


def test_chat_move_all_labs_to_ready(signed_in, fake_ai):
    board, cols = ids(signed_in)
    labs = [c for col in board["columns"] for c in col["cards"] if c["type"] == "Lab"]
    fake_ai({"reply": "Moved.", "actions": [
        {"action": "move", "card_id": c["id"], "column_id": cols["Ready"]} for c in labs]})
    body = signed_in.post("/api/chat", json={"message": "Move all labs to Ready"}).json()
    ready = next(c for c in body["board"]["columns"] if c["name"] == "Ready")
    assert {c["id"] for c in labs} <= {c["id"] for c in ready["cards"]}


def test_chat_delete(signed_in, fake_ai):
    board, _ = ids(signed_in)
    _, card = card_by_title(board, "Quiz 1: HTML basics")
    fake_ai({"reply": "Deleted.", "actions": [{"action": "delete", "card_id": card["id"]}]})
    body = signed_in.post("/api/chat", json={"message": "delete quiz 1"}).json()
    assert card_by_title(body["board"], "Quiz 1: HTML basics") == (None, None)


def test_chat_invalid_actions_rejected_valid_applied(signed_in, fake_ai, other_user_card):
    board, cols = ids(signed_in)
    _, card = card_by_title(board, "Quiz 1: HTML basics")
    fake_ai({"reply": "Trying.", "actions": [
        {"action": "delete", "card_id": 99999},                                     # unknown card
        {"action": "delete", "card_id": other_user_card},                          # someone else's card
        {"action": "create", "column_id": cols["Planned"], "title": "X", "type": "Seminar"},  # bad type
        {"action": "drop_table", "card_id": card["id"]},                           # unknown action
        {"action": "edit", "card_id": card["id"], "owner": "me"},                  # extra field
        {"action": "edit", "card_id": card["id"], "title": "Quiz 1 (marked)"},     # valid
    ]})
    body = signed_in.post("/api/chat", json={"message": "do things"}).json()
    assert len(body["rejected"]) == 5 and len(body["applied"]) == 1
    assert all(r["reason"] for r in body["rejected"])
    assert card_by_title(body["board"], "Quiz 1 (marked)")[1] is not None
    assert sum(len(c["cards"]) for c in body["board"]["columns"]) == 9


def test_chat_unreadable_answer_changes_nothing(signed_in, fake_ai):
    before = signed_in.get("/api/board").json()
    fake_ai("Sure, I moved them!")
    r = signed_in.post("/api/chat", json={"message": "move labs"})
    assert r.status_code == 502
    assert signed_in.get("/api/board").json() == before


def test_chat_answer_wrapped_in_text_is_accepted(signed_in, fake_ai):
    fake_ai('Here you go:\n```json\n{"reply": "Hi", "actions": []}\n```')
    assert signed_in.post("/api/chat", json={"message": "hi"}).json()["reply"] == "Hi"
