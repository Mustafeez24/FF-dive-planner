from datetime import date

from fastapi import Request

from api.config import Settings
from api.errors import ApiError
from api.services.store import PlanStore, StaffStore
from planner.rules import Rules


def settings(request: Request) -> Settings:
    return request.app.state.settings


def rules(request: Request) -> Rules:
    return request.app.state.rules


def plan_store(request: Request) -> PlanStore:
    return request.app.state.plans


def staff_store(request: Request) -> StaffStore:
    return request.app.state.staff


def parse_date(value: str, label: str = "Dive date") -> date:
    try:
        return date.fromisoformat(value.strip())
    except (ValueError, AttributeError):
        raise ApiError(422, f"{label} must be a real date in YYYY-MM-DD format.", [f"Received: {value[:40]!r}"]) from None
