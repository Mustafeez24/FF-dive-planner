from fastapi import APIRouter

from api.schemas.common import Health

router = APIRouter(tags=["health"])


@router.get("/health", response_model=Health)
def health() -> Health:
    return Health(status="ok", service="flyingfish-dive-planner")
