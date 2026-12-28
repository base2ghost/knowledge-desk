
from project.backend.database.database import get_connection


def create_tag(name: str) -> dict:
    name = name.strip()

    if not name:
        raise ValueError("Tag name cannot be empty.")

    with get_connection() as connection:
        connection.execute(
            "INSERT OR IGNORE INTO tags (name) VALUES (?)",
            (name,),
        )

        tag = connection.execute(
            "SELECT id, name FROM tags WHERE name = ?",
            (name,),
        ).fetchone()

    return dict(tag)


def get_tags() -> list[dict]:
    with get_connection() as connection:
        tags = connection.execute(
            """
            SELECT id, name
            FROM tags
            ORDER BY name COLLATE NOCASE
            """
        ).fetchall()

    return [dict(tag) for tag in tags]


def add_tag_to_note(note_id: int | None, tag_id: int) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT OR IGNORE INTO note_tags (note_id, tag_id)
            VALUES (?, ?)
            """,
            (note_id, tag_id),
        )

    return cursor.rowcount == 1


def remove_tag_from_note(note_id: int | None, tag_id: int) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM note_tags
            WHERE note_id = ? AND tag_id = ?
            """,
            (note_id, tag_id),
        )

    return cursor.rowcount == 1


def get_note_tags(note_id: int | None) -> list[dict]:
    with get_connection() as connection:
        tags = connection.execute(
            """
            SELECT tags.id, tags.name
            FROM tags
            JOIN note_tags ON note_tags.tag_id = tags.id
            WHERE note_tags.note_id = ?
            ORDER BY tags.name COLLATE NOCASE
            """,
            (note_id,),
        ).fetchall()

    return [dict(tag) for tag in tags]
