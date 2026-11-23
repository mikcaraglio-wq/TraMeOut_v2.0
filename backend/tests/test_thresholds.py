"""Tests of the heart-rate zone thresholds of an activity.

Two levels: the pure function (athlete + sport -> six limits) and the sync,
which stores those limits on every NEW activity.
"""
from datetime import date

from sqlalchemy import select

from app import models
from app.providers.fake import FakeProvider
from app.services.sync import sync_athlete
from app.services.thresholds import ZONE_KEYS, get_thresholds_for_sport
from tests.helpers import make_athlete

# max 190, anaerobic 170, aerobic 145: easy numbers to check by hand.
ATHLETE = models.Athlete(
    name="A", sex="M", birth_date=date(1990, 1, 1),
    max_hr=190, anaerobic_threshold_hr=170, aerobic_threshold_hr=145,
)


def limits(sport_category):
    """(z5, z4, z3, z2, z1, z0) in the order of ZONE_KEYS."""
    result = get_thresholds_for_sport(ATHLETE, sport_category)
    return tuple(result[key] for key in ZONE_KEYS)


def test_running_thresholds():
    assert limits("running") == (190, 177, 170, 145, 135, 115)


def test_cycling_thresholds():
    assert limits("cycling") == (190, 172, 163, 139, 130, 110)


def test_cross_country_skiing_thresholds():
    assert limits("cross_country_skiing") == (190, 176, 168, 143, 133, 113)


def test_backcountry_skiing_thresholds():
    assert limits("backcountry_skiing") == (190, 173, 165, 140, 130, 110)


def test_sports_without_their_own_profile_use_the_other_one():
    assert limits("strength") == limits("other")
    assert limits("climbing") == limits("other")
    assert limits(None) == limits("other")


def test_without_athlete_values_there_are_no_thresholds():
    # Better no zones than wrong ones: ONE missing value is enough.
    for missing in ("max_hr", "anaerobic_threshold_hr", "aerobic_threshold_hr"):
        values = dict(max_hr=190, anaerobic_threshold_hr=170, aerobic_threshold_hr=145)
        values[missing] = None
        athlete = models.Athlete(name="A", sex="M", birth_date=date(1990, 1, 1), **values)
        assert set(get_thresholds_for_sport(athlete, "running").values()) == {None}, missing

    assert set(get_thresholds_for_sport(None, "running").values()) == {None}


# ---------- the sync stores them ----------

def test_sync_stores_the_thresholds_of_each_sport(db):
    athlete = make_athlete(db)
    athlete.max_hr, athlete.anaerobic_threshold_hr, athlete.aerobic_threshold_hr = 190, 170, 145
    db.commit()

    sync_athlete(db, athlete.id, FakeProvider(athlete.id), only_new=False)

    activities = db.scalars(select(models.Activity)).all()
    categories = {a.sport_category for a in activities}
    assert {"running", "cycling"} <= categories  # the fake data has both

    for a in activities:
        assert a.z5_threshold_hr == 190
        if a.sport_category == "running":
            assert (a.z4_threshold_hr, a.z3_threshold_hr) == (177, 170)
        if a.sport_category == "cycling":
            assert (a.z4_threshold_hr, a.z3_threshold_hr) == (172, 163)


def test_sync_without_athlete_values_stores_no_thresholds(db):
    athlete = make_athlete(db)  # no max_hr etc.

    sync_athlete(db, athlete.id, FakeProvider(athlete.id), only_new=False)

    for a in db.scalars(select(models.Activity)):
        assert all(getattr(a, key) is None for key in ZONE_KEYS)
