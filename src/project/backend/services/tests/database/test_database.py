from project.backend.database import (
    add_tag_to_note,
    create_tag,
    get_connection,
    get_note_tags,
    get_tags,
    initialize_database,
    remove_tag_from_note,
)


class TestDatabase:

    def test_create_table(self, monkeypatch, tmp_path):

        database_path = tmp_path / "test.db"

        monkeypatch.setattr(
            "project.backend.database.database.DATABASE_PATH",
            database_path,
        )

        initialize_database()

        assert database_path.exists()

        with get_connection() as connection:

            result = connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                AND name = 'notes'
                """
            ).fetchone()

        assert result is not None

    def test_insert_and_retrieve_note(self, monkeypatch, tmp_path):

        database_path = tmp_path / "test.db"

        monkeypatch.setattr(
            "project.backend.database.database.DATABASE_PATH",
            database_path,
        )

        initialize_database()

        with get_connection() as connection:

            connection.execute(
                """
                INSERT INTO notes (title, content)
                VALUES (?, ?)
                """,
                ("Test note", "Test content"),
            )

            note = connection.execute(
                "SELECT * FROM notes WHERE id = 1"
            ).fetchone()

        assert dict(note) == {
            "id": 1,
            "title": "Test note",
            "content": "Test content",
            "created_at": note["created_at"],
            "updated_at": note["updated_at"],
        }

    def test_initialize_database_multiple_times(
        self,
        monkeypatch,
        tmp_path,
    ):

        database_path = tmp_path / "test.db"

        monkeypatch.setattr(
            "project.backend.database.database.DATABASE_PATH",
            database_path,
        )

        initialize_database()
        initialize_database()

        with get_connection() as connection:

            tables = connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                """
            ).fetchall()

        table_names = {table["name"] for table in tables}

        assert {"notes", "tags", "note_tags"}.issubset(table_names)
        assert len(table_names) == len(tables)

    def test_failed_transaction_rolls_back(
        self,
        monkeypatch,
        tmp_path,
    ):

        database_path = tmp_path / "test.db"

        monkeypatch.setattr(
            "project.backend.database.database.DATABASE_PATH",
            database_path,
        )

        initialize_database()

        try:
            with get_connection() as connection:

                connection.execute(
                    """
                    INSERT INTO notes (title, content)
                    VALUES (?, ?)
                    """,
                    ("Temporary note", "Should be rolled back"),
                )

                raise RuntimeError("Simulated failure")

        except RuntimeError:
            pass

        with get_connection() as connection:

            notes = connection.execute(
                "SELECT * FROM notes"
            ).fetchall()

        assert notes == []

    def test_create_tag_and_reuse_existing_tag(self, monkeypatch, tmp_path):

        database_path = tmp_path / "test.db"

        monkeypatch.setattr(
            "project.backend.database.database.DATABASE_PATH",
            database_path,
        )

        initialize_database()

        first_tag = create_tag("Python")
        second_tag = create_tag("Python")

        assert first_tag == second_tag
        assert get_tags() == [first_tag]


    def test_assign_and_remove_tag_from_note(self, monkeypatch, tmp_path):

        database_path = tmp_path / "test.db"

        monkeypatch.setattr(
            "project.backend.database.database.DATABASE_PATH",
            database_path,
        )

        initialize_database()

        with get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO notes (title, content)
                VALUES (?, ?)
                """,
                ("Python", "Learning Python"),
            )
            note_id = cursor.lastrowid

        tag = create_tag("Backend")

        add_tag_to_note(note_id, tag["id"])

        assert get_note_tags(note_id) == [tag]

        remove_tag_from_note(note_id, tag["id"])

        assert get_note_tags(note_id) == []


    def test_duplicate_tag_assignment_is_ignored(
        self,
        monkeypatch,
        tmp_path,
    ):

        database_path = tmp_path / "test.db"

        monkeypatch.setattr(
            "project.backend.database.database.DATABASE_PATH",
            database_path,
        )

        initialize_database()

        with get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO notes (title, content)
                VALUES (?, ?)
                """,
                ("Python", "Learning Python"),
            )
            note_id = cursor.lastrowid

        tag = create_tag("Backend")

        add_tag_to_note(note_id, tag["id"])
        add_tag_to_note(note_id, tag["id"])

        assert get_note_tags(note_id) == [tag]


    def test_note_deletion_cascades_tag_relationship(
        self,
        monkeypatch,
        tmp_path,
    ):

        database_path = tmp_path / "test.db"

        monkeypatch.setattr(
            "project.backend.database.database.DATABASE_PATH",
            database_path,
        )

        initialize_database()

        with get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO notes (title, content)
                VALUES (?, ?)
                """,
                ("Python", "Learning Python"),
            )
            note_id = cursor.lastrowid

        tag = create_tag("Backend")
        add_tag_to_note(note_id, tag["id"])

        with get_connection() as connection:
            connection.execute(
                "DELETE FROM notes WHERE id = ?",
                (note_id,),
            )

            relationships = connection.execute(
                "SELECT * FROM note_tags"
            ).fetchall()

        assert relationships == []
        assert get_tags() == [tag]


    def test_missing_note_raises_lookup_error(
        self,
        monkeypatch,
        tmp_path,
    ):

        database_path = tmp_path / "test.db"

        monkeypatch.setattr(
            "project.backend.database.database.DATABASE_PATH",
            database_path,
        )

        initialize_database()

        try:
            get_note_tags(999)
        except LookupError as error:
            assert str(error) == "Note not found"
        else:
            raise AssertionError("Expected LookupError")
