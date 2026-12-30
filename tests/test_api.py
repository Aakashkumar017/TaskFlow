import json
import os

# Tests wipe this database, so never point TEST_DATABASE_URL at real data.
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", "sqlite:///./test_taskflow.db")
os.environ["GROQ_API_KEY"] = ""

import pytest
from fastapi.testclient import TestClient

from backend import ai_summary, schemas
from backend.database import Base, engine
from backend.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def empty_database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def make_board():
    return client.post("/api/boards", json={"name": "Launch"}).json()


def add_card(list_id, title, description=""):
    body = {"title": title, "description": description}
    return client.post(f"/api/lists/{list_id}/cards", json=body).json()


def titles_by_list(board_id):
    board = client.get(f"/api/boards/{board_id}").json()
    return [[card["title"] for card in task_list["cards"]] for task_list in board["lists"]]


def test_new_board_has_default_lists():
    board = make_board()
    assert [item["name"] for item in board["lists"]] == ["To Do", "In Progress", "Done"]


def test_blank_names_are_rejected():
    assert client.post("/api/boards", json={"name": "   "}).status_code == 422


def test_missing_board_returns_404():
    assert client.get("/api/boards/999").status_code == 404


def test_rename_and_delete_list():
    board = make_board()
    list_id = board["lists"][0]["id"]
    renamed = client.put(f"/api/lists/{list_id}", json={"name": "Backlog"})
    assert renamed.json()["name"] == "Backlog"

    assert client.delete(f"/api/lists/{list_id}").status_code == 204
    remaining = client.get(f"/api/boards/{board['id']}").json()["lists"]
    assert [item["position"] for item in remaining] == [0, 1]


def test_move_card_between_lists_keeps_order():
    board = make_board()
    todo, doing = board["lists"][0]["id"], board["lists"][1]["id"]
    first = add_card(todo, "A")
    add_card(todo, "B")
    add_card(doing, "C")

    client.put(f"/api/cards/{first['id']}/move", json={"list_id": doing, "position": 1})

    assert titles_by_list(board["id"]) == [["B"], ["C", "A"], []]


def test_reorder_within_a_list():
    board = make_board()
    todo = board["lists"][0]["id"]
    add_card(todo, "A")
    add_card(todo, "B")
    last = add_card(todo, "C")

    client.put(f"/api/cards/{last['id']}/move", json={"list_id": todo, "position": 0})

    assert titles_by_list(board["id"])[0] == ["C", "A", "B"]


def test_card_cannot_move_to_another_board():
    first, second = make_board(), make_board()
    card = add_card(first["lists"][0]["id"], "A")
    body = {"list_id": second["lists"][0]["id"], "position": 0}
    assert client.put(f"/api/cards/{card['id']}/move", json=body).status_code == 400


def test_deleting_a_board_deletes_its_cards():
    board = make_board()
    card = add_card(board["lists"][0]["id"], "A")
    assert client.delete(f"/api/boards/{board['id']}").status_code == 204
    body = {"title": "gone"}
    assert client.put(f"/api/cards/{card['id']}", json=body).status_code == 404


def test_summary_uses_fallback_without_api_key():
    board = make_board()
    add_card(board["lists"][0]["id"], "Blocked: waiting for API key")
    add_card(board["lists"][2]["id"], "Design")

    summary = client.post(f"/api/boards/{board['id']}/summary").json()

    assert summary["source"] == "fallback"
    assert summary["counts"] == {"total": 2, "completed": 1, "pending": 1, "in_progress": 0}
    assert summary["blockers"] == ["Blocked: waiting for API key"]
    assert len(summary["recommendations"]) == 3
    assert all(
        any(title in item for title in ("Blocked: waiting for API key", "Design"))
        for item in summary["recommendations"]
    )


def test_summary_uses_model_reply(monkeypatch):
    reply = schemas.SummaryText(
        progress_summary="Good",
        current_status="Fine",
        blockers=["Invented blocker"],
        recommendations=[
            "Release API: complete the documented setup.",
            "Release API: verify the API key instructions.",
            "Release API: update status after the description is done.",
        ],
    )
    captured = {}

    def reply_with_board_data(data):
        captured["tasks"] = json.loads(data)["tasks"]
        return reply

    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(ai_summary, "ask_model", reply_with_board_data)
    board = make_board()
    add_card(board["lists"][0]["id"], "Release API", "Document API key setup")

    summary = client.post(f"/api/boards/{board['id']}/summary").json()

    assert summary["source"] == "ai"
    assert len(summary["recommendations"]) == 3
    assert summary["blockers"] == []
    assert captured["tasks"][0]["title"] == "Release API"
    assert captured["tasks"][0]["description"] == "Document API key setup"


def test_summary_survives_model_error(monkeypatch, caplog):
    def fail(data):
        raise RuntimeError("service down")

    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(ai_summary, "ask_model", fail)
    board = make_board()
    add_card(board["lists"][0]["id"], "A")

    response = client.post(f"/api/boards/{board['id']}/summary")

    assert response.status_code == 200
    assert response.json()["source"] == "fallback"
    assert "service down" in caplog.text
