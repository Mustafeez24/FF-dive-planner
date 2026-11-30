# FlyingFish Daily Dive Planner

Builds the daily boat operations plan for FlyingFish Scuba School from a booking CSV and applies the Dive
Operations SOP. It has two parts that run independently:

- **Backend**: a FastAPI service (`api/`) that wraps the Python planner engine (`planner/`).
- **Frontend**: a Next.js dashboard (`frontend/`) that only displays what the API returns. All scheduling,
  staffing and SOP validation happens in Python; none of it is repeated in TypeScript.

```
ff-dive-planner/
  planner/    scheduling engine, SOP validator, logistics, report, payment reconciliation
  config/     rules.toml (SOP rules and regular staff), finance.toml
  data/       sample bookings and a sample Razorpay export (never modified by the app)
  api/        FastAPI application
  frontend/   Next.js application
  tests/      Python tests (engine and API)
  output/     generated reports; output/app/ holds the web app's saved plans and added staff (git-ignored)
```

## Running it on Windows

Install **Python 3.11 or newer** and **Node.js 20.9 or newer** first. Open two terminals in the project folder.

**Terminal 1: backend**

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn api.main:app --reload --port 8000
```

**Terminal 2: frontend**

```
cd frontend
npm install
npm run dev
```

| What | URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend | http://localhost:8000 |
| API documentation | http://localhost:8000/docs |

Notes:

- If PowerShell refuses to run `activate`, use Command Prompt, or run
  `Set-ExecutionPolicy -Scope Process RemoteSigned` in that PowerShell window first.
- The frontend finds the backend through `NEXT_PUBLIC_API_BASE_URL`. It defaults to `http://localhost:8000`, so
  you only need to set it if the backend runs elsewhere: run `copy .env.example .env.local` in `frontend`, edit
  the URL, then restart `npm run dev`.
- The backend accepts requests from `http://localhost:3000` and `http://127.0.0.1:3000` only. To use another address, set `FF_CORS_ORIGINS`
  (comma separated) before starting it. `FF_APP_DATA_DIR` changes where saved plans and staff are kept.
- The backend and frontend are separate: either can be started, stopped and tested without the other.

## Using the web app

| Page | What it does |
|---|---|
| Dashboard | Figures from the most recent plan, recent plans, tomorrow's date, quick actions |
| Bookings | Upload a CSV, validate it and preview every row before using it |
| Daily Planner | Choose the date and booking data, generate the plan, see batches and SOP validation |
| Staff Management | Regular, additional and freelance staff with their assignments; add additional staff |
| Logistics | Cylinders, reuse requirements, gear, self-geared guests and the safety checklist |
| Reports | The Markdown report, with download and print |
| Settings | The operating rules in use (read-only) and the connection to the API |

Things that behave the same way everywhere:

- A plan is shown as passing only when **every mandatory SOP check passes**. Otherwise it shows FAIL, "not
  approved", the exact problems the validator found, and any guests who could not be scheduled.
- Regular staff come from `config/rules.toml`: **Parv and Jake**, both Instructors available for all 4
  batches. The frontend never contains a staff name.
- Staff added in the app are used only when selected on the Daily Planner. The scheduler decides every
  assignment and adds freelancers only when the day needs them.
- Plans made from the bundled sample file are labelled "sample data" in the app and in the report.
- Uploaded CSV files are read from a temporary file that is deleted straight after the request. They are never
  stored, and the files in `data/` are never written to.
- The checklist on the Logistics page starts unticked; ticks are not saved.

### API

| Endpoint | Purpose |
|---|---|
| `GET /api/health` | Liveness check |
| `GET /api/staff` | Regular staff, additional staff and the allowed roles |
| `POST /api/staff` | Add an additional staff member |
| `DELETE /api/staff/{id}` | Remove an additional staff member |
| `POST /api/bookings/preview` | Validate a CSV (or the sample file) for a date and return every row |
| `POST /api/plans/generate` | Run the scheduler, validator and logistics; save and return the plan |
| `GET /api/plans` | Recent plans |
| `GET /api/plans/{plan_id}` | One saved plan |
| `GET /api/plans/{plan_id}/report` | The Markdown report (`formats` lists what can be produced) |
| `GET /api/settings` | The rules in use, read-only |

Errors always look like `{"detail": {"message": "...", "problems": ["..."]}}`. Storage sits behind the
`PlanStore` and `StaffStore` interfaces in `api/services/store.py`, so a PostgreSQL version can replace the file
storage later without touching the routes. PDF export would be added as another format in
`api/services/reports.py` and `frontend/src/lib/reportFormats.ts`.

### Keeping the frontend types in step with the API

The frontend's TypeScript types are generated from the API's schema. After changing anything in `api/schemas/`:

```
python -m api.export_openapi
cd frontend
npm run types:generate
```

A Python test fails if `frontend/openapi.json` is out of date.

## Tests

With the virtual environment active, in the project folder:

```
python -m unittest discover -s tests -t .
```

In `frontend`:

```
npm test
npm run typecheck
npm run build
```

## Not in the web app yet

Razorpay reconciliation (the command line still has it), sign-in, a database, PDF export and booking-platform
integration. Plans and added staff are kept as files under `output/app/`.

## Command line

The engine can also be used without the web app. Python 3.11+, no extra packages:

```bash
python3 -m planner plan data/sample_bookings.csv --date 2026-11-30 --payments data/sample_razorpay.csv --out output/plan_2026-11-30.md
python3 -m planner reconcile data/sample_bookings.csv --date 2026-11-30 --payments data/sample_razorpay.csv
python3 -m planner summary data/sample_bookings.csv --date 2026-11-30
```

