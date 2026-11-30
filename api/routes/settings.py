from fastapi import APIRouter, Depends

from api.deps import rules
from api.schemas.settings import ActivityRule, RulesView
from planner.rules import Rules

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("", response_model=RulesView)
def get_settings(rules: Rules = Depends(rules)) -> RulesView:
    return RulesView(
        max_batches=rules.max_batches,
        sites=[rules.site(b) for b in range(1, rules.max_batches + 1)],
        ow_preferred_batches=list(rules.ow_preferred_batches),
        double_dive_min_gap_batches=rules.double_dive_min_gap_batches,
        target_underwater_minutes=rules.target_minutes,
        target_is_hard_cap=rules.treat_target_as_cap,
        dm_tail_mode=rules.dm_tail_mode,
        dm_tail_fun_group_size=rules.dm_tail_fun_group_size,
        boat_capacity_per_batch=rules.boat_capacity_per_batch or None,
        activities=[ActivityRule(code=a.code, label=a.label, dives=a.dives, minutes_per_dive=a.minutes_per_dive,
                                 max_divers_per_leader=a.max_divers_per_leader,
                                 duration_confirmed=a.duration_confirmed, leader_roles=list(a.leader_roles))
                    for a in rules.activities.values()],
        unconfirmed=rules.unconfirmed(),
    )
