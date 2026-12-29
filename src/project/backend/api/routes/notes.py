'API notes endpoint.'

from datetime import datetime, timezone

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
async def get_notes(
    include_tags: bool = False,
    sort_by: str = 'updated_at',
    order: str = 'desc',
) -> list[dict]:
    """Return notes sorted by creation or last-update timestamp."""

    allowed_sort_columns = {'created_at', 'updated_at'}
    normalized_order = order.lower()
    if sort_by not in allowed_sort_columns:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail='sort_by must be created_at or updated_at',
        )
    if normalized_order not in {'asc', 'desc'}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail='order must be asc or desc',
        )

    with get_connection() as connection:
        if not include_tags:
            cursor = connection.execute(
                f'SELECT id, title, content FROM notes ORDER BY {sort_by} {normalized_order.upper()}, id ASC'
            )
            return [dict(note) for note in cursor.fetchall()]

        query = f"""
            SELECT notes.id, notes.title, notes.content,
                   notes.created_at, notes.updated_at,
                   tags.id AS tag_id, tags.name AS tag_name
            FROM notes
            LEFT JOIN note_tags ON note_tags.note_id = notes.id
            LEFT JOIN tags ON tags.id = note_tags.tag_id
            ORDER BY notes.{sort_by} {normalized_order.upper()},
                     notes.id ASC, tags.name COLLATE NOCASE
        """
        cursor = connection.execute(query)
        notes_by_id: dict[int, dict] = {}
        for row in cursor.fetchall():
            note = notes_by_id.setdefault(row['id'], {
                'id': row['id'],
                'title': row['title'],
                'content': row['content'],
                'created_at': row['created_at'],
                'updated_at': row['updated_at'],
                'tags': [],
            })
            if row['tag_id'] is not None:
                note['tags'].append({'id': row['tag_id'], 'name': row['tag_name']})
        return list(notes_by_id.values())

@router.post(
    '/notes',
    status_code=status.HTTP_201_CREATED
)
async def create_note(note: NoteInput) -> dict:

    timestamp = datetime.now(timezone.utc).isoformat(timespec='microseconds').replace('+00:00', 'Z')

    with get_connection() as connection:

        cursor = connection.execute(
            '''
            INSERT INTO notes (title, content, created_at, updated_at)
            VALUES (?, ?, ?, ?)
            ''',
            (note.title, note.content, timestamp, timestamp),
        )

        note_id = cursor.lastrowid

        return {
            'id': note_id,
            'title': note.title,
            'content': note.content,
            'created_at': timestamp,
            'updated_at': timestamp,
        }

@router.put('/notes/{note_id}')
async def update_note(
    note_id: int,
    note: NoteInput
) -> dict:

    timestamp = datetime.now(timezone.utc).isoformat(timespec='microseconds').replace('+00:00', 'Z')

    with get_connection() as connection:

        cursor = connection.execute(
            '''
            UPDATE notes
            SET title = ?, content = ?, updated_at = ?
            WHERE id = ?
            ''',
            (note.title, note.content, timestamp, note_id),
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='Note not found',
            )

        timestamps = connection.execute(
            'SELECT created_at, updated_at FROM notes WHERE id = ?',
            (note_id,),
        ).fetchone()

        return {
            'id': note_id,
            'title': note.title,
            'content': note.content,
            'created_at': timestamps['created_at'],
            'updated_at': timestamps['updated_at'],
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