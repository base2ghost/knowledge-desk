from sqlite3 import Row, connect
from contextlib import contextmanager

from project.backend.config.settings import DATABASE_PATH


def initialize_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
                updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
            )
        """)

        # M8.4 migration for databases created before timestamp support.
        note_columns = {
            column["name"]
            for column in connection.execute("PRAGMA table_info(notes)").fetchall()
        }
        if "created_at" not in note_columns:
            connection.execute("ALTER TABLE notes ADD COLUMN created_at TEXT NOT NULL DEFAULT ''")
        if "updated_at" not in note_columns:
            connection.execute("ALTER TABLE notes ADD COLUMN updated_at TEXT NOT NULL DEFAULT ''")

        connection.execute("""
            UPDATE notes
            SET created_at = CASE WHEN created_at = '' THEN strftime('%Y-%m-%dT%H:%M:%fZ', 'now') ELSE strftime('%Y-%m-%dT%H:%M:%fZ', created_at) END,
                updated_at = CASE WHEN updated_at = '' THEN strftime('%Y-%m-%dT%H:%M:%fZ', 'now') ELSE strftime('%Y-%m-%dT%H:%M:%fZ', updated_at) END
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS tags (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL UNIQUE
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS note_tags (
                note_id INTEGER NOT NULL,
                tag_id INTEGER NOT NULL,

                PRIMARY KEY (note_id, tag_id),

                FOREIGN KEY (note_id)
                    REFERENCES notes(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (tag_id)
                    REFERENCES tags(id)
                    ON DELETE CASCADE
            )
        """)


@contextmanager
def get_connection():

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = connect(DATABASE_PATH)
    connection.row_factory = Row

    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# --------------------------------------------------
# TAGS
# --------------------------------------------------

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
            "SELECT * FROM tags WHERE name = ?",
            (name,),
        ).fetchone()

    return dict(tag)


def get_tags() -> list[dict]:

    with get_connection() as connection:

        tags = connection.execute(
            "SELECT * FROM tags ORDER BY name COLLATE NOCASE"
        ).fetchall()

    return [dict(tag) for tag in tags]


def get_note_tags(note_id: int) -> list[dict]:

    with get_connection() as connection:

        note = connection.execute(
            "SELECT id FROM notes WHERE id = ?",
            (note_id,),
        ).fetchone()

        if note is None:
            raise LookupError("Note not found")

        tags = connection.execute(
            """
            SELECT tags.*
            FROM tags
            INNER JOIN note_tags
                ON tags.id = note_tags.tag_id
            WHERE note_tags.note_id = ?
            ORDER BY tags.name COLLATE NOCASE
            """,
            (note_id,),
        ).fetchall()

    return [dict(tag) for tag in tags]


def add_tag_to_note(note_id: int, tag_id: int) -> dict:

    with get_connection() as connection:

        note = connection.execute(
            "SELECT id FROM notes WHERE id = ?",
            (note_id,),
        ).fetchone()

        if note is None:
            raise LookupError("Note not found")

        tag = connection.execute(
            "SELECT * FROM tags WHERE id = ?",
            (tag_id,),
        ).fetchone()

        if tag is None:
            raise LookupError("Tag not found")

        connection.execute(
            """
            INSERT OR IGNORE INTO note_tags (note_id, tag_id)
            VALUES (?, ?)
            """,
            (note_id, tag_id),
        )

    # Return the tag whether it was newly assigned or already assigned.
    # This keeps the function's result useful to API callers and makes the
    # operation safely repeatable.
    return dict(tag)



def assign_tag_to_note(note_id: int, name: str) -> dict:

    name = name.strip()

    if not name:
        raise ValueError("Tag name cannot be empty.")

    with get_connection() as connection:

        note = connection.execute(
            "SELECT id FROM notes WHERE id = ?",
            (note_id,),
        ).fetchone()

        if note is None:
            raise LookupError("Note not found")

        connection.execute(
            "INSERT OR IGNORE INTO tags (name) VALUES (?)",
            (name,),
        )

        tag = connection.execute(
            "SELECT * FROM tags WHERE name = ?",
            (name,),
        ).fetchone()

        connection.execute(
            """
            INSERT OR IGNORE INTO note_tags (note_id, tag_id)
            VALUES (?, ?)
            """,
            (note_id, tag["id"]),
        )

    return dict(tag)

def remove_tag_from_note(note_id: int, tag_id: int) -> bool:

    with get_connection() as connection:

        note = connection.execute(
            "SELECT id FROM notes WHERE id = ?",
            (note_id,),
        ).fetchone()

        if note is None:
            raise LookupError("Note not found")

        tag_exists = connection.execute(
            "SELECT * FROM tags WHERE id = ?",
            (tag_id,)
        ).fetchone()

        if tag_exists is None:
            raise LookupError("Tag not found")

        cursor = connection.execute(
            """
            DELETE FROM note_tags
            WHERE note_id = ? AND tag_id = ?
            """,
            (note_id, tag_id),
        )

        return cursor.rowcount > 0


def delete_tag(tag_id: int) -> bool:
    """Delete a tag globally; SQLite cascades its note assignments."""
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM tags WHERE id = ?",
            (tag_id,),
        )
        return cursor.rowcount > 0
