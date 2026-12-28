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
async def get_notes() -> list[dict]:

    with get_connection() as connection:

        cursor = connection.execute(
            'SELECT * FROM notes'
        )

        return [
            dict(note)
            for note in cursor.fetchall()
        ]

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