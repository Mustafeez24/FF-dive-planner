from pydantic import BaseModel


class ActivityRule(BaseModel):
    code: str
    label: str
    dives: int
    minutes_per_dive: int
    max_divers_per_leader: int
    duration_confirmed: bool
    leader_roles: list[str]


class RulesView(BaseModel):
    """Read-only view of config/rules.toml. Rules are changed in that file, not through the API."""

    max_batches: int
    sites: list[str]
    ow_preferred_batches: list[int]
    double_dive_min_gap_batches: int
    target_underwater_minutes: int
    target_is_hard_cap: bool
    dm_tail_mode: str
    dm_tail_fun_group_size: int
    boat_capacity_per_batch: int | None
    activities: list[ActivityRule]
    unconfirmed: list[str]
