# FlyingFish Daily Dive Planner

Builds tomorrow's boat operations plan from a booking CSV, applying the Dive Operations SOP.
Python 3.11+, no dependencies.

```bash
python3 -m planner plan data/sample_bookings.csv --date 2026-11-30 --out output/plan_2026-11-30.md
python3 -m planner summary data/sample_bookings.csv --date 2026-11-30
python3 -m unittest discover -s tests -t .
```

`plan` exits with status 1 if any mandatory SOP check fails. Add freelancers or extra staff you already
have with `--staff extra.csv` (columns `name, role, low_air_consumption`; roles `INSTRUCTOR`, `DIVEMASTER`,
`FUN_DIVE_STAFF`).

Booking CSV columns: `booking_id, guest_name, date, activity` (required), then optional `dives,
minutes_per_dive, course_day, amount, notes, experience, rental_gear, self_geared`. One row per guest.

## Layout

| File | Purpose |
|---|---|
| `config/rules.toml` | Every SOP threshold and every unconfirmed assumption |
| `planner/bookings.py` | CSV import and booking validation |
| `planner/grouping.py` | Packs guests into groups of up to 3 (OW/Fun) or 1 (DSD), keeping bookings together |
| `planner/scheduler.py` | Assigns batches, leaders and tails; adds freelancers only when needed |
| `planner/validator.py` | Independent check of a finished plan against each SOP rule |
| `planner/logistics.py` | Cylinders, gear sets, spare belts |
| `planner/report.py` | Markdown plan |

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

### Unconfirmed (listed at the top of every plan until confirmed)

1. OW and Fun Dive duration per dive. 45 minutes is configured. The SOP's cylinder rules imply 40-minute certified dives.
2. Abhinav and Jake as Instructors available all day.
3. Divemaster tail on every group of 3 Fun Divers: the SOP 6 table says always, SOP 1 says only mixed experience or rental gear. Set `dm_tail_mode = "conditional"` to use SOP 1.
4. The 120-minute target used as a hard cap, and applied to Divemasters too.
5. Strict reading of the OW-to-DSD break.
6. OW students on different course days kept in separate groups.
7. Boat capacity per batch (enforced once set).
8. Freelancer selection rules, batch timings, and the "2x40" double dives the SOP mentions but the booking types do not include.
