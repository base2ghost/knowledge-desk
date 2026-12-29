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
    assert response.json() == [
        {
            "id": note_id,
            "title": "First note",
            "content": "Alpha content",
            "tags": [created_tag.json()],
        }
    ]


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
