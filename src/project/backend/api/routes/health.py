"""API health check endpoints."""

from fastapi import APIRouter, status
from project import name as project_name


router = APIRouter(
    tags=['Health']
)


@router.get('/health')
async def health_check() -> dict:
    return {
        'status': status.HTTP_200_OK,
        'application': project_name,
    }