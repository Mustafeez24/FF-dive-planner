import csv
from dataclasses import dataclass
from pathlib import Path

from planner.bookings import TRUE_VALUES
from planner.rules import ROLES, Rules

REGULAR = "regular"
ADDITIONAL = "additional"
FREELANCER = "freelancer"


@dataclass(frozen=True)
class StaffMember:
    name: str
    role: str
    kind: str
    role_confirmed: bool = True
    low_air_consumption: bool = False


def regular_staff(rules: Rules) -> list[StaffMember]:
    return [
        StaffMember(s.name, s.role, REGULAR, s.role_confirmed, s.low_air_consumption)
        for s in rules.staff
    ]


def load_additional_staff(path: Path) -> list[StaffMember]:
    """Reads a CSV with columns name, role and optionally low_air_consumption."""
    members = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for line_no, row in enumerate(csv.DictReader(f), start=2):
            name = (row.get("name") or "").strip()
            role = (row.get("role") or "").strip().upper()
            if not name or role not in ROLES:
                raise ValueError(f"Line {line_no} of {path}: each row needs a name and a role from {', '.join(ROLES)}.")
            low_air = (row.get("low_air_consumption") or "").strip().lower() in TRUE_VALUES
            members.append(StaffMember(name, role, ADDITIONAL, True, low_air))
    return members
