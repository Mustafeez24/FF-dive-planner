from fastapi import APIRouter, Depends

from api.deps import rules, staff_store
from api.errors import ApiError
from api.schemas.staff import StaffCreate, StaffList, StaffOut
from api.services.store import StaffStore, new_id
from planner.rules import ROLES, Rules

router = APIRouter(prefix="/staff", tags=["staff"])


def _additional(record: dict) -> StaffOut:
    return StaffOut(id=record["id"], name=record["name"], role=record["role"], kind="additional",
                    role_confirmed=True, low_air_consumption=record["low_air_consumption"])


@router.get("", response_model=StaffList)
def list_staff(rules: Rules = Depends(rules), store: StaffStore = Depends(staff_store)) -> StaffList:
    return StaffList(
        regular=[StaffOut(name=s.name, role=s.role, kind="regular", role_confirmed=s.role_confirmed,
                          low_air_consumption=s.low_air_consumption) for s in rules.staff],
        additional=[_additional(r) for r in store.all()],
        roles=list(ROLES),
    )


@router.post("", response_model=StaffOut, status_code=201)
def add_staff(body: StaffCreate, rules: Rules = Depends(rules), store: StaffStore = Depends(staff_store)) -> StaffOut:
    taken = {s.name.lower() for s in rules.staff} | {r["name"].lower() for r in store.all()}
    if body.name.lower() in taken:
        raise ApiError(409, f"A staff member named '{body.name}' already exists.")
    record = {"id": new_id(), "name": body.name, "role": body.role, "low_air_consumption": body.low_air_consumption}
    return _additional(store.add(record))


@router.delete("/{staff_id}", status_code=204)
def remove_staff(staff_id: str, store: StaffStore = Depends(staff_store)) -> None:
    if not store.remove(staff_id):
        raise ApiError(404, "That staff member was not found. Regular staff cannot be removed here.")
