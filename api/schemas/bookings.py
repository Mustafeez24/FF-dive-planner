from datetime import date
from typing import Literal

from pydantic import BaseModel

RowStatus = Literal["valid", "invalid", "other_date"]


class BookingRow(BaseModel):
    line: int
    booking_id: str
    guest_name: str
    date: str
    activity: str
    dives: str
    minutes_per_dive: str
    course_day: str
    amount: str
    notes: str
    experience: str
    rental_gear: str
    self_geared: str
    status: RowStatus
    problems: list[str]
    missing_amount: bool


class PreviewSummary(BaseModel):
    total_rows: int
    valid_for_date: int
    invalid: int
    other_dates: int
    bookings_for_date: int
    guests_for_date: int
    underwater_minutes_for_date: int


class BookingPreview(BaseModel):
    file_name: str
    dive_date: date
    columns: list[str]
    required_columns: list[str]
    optional_columns: list[str]
    missing_required_columns: list[str]
    file_problems: list[str]
    dates_found: list[str]
    rows: list[BookingRow]
    summary: PreviewSummary
    can_generate: bool
