"""API index endpoint."""

from fastapi import APIRouter, status
from project import name as project_name


router = APIRouter(
    tags=['General']
)


@router.get('/')
async def index() -> dict:
    return {
        'status': status.HTTP_200_OK,
        'application': project_name,
    }