from fastapi import APIRouter

from api.errors import ApiError
from api.schemas.activities import ActivityCatalogue
from planner.rules import load_activity_catalogue

router = APIRouter(prefix="/activities", tags=["activities"])


@router.get("/catalogue", response_model=ActivityCatalogue)
def get_activity_catalogue():
    """Return the full FlyingFish activity catalogue."""
    try:
        data = load_activity_catalogue()
        return ActivityCatalogue(**data)
    except Exception as e:
        raise ApiError(500, "Failed to load activity catalogue.", [str(e)]) from e