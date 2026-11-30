from fastapi import APIRouter, Depends, File, Form, Query, UploadFile

from api.config import Settings
from api.deps import parse_date, plan_store, rules, settings, staff_store
from api.errors import ApiError
from api.routes.bookings import SAMPLE_NAME
from api.schemas.plans import PlanList, PlanListItem, PlanOut, Report
from api.services.planning import generate_plan, generate_plan_from_manual
from api.services.reports import FORMATS, report_file_name
from api.services.store import PlanStore, StaffStore
from api.services.uploads import read_csv_upload, safe_file_name, temporary_csv
from planner.rules import Rules

router = APIRouter(prefix="/plans", tags=["plans"])


def _item(p: PlanOut) -> PlanListItem:
    return PlanListItem(
        id=p.id, created_at=p.created_at, dive_date=p.dive_date, source=p.source, source_name=p.source_name,
        approved=p.approved, total_guests=p.summary.total_guests, batches_used=p.summary.batches_used,
        freelancers_required=p.summary.freelancers_required, guests_not_scheduled=p.summary.guests_not_scheduled,
    )


@router.post("/generate", response_model=PlanOut, status_code=201)
async def generate(
    dive_date: str = Form(...),
    source: str = Form("upload"),
    staff_ids: list[str] = Form([]),
    file: UploadFile | None = File(None),
    manual_entries: str = Form("[]"),
    cfg: Settings = Depends(settings),
    rules: Rules = Depends(rules),
    plans: PlanStore = Depends(plan_store),
    staff: StaffStore = Depends(staff_store),
) -> PlanOut:
    day = parse_date(dive_date)
    known = {r["id"]: r for r in staff.all()}
    if unknown := [i for i in staff_ids if i not in known]:
        raise ApiError(422, "Some selected staff members do not exist.", unknown)
    extra = [known[i] for i in dict.fromkeys(staff_ids)]

    import json
    entries = json.loads(manual_entries)

    if source == "sample":
        plan, markdown = generate_plan(cfg.sample_bookings, day, rules, "sample", SAMPLE_NAME, extra)
    elif source == "upload":
        if file is None:
            raise ApiError(400, "Choose a booking CSV file to upload.")
        content = await read_csv_upload(file, cfg.max_upload_bytes)
        with temporary_csv(content) as path:
            plan, markdown = generate_plan(path, day, rules, "upload", safe_file_name(file.filename), extra)
    elif source == "manual":
        if not entries:
            raise ApiError(400, "No manual entries provided.")
        plan, markdown = generate_plan_from_manual(entries, day, rules, extra)
    else:
        raise ApiError(422, "source must be 'upload', 'sample', or 'manual'.")
    plans.save(plan, markdown)
    return plan


@router.get("", response_model=PlanList)
def list_plans(limit: int = Query(10, ge=1, le=50), plans: PlanStore = Depends(plan_store)) -> PlanList:
    recent, total = plans.recent(limit)
    return PlanList(items=[_item(p) for p in recent], total=total)


@router.get("/{plan_id}", response_model=PlanOut)
def get_plan(plan_id: str, plans: PlanStore = Depends(plan_store)) -> PlanOut:
    plan = plans.get(plan_id)
    if plan is None:
        raise ApiError(404, "Plan not found.")
    return plan


@router.get("/{plan_id}/report", response_model=Report)
def get_report(plan_id: str, plans: PlanStore = Depends(plan_store)) -> Report:
    plan, markdown = plans.get(plan_id), plans.report(plan_id)
    if plan is None or markdown is None:
        raise ApiError(404, "Plan not found.")
    return Report(plan_id=plan.id, dive_date=plan.dive_date, file_name=report_file_name(plan.dive_date),
                  markdown=markdown, formats=list(FORMATS))
