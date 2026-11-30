from fastapi import APIRouter, Depends, File, Form, Request, UploadFile

from api.config import Settings
from api.deps import parse_date, rules, settings
from api.errors import ApiError
from api.schemas.bookings import BookingPreview
from api.services.planning import preview_bookings
from api.services.uploads import read_csv_upload, safe_file_name, temporary_csv
from planner.rules import Rules

router = APIRouter(prefix="/bookings", tags=["bookings"])

SAMPLE_NAME = "sample_bookings.csv (sample data)"


@router.post("/preview", response_model=BookingPreview)
async def preview(
    dive_date: str = Form(...),
    source: str = Form("upload"),
    file: UploadFile | None = File(None),
    cfg: Settings = Depends(settings),
    rules: Rules = Depends(rules),
) -> BookingPreview:
    day = parse_date(dive_date)
    if source == "sample":
        return preview_bookings(cfg.sample_bookings, SAMPLE_NAME, day, rules)
    if source != "upload":
        raise ApiError(422, "source must be 'upload' or 'sample'.")
    if file is None:
        raise ApiError(400, "Choose a booking CSV file to upload.")
    content = await read_csv_upload(file, cfg.max_upload_bytes)
    with temporary_csv(content) as path:
        return preview_bookings(path, safe_file_name(file.filename), day, rules)