`plan` exits with status 1 if any mandatory SOP check fails. Add freelancers or extra staff you already
have with `--staff extra.csv` (columns `name, role, low_air_consumption`; roles `INSTRUCTOR`, `DIVEMASTER`,
`FUN_DIVE_STAFF`).

Booking CSV columns: `booking_id, guest_name, date, activity` (required), then optional `dives,
minutes_per_dive, course_day, amount, notes, experience, rental_gear, self_geared, email, phone`. One row per guest.
`amount` is the guest's price before GST. `activity` is one of `OW`, `FUN`, `DSD_1x40`, `DSD_2x20`.

## Engine layout

| File | Purpose |
|---|---|
| `config/rules.toml` | Every SOP threshold, the regular staff and every confirmed assumption |
| `planner/bookings.py` | CSV import and booking validation |
| `planner/grouping.py` | Packs guests into groups of up to 3 (OW/Fun) or 1 (DSD), keeping bookings together |
| `planner/scheduler.py` | Assigns batches, leaders and tails; adds freelancers only when needed |
| `planner/validator.py` | Independent check of a finished plan against each SOP rule |
| `planner/logistics.py` | Cylinders, gear sets, spare belts |
| `planner/finance.py` | GST, Razorpay import and payment reconciliation |
| `config/finance.toml` | GST rate and Razorpay export layout |
| `planner/report.py` | Markdown plan and the safety checklist |

## SOP compliance

### Implemented and enforced by both the scheduler and the validator

| SOP | Rule |
|---|---|
| 1 Ratios | OW and Fun Dives at most 1:3; DSDs strictly 1:1; one group per staff member per batch |
| 1 Ratios / 6 | Divemaster tail on groups of 3 Fun Divers |
| 1 Continuity | Every multi-dive guest (OW, Fun, 2x20 DSD) keeps one leader all day |
| 1 Role Boundaries | Divemasters and Fun Dive staff may guide Fun Divers or tail, never lead OW or DSD |
| 1 Instructor Breaks | No DSD in the batch right after an instructor's OW batch |
| 1 Workload Parity | Balanced by underwater minutes, 2x20 DSDs counted as 20 per dive, 120-minute target |
| 2 Four-Batch Cap | Batches 1 to 4 only |
| 2 Site Flow | Batches 1-2 at Site A, 3-4 at Site B |
| 2 / 6 Double-dive spacing | At least one full batch out of the water between dives |
| 2 Site Switch | Dive 1 at Site A, Dive 2 at Site B |
| 2 Course Priority | OW dives in batches 1 and 3; DSDs fill remaining capacity |

### Implemented in the plan's logistics and checklist (cannot be checked from bookings)

| SOP | Rule |
|---|---|
| 3 Cylinders | 1 cylinder across both 2x20 DSD dives (with a contingency count below 110 bar); 1 tank per 40-minute certified dive with reuse at 130+ bar; instructor single-cylinder blocks at 120+ bar for low-air staff; 3 emergency spares never in routine batches |
| 3 Depth / reserve | 10 m cap and 50 bar surface reserve on the checklist |
| 3 Rack segregation | Full/Empty zones on the checklist |
| 4 Gear | Named dedicated sets for OW and Fun Divers; shared DSD pool sized to the busiest batch; sanitisation count; self-geared inspection and 1 spare weight belt each; rolling washdown in batches 3 and 4 |
| 5 Safety | Go/no-go before Batch 1 and Site B, DSD skill gate, BWRAF, emergency kit, headcounts in and out every batch |

### Confirmed by the CEO (points the SOP left open)

1. OW and Fun Dives are 40 minutes per dive.
2. Parv and Jake are Instructors, available for all 4 batches.
3. Every group of 3 Fun Divers gets a Divemaster tail (SOP 6 table).
4. 120 underwater minutes is a hard daily cap for everyone in the water, Divemasters included.
5. No DSD in the batch straight after any of an instructor's OW batches.
6. OW students on different course days never share a group.
7. Boat capacity is not a constraint.
8. The plan counts the freelancers needed by role; the CEO chooses the people.

Not yet defined: batch timings, and the "2x40" double dives the SOP mentions but the booking types do not include.

## Payment reconciliation

GST is 18% on every activity, added on top of the booking amount (both confirmed by the CEO).

A Razorpay payment is linked to a booking by, in order: the booking ID anywhere in notes, description or
order receipt; the guest's email or phone; the guest's name. Only the first two count as collected. A
name match, even with the exact amount, is never counted: it is reported as a discrepancy to confirm.

The report keeps two things apart:

- **Outstanding**: what is still owed on priced bookings. Razorpay collected + outstanding = total payable.
- **Discrepancies**: money that cannot be applied to a booking yet (overpayments, name-only matches, money
  received for a booking with no amount). They are in neither figure above.

A booking with no amount is shown as "Amount not provided – confirm at arrival" and left out of every total.
No standard price is ever assumed.

| Payment | Counted as collected |
|---|---|
| `captured` | Yes, minus any partial refund |
| `refunded` | No |
| `created`, `authorized` | No (pending) |
| `failed` | No |
| The same payment ID twice in the export | Once |
| Two captured payments for one booking | Up to the amount payable; the excess is a discrepancy |
| Not matching any booking for the date | No, and not a discrepancy for this date; listed for review |

Still to confirm: the column names and amount unit of a real FlyingFish Razorpay export
(`config/finance.toml`, `columns_confirmed`).
