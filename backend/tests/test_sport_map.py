"""Tests that protect the sport mapping from silent mistakes.

Why they matter: sport_for() falls back to "other" without complaining. A
misspelled key just never matches (everything ends up in "other"), and a
misspelled group name creates a sport nobody expects.

Files involved:
  app/sports.py                    our vocabulary (SPORTS)
  app/providers/garmin_sports.py   Garmin type -> our sport (the groups)
"""
from app.providers.garmin_sports import (
    CURRENT_TYPES,
    LEGACY_TYPES,
    SPORT_MAP,
    sport_for,
)
from app.sports import SPORTS

# Snapshot of the activity types Garmin reported (from get_activity_types).
# Garmin can add types over time: to refresh it, run the get_activity_types
# script again, paste the new list here, and the tests below tell you which
# new types still need a group.
GARMIN_TYPE_KEYS = set("""
american_football apnea_diving apnea_hunting
backcountry_skiing backcountry_skiing_snowboarding_ws
backcountry_snowboarding badminton baseball basketball bikeToRunTransition_v2
bmx boating_v2 bouldering boxing breathwork casual_walking ccr_diving cricket
cross_country_indoor_skiing cross_country_skiing_ws cycling cyclocross dance
disc_golf diving downhill_biking e_bike_fitness e_bike_mountain
e_enduro_mtb  elliptical enduro_mtb field_hockey
fitness_equipment floor_climbing gauge_diving golf gravel_cycling
hand_cycling hiit hiking
ice_hockey indoor_cardio indoor_climbing indoor_cycling
indoor_hand_cycling indoor_rowing indoor_running inline_skating jump_rope
kayaking_v2 kiteboarding_v2 lacrosse lap_swimming meditation mixed_martial_arts
mobility mountain_biking mountaineering
multi_gas_diving multi_sport obstacle_run offshore_grinding_v2
onshore_grinding_v2 open_water_swimming paddelball paddling_v2
pickleball pilates platform_tennis pool_apnea racket_sports
racquetball recumbent_cycling resort_skiing
resort_skiing_snowboarding_ws resort_snowboarding road_biking rock_climbing
rowing_v2 rucking rugby runToBikeTransition_v2 running sailing_v2
single_gas_diving skate_skiing_ws skating_ws snorkeling snow_shoe_ws
soccer softball speed_walking squash stair_climbing
stand_up_paddleboarding_v2 street_running strength_training
surfing_v2 swimToBikeTransition_v2 swimming table_tennis team_sports tennis_v2
track_cycling track_running trail_running transition_v2 treadmill_running
ultimate_disc ultra_run virtual_ride virtual_run volleyball wakeboarding_v2
wakesurfing walking water_sports water_tubing waterskiing wheelchair_push_run
wheelchair_push_walk whitewater_rafting_kayaking whitewater_rafting_v2
wind_kite_surfing windsurfing_v2 winter_sports yoga
""".split())


def keys_of(groups):
    """All the Garmin keys listed in a {sport: [keys]} dictionary."""
    return {key for keys in groups.values() for key in keys}


def test_every_group_name_is_one_of_our_sports():
    # Catches a typo in a group name ("others"), or a sport removed from
    # sports.py while still used in the groups.
    for groups in (CURRENT_TYPES, LEGACY_TYPES):
        wrong = set(groups) - set(SPORTS)
        assert not wrong, f"Not in app/sports.py: {sorted(wrong)}"


def test_current_types_match_garmins_list_exactly():
    current = keys_of(CURRENT_TYPES)
    # In our groups but not in Garmin's list: a typo, or it belongs in LEGACY_TYPES.
    assert not current - GARMIN_TYPE_KEYS, sorted(current - GARMIN_TYPE_KEYS)
    # In Garmin's list but not decided: it would fall back to "other" silently.
    assert not GARMIN_TYPE_KEYS - current, sorted(GARMIN_TYPE_KEYS - current)


def test_legacy_types_are_not_in_garmins_current_list():
    # If Garmin now lists a "legacy" key, it belongs in CURRENT_TYPES.
    assert not keys_of(LEGACY_TYPES) & GARMIN_TYPE_KEYS


def test_sports_used_by_the_reports_are_part_of_our_vocabulary():
    # services/reports.py has one set of columns per sport; this test
    # (and test_every_sport_has_a_suffix) keeps the two lists in step.
    assert {"running", "cycling", "backcountry_skiing"} <= set(SPORTS)


def test_unknown_or_missing_type_falls_back_to_other():
    assert sport_for("brand_new_garmin_type") == "other"
    assert sport_for(None) == "other"


def test_legacy_type_is_still_translated():
    # These two lines encode YOUR current choices: if you change the
    # vocabulary on purpose, update the expected values here.
    assert sport_for("tennis") == "other"
    assert SPORT_MAP["rowing"] == "strength"
