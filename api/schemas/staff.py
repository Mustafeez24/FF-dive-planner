from typing import Literal

from pydantic import BaseModel, Field, field_validator

Role = Literal["INSTRUCTOR", "DIVEMASTER", "FUN_DIVE_STAFF"]


class StaffOut(BaseModel):
    id: str | None = None
    name: str
    role: Role
    kind: Literal["regular", "additional"]
    role_confirmed: bool
    low_air_consumption: bool


class StaffList(BaseModel):
    regular: list[StaffOut]
    additional: list[StaffOut]
    roles: list[Role]


class StaffCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    role: Role
    low_air_consumption: bool = False

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("Name cannot be blank.")
        if any(ch in value for ch in ',"\n\r'):
            raise ValueError("Name cannot contain commas, quotes or line breaks.")
        if value.lower().startswith("freelance "):
            raise ValueError("Names starting with 'Freelance' are reserved for freelancers the planner adds.")
        return value
