from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import project.backend.database.database as database_module
from project.backend.api.app import api
from project.backend.database import initialize_database


@pytest.fixture
def api_client(monkeypatch, tmp_path):
    database_path = Path(tmp_path) / "notes-api.db"
    monkeypatch.setattr(database_module, "DATABASE_PATH", database_path)
    initialize_database()

    with TestClient(api) as client:
        yield client


def test_notes_include_tags_returns_joined_tag_data(api_client):
    created_note = api_client.post(
        "/api/v1/notes",
        json={"title": "First note", "content": "Alpha content"},
    )
    assert created_note.status_code == 201
    note_id = created_note.json()["id"]

    created_tag = api_client.post(
        f"/api/v1/notes/{note_id}/tags",
        json={"name": "personal"},
    )
    assert created_tag.status_code == 200

    response = api_client.get("/api/v1/notes?include_tags=true")

    assert response.status_code == 200
    result = response.json()
    assert len(result) == 1
    assert result[0]["id"] == note_id
    assert result[0]["title"] == "First note"
    assert result[0]["content"] == "Alpha content"
    assert result[0]["created_at"]
    assert result[0]["updated_at"]
    assert result[0]["tags"] == [created_tag.json()]


def test_notes_without_include_tags_keeps_legacy_response(api_client):
    created_note = api_client.post(
        "/api/v1/notes",
        json={"title": "First note", "content": "Alpha content"},
    )
    assert created_note.status_code == 201
    note_id = created_note.json()["id"]

    response = api_client.get("/api/v1/notes")

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": note_id,
            "title": "First note",
            "content": "Alpha content",
        }
    ]


def test_delete_tag_removes_tag_from_every_note(api_client):
    note_ids = []
    tag_ids = []
    for title in ("First", "Second"):
        note = api_client.post("/api/v1/notes", json={"title": title, "content": ""}).json()
        note_ids.append(note["id"])
        tag = api_client.post(f"/api/v1/notes/{note['id']}/tags", json={"name": "shared"}).json()
        tag_ids.append(tag["id"])

    assert tag_ids[0] == tag_ids[1]
    response = api_client.delete(f"/api/v1/tags/{tag_ids[0]}")
    assert response.status_code == 204
    assert api_client.get("/api/v1/tags").json() == []
    assert all(not api_client.get(f"/api/v1/notes/{note_id}/tags").json() for note_id in note_ids)

def test_delete_missing_tag_returns_404(api_client):
    response = api_client.delete("/api/v1/tags/9999")
    assert response.status_code == 404
