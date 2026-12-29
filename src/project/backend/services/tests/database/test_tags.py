
import pytest
from sqlite3 import IntegrityError

from project.backend.database import (
    add_tag_to_note,
    create_tag,
    delete_tag,
    get_connection,
    get_note_tags,
    get_tags,
    initialize_database,
    remove_tag_from_note,
)


@pytest.fixture
def database(monkeypatch, tmp_path):
    database_path = tmp_path / "test.db"

    monkeypatch.setattr(
        "project.backend.database.database.DATABASE_PATH",
        database_path,
    )

    initialize_database()

    return database_path


def create_test_note():
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO notes (title, content)
            VALUES (?, ?)
            """,
            ("Test note", "Test content"),
        )

    return cursor.lastrowid


def test_create_tag(database):
    tag = create_tag("Python")

    assert tag["name"] == "Python"
    assert tag["id"] is not None


def test_create_tag_strips_whitespace(database):
    tag = create_tag("  Python  ")

    assert tag["name"] == "Python"


def test_create_tag_reuses_existing_tag(database):
    first_tag = create_tag("Python")
    second_tag = create_tag("Python")

    assert first_tag == second_tag
    assert len(get_tags()) == 1


def test_create_tag_rejects_empty_name(database):
    with pytest.raises(ValueError, match="cannot be empty"):
        create_tag("   ")


def test_get_tags(database):
    create_tag("Python")
    create_tag("Backend")

    assert [tag["name"] for tag in get_tags()] == [
        "Backend",
        "Python",
    ]


def test_add_tag_to_note(database):
    note_id = create_test_note()
    tag = create_tag("Python")

    added = add_tag_to_note(note_id, tag["id"])

    assert added == tag
    assert get_note_tags(note_id) == [tag]


def test_add_duplicate_tag_to_note(database):
    note_id = create_test_note()
    tag = create_tag("Python")

    first_result = add_tag_to_note(note_id, tag["id"])
    duplicate_result = add_tag_to_note(note_id, tag["id"])

    # Assignment is idempotent: repeating it returns the same tag and does
    # not create a duplicate relationship.
    assert first_result == tag
    assert duplicate_result == tag
    assert get_note_tags(note_id) == [tag]


def test_note_can_have_multiple_tags(database):
    note_id = create_test_note()
    python = create_tag("Python")
    backend = create_tag("Backend")

    add_tag_to_note(note_id, python["id"])
    add_tag_to_note(note_id, backend["id"])

    assert get_note_tags(note_id) == [backend, python]


def test_tag_can_belong_to_multiple_notes(database):
    first_note_id = create_test_note()
    second_note_id = create_test_note()
    tag = create_tag("Python")

    add_tag_to_note(first_note_id, tag["id"])
    add_tag_to_note(second_note_id, tag["id"])

    assert get_note_tags(first_note_id) == [tag]
    assert get_note_tags(second_note_id) == [tag]


def test_remove_tag_from_note(database):
    note_id = create_test_note()
    tag = create_tag("Python")

    add_tag_to_note(note_id, tag["id"])

    assert remove_tag_from_note(note_id, tag["id"]) is True
    assert get_note_tags(note_id) == []
    assert remove_tag_from_note(note_id, tag["id"]) is False


def test_deleting_note_cascades_relationship(database):
    note_id = create_test_note()
    tag = create_tag("Python")

    add_tag_to_note(note_id, tag["id"])

    with get_connection() as connection:
        connection.execute(
            "DELETE FROM notes WHERE id = ?",
            (note_id,),
        )

        remaining = connection.execute(
            "SELECT * FROM note_tags"
        ).fetchall()

    assert remaining == []
    assert get_tags() == [tag]


def test_add_tag_rejects_missing_note(database):
    tag = create_tag("Python")

    with pytest.raises(LookupError, match="Note not found"):
        add_tag_to_note(9999, tag["id"])


def test_add_tag_rejects_missing_tag(database):
    note_id = create_test_note()

    with pytest.raises(LookupError, match="Tag not found"):
        add_tag_to_note(note_id, 9999)


def test_remove_tag_from_missing_note_raises_lookup_error(database):
    with pytest.raises(LookupError, match="Note not found"):
        remove_tag_from_note(9999, 9999)


def test_foreign_keys_are_enforced(database):
    # Use a valid note and an invalid tag ID so SQLite evaluates the tag_id
    # foreign-key constraint rather than application-level note validation.
    note_id = create_test_note()

    with pytest.raises(IntegrityError):
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO note_tags (note_id, tag_id)
                VALUES (?, ?)
                """,
                (note_id, 9999),
            )


def test_delete_tag_removes_it_globally_from_all_notes(database):
    first_note_id = create_test_note()
    second_note_id = create_test_note()
    tag = create_tag("Shared")
    add_tag_to_note(first_note_id, tag["id"])
    add_tag_to_note(second_note_id, tag["id"])

    assert delete_tag(tag["id"]) is True
    assert delete_tag(tag["id"]) is False
    assert get_tags() == []
    assert get_note_tags(first_note_id) == []
    assert get_note_tags(second_note_id) == []
