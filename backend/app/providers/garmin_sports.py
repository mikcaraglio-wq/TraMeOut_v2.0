"""How Garmin activity types ("typeKey") map to OUR sports (app/sports.py).

Edit THIS file to change which Garmin types belong to which sport.

  CURRENT_TYPES  the types in Garmin's current list (from get_activity_types)
  LEGACY_TYPES   older keys that activities recorded long ago may still carry.
                 They are not in Garmin's current list, so I can't verify
                 them: run `python -m app.remap_sports` to see which ones
                 actually occur in your data.

Both are written as  {our sport: [Garmin keys]}. A type that is in neither
falls back to "other" (see sport_for), and the original name stays in
Activity.source_sport, so nothing is lost.
"""

CURRENT_TYPES: dict[str, list[str]] = {
    "running": [
        "running", "trail_running", "treadmill_running", "track_running",
        "virtual_run", "street_running", "indoor_running", "obstacle_run",
        "ultra_run",
    ],
    "cycling": [
        "cycling", "road_biking", "mountain_biking", "gravel_cycling",
        "indoor_cycling", "virtual_ride", "cyclocross", "track_cycling",
        "bmx", "downhill_biking", "enduro_mtb",
    ],
    "strength": [
        "strength_training", "rowing_v2", "indoor_rowing",
    ],
    "flexibility": [
        "yoga", "pilates", "breathwork", "meditation", "mobility",
    ],
    "climbing": [
        "rock_climbing", "bouldering", "indoor_climbing",
    ],
    "backcountry_skiing": [
        "backcountry_skiing", "backcountry_skiing_snowboarding_ws",
        "backcountry_snowboarding",
    ],
    "cross_country_skiing": [
        "cross_country_skiing_ws", "cross_country_indoor_skiing",
        "skate_skiing_ws", "skating_ws","inline_skating",
    ],
    # Every type that is not one of the sports above, decided explicitly
    # (a test checks that no Garmin type is left undecided).
    "other": [
        # other winter_sports:
        "resort_skiing","winter_sports",
        "resort_skiing_snowboarding_ws", "resort_snowboarding",
        # swimming
        "swimming", "lap_swimming", "open_water_swimming",
        # walking / hiking
        "walking", "casual_walking", "speed_walking", "hiking", "rucking",
        "snow_shoe_ws", "mountaineering", "wheelchair_push_walk",
        "wheelchair_push_run",
        # e-bikes and adapted cycling
        "e_bike_fitness", "e_bike_mountain", "e_enduro_mtb",
        "recumbent_cycling", "hand_cycling", "indoor_hand_cycling",
        # cardio / gym / combat / dance
        "indoor_cardio", "fitness_equipment", "hiit", "elliptical",
        "stair_climbing", "floor_climbing", "jump_rope", "boxing",
        "mixed_martial_arts", "dance",
        # water sports
        "kayaking_v2", "paddling_v2", "stand_up_paddleboarding_v2",
        "whitewater_rafting_kayaking", "whitewater_rafting_v2", "sailing_v2",
        "offshore_grinding_v2", "onshore_grinding_v2", "boating_v2",
        "surfing_v2", "windsurfing_v2", "kiteboarding_v2", "wind_kite_surfing",
        "wakeboarding_v2", "wakesurfing", "waterskiing", "water_tubing",
        "water_sports", "snorkeling",
        # diving
        "diving", "apnea_diving", "apnea_hunting", "pool_apnea", "ccr_diving",
        "gauge_diving", "multi_gas_diving", "single_gas_diving",
        # racket_sports
        "tennis_v2", "pickleball", "table_tennis", "badminton", "squash",
        "racquetball", "platform_tennis",
        "paddelball",  # (sic: Garmin's spelling)
        "racket_sports",
        # team_sports
        "soccer", "american_football", "basketball", "baseball", "softball",
        "volleyball", "rugby", "ice_hockey", "field_hockey", "lacrosse",
        "cricket", "ultimate_disc", "team_sports",
        # golf
        "golf", "disc_golf",
        # multisport
        "multi_sport", "transition_v2", "bikeToRunTransition_v2",
        "runToBikeTransition_v2", "swimToBikeTransition_v2",
    ],
}

# Older keys, kept from your draft: they are NOT in Garmin's current list,
# so they can only matter for activities recorded long ago (or not at all).
LEGACY_TYPES: dict[str, list[str]] = {
    "strength": ["rowing"],
    "flexibility": ["flexibility_training"],
    "climbing": ["multipitching"],
    "cross_country_skiing": ["skating","skiroll"],
    "other": [
        "football", "hockey", "tennis", "padel",
        "triathlon", "duathlon", "swimrun", "transition",
        "ice_skating",
        "indoor_walking", "snow_shoe", "cardio", "stair_stepper", "kayaking",
        "paddling", "stand_up_paddleboarding", "sailing", "surfing",
        "windsurfing", "wakeboarding", "atv", "fishing", "offroad_racing",
    ],
}


def _invert(groups: dict[str, list[str]]) -> dict[str, str]:
    """{sport: [keys]} -> {key: sport}. Refuses a key listed twice."""
    result: dict[str, str] = {}
    for sport, keys in groups.items():
        for key in keys:
            if key in result:
                raise ValueError(
                    f"Garmin type '{key}' is listed twice: in '{result[key]}' and in '{sport}'"
                )
            result[key] = sport
    return result


_current = _invert(CURRENT_TYPES)
_legacy = _invert(LEGACY_TYPES)

# A key that is both current and legacy is a mistake: fail at startup,
# not silently. (A dict literal would just keep the last one.)
_both = _current.keys() & _legacy.keys()
if _both:
    raise ValueError(f"Types in both CURRENT_TYPES and LEGACY_TYPES: {sorted(_both)}")

# What the rest of the code uses: Garmin key -> our sport.
SPORT_MAP: dict[str, str] = {**_legacy, **_current}


def sport_for(type_key: str | None) -> str:
    """Our sport for a Garmin type key; "other" if unknown."""
    return SPORT_MAP.get(type_key or "", "other")
