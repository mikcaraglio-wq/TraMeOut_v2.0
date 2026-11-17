"""Heart-rate zone thresholds of an activity, depending on its sport.

Pure logic, no HTTP and no database access: it receives an athlete and a
sport and returns a dictionary whose keys are the Activity columns
(z5_threshold_hr ... z0_threshold_hr).

The sport is OUR vocabulary (app/sports.py), because the providers have
already translated their own names by the time an activity is stored.
"""
from ..models import Athlete

ZONE_KEYS = (
    "z5_threshold_hr",
    "z4_threshold_hr",
    "z3_threshold_hr",
    "z2_threshold_hr",
    "z1_threshold_hr",
    "z0_threshold_hr",
)

# Our sport -> threshold profile. Any sport not listed here uses the
# other profile ("other").
SPORT_PROFILE = {
    "running": "run",
    "cycling": "bike",
    "cross_country_skiing": "xc",
    "backcountry_skiing": "bc",
    "other": "other",
}

# Offsets in bpm, added to the athlete's own values:
#   (z4 vs anaerobic, z3 vs anaerobic, z2 vs aerobic, z1 vs aerobic, z0 vs aerobic)
# z5 is always the athlete's max HR.
PROFILE_OFFSETS = {
    "run":  (+7, 0, 0,  -10, -30),
    "bike": (+2, -7, -6, -15, -35),
    "xc":   (+6, -2, -2, -12, -32),
    "bc":   (+3, -5, -5, -15, -35),
    "other": (+3, -5, -5, -15, -35),
}


def get_thresholds_for_sport(athlete: Athlete | None, sport_category: str | None) -> dict[str, int | None]:
    """Return the six HR thresholds (bpm) for this athlete and sport.

    If the athlete (or any of max_hr, anaerobic_threshold_hr,
    aerobic_threshold_hr) is missing, every threshold is None: better no
    zones than wrong ones.
    """
    if (
        athlete is None
        or athlete.max_hr is None
        or athlete.anaerobic_threshold_hr is None
        or athlete.aerobic_threshold_hr is None
    ):
        return {key: None for key in ZONE_KEYS}

    profile = SPORT_PROFILE.get(sport_category or "", "other")
    z4, z3, z2, z1, z0 = PROFILE_OFFSETS[profile]
    an = athlete.anaerobic_threshold_hr
    ae = athlete.aerobic_threshold_hr

    return {
        "z5_threshold_hr": athlete.max_hr,
        "z4_threshold_hr": an + z4,
        "z3_threshold_hr": an + z3,
        "z2_threshold_hr": ae + z2,
        "z1_threshold_hr": ae + z1,
        "z0_threshold_hr": ae + z0,
    }