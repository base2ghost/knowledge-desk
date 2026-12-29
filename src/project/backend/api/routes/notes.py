'API notes endpoint.'

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from project.backend.database import get_connection


router = APIRouter(
    tags=['Notes']
)


class NoteInput(BaseModel):
    title: str
    content: str


@router.get('/notes/{note_id}')
async def get_note(note_id: int) -> dict:

    with get_connection() as connection:

        cursor = connection.execute(
            'SELECT * FROM notes WHERE id = ?',
            (note_id,),
        )

        note = cursor.fetchone()

    if note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Note not found',
        )

    return dict(note)

@router.get('/notes')
async def get_notes(include_tags: bool = False) -> list[dict]:

    with get_connection() as connection:

        if not include_tags:
            cursor = connection.execute(
                'SELECT * FROM notes'
            )

            return [
                dict(note)
                for note in cursor.fetchall()
            ]

        cursor = connection.execute(
            '''
            SELECT
                notes.id,
                notes.title,
                notes.content,
                tags.id AS tag_id,
                tags.name AS tag_name
            FROM notes
            LEFT JOIN note_tags
                ON note_tags.note_id = notes.id
            LEFT JOIN tags
                ON tags.id = note_tags.tag_id
            ORDER BY
                notes.id,
                tags.name COLLATE NOCASE
            '''
        )

        notes_by_id: dict[int, dict] = {}

        for row in cursor.fetchall():
            note = notes_by_id.setdefault(
                row['id'],
                {
                    'id': row['id'],
                    'title': row['title'],
                    'content': row['content'],
                    'tags': [],
                },
            )

            if row['tag_id'] is not None:
                note['tags'].append({
                    'id': row['tag_id'],
                    'name': row['tag_name'],
                })

        return list(notes_by_id.values())

@router.post(
    '/notes',
    status_code=status.HTTP_201_CREATED
)
async def create_note(note: NoteInput) -> dict:

    with get_connection() as connection:

        cursor = connection.execute(
            '''
            INSERT INTO notes (title, content)
            VALUES (?, ?)
            ''',
            (note.title, note.content),
        )

        note_id = cursor.lastrowid

        return {
            'id': note_id,
            'title': note.title,
            'content': note.content,
        }

@router.put('/notes/{note_id}')
async def update_note(
    note_id: int,
    note: NoteInput
) -> dict:

    with get_connection() as connection:

        cursor = connection.execute(
            '''
            UPDATE notes
            SET title = ?, content = ?
            WHERE id = ?
            ''',
            (note.title, note.content, note_id),
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='Note not found',
            )

        return {
            'id': note_id,
            'title': note.title,
            'content': note.content,
        }

@router.delete('/notes/{note_id}')
async def delete_note(note_id: int) -> dict:

    note = await get_note(note_id)

    with get_connection() as connection:

        connection.execute(
            'DELETE FROM notes WHERE id = ?',
            (note_id,),
        )

    return {
        'message': 'Note deleted successfully',
        'deleted_note': note
    }