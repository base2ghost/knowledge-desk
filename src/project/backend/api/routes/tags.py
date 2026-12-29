"""Tag endpoints."""

from fastapi import APIRouter, HTTPException, status, Response
from pydantic import BaseModel, Field

from project.backend.database import (
    assign_tag_to_note,
    delete_tag,
    get_note_tags,
    get_tags,
    remove_tag_from_note,
)


router = APIRouter(
    tags=["Tags"]
)


class TagInput(BaseModel):
    name: str = Field(min_length=1, max_length=50)


@router.get("/tags")
async def read_tags() -> list[dict]:
    return get_tags()


@router.get("/notes/{note_id}/tags")
async def read_note_tags(note_id: int) -> list[dict]:

    try:
        return get_note_tags(note_id)

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )


@router.post("/notes/{note_id}/tags")
async def assign_tag(
    note_id: int,
    tag: TagInput,
) -> dict:

    name = tag.name.strip()

    if not name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Tag name cannot be empty",
        )

    try:
        return assign_tag_to_note(note_id, name)

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )


@router.delete(
    "/notes/{note_id}/tags/{tag_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def unassign_tag(note_id: int, tag_id: int) -> Response:

    # tag = None
    try:
        # tag = get_note_tags(note_id)
        # print(tag)
        remove_tag_from_note(note_id, tag_id)

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )
    

    return Response(status_code=status.HTTP_204_NO_CONTENT)
    # return {
        # 'message': 'Tag has been deleted successfully',
        # 'deleted_tag': tag
    # }


@router.delete(
    "/tags/{tag_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
async def remove_tag(tag_id: int) -> Response:
    
    if not delete_tag(tag_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Tag not found',
        )
    
    return Response(status_code=status.HTTP_204_NO_CONTENT)
    # return {
        # 'message': 'Tag has been deleted successfully',
        # 'deleted_tag': tag
    # }
