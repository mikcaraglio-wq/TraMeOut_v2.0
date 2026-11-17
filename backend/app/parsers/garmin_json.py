"""Parser for Garmin's "chart data" JSON (the response of get_activity_details),
stored compressed with gzip as the raw recording.

The payload has two parts:
  metricDescriptors:     [{"metricsIndex": 0, "key": "directTimestamp"}, ...]
                         = the NAME of each position
  activityDetailMetrics: [{"metrics": [1700000000000, 128.0, ...]}, ...]
                         = one row per instant, values by POSITION
So we first build {key: position}, then read the values by position.

The key names below are the ones I know of; some may differ for your watch
or account. A channel whose key is not found simply stays None. Because
the raw JSON is stored, you can fix a key here and run
`python -m app.rebuild_details`: nothing is downloaded again.
"""
import gzip
import json

from ..providers.base import ActivityDetails, ProviderError, make_details


def details_from_payload(raw: dict) -> ActivityDetails:
    """Garmin's decoded JSON -> ActivityDetails."""
    positions = {d["key"]: d["metricsIndex"] for d in raw.get("metricDescriptors") or []}
    rows = [r["metrics"] for r in raw.get("activityDetailMetrics") or []]

    # print (f"Keys available: {sorted(positions)}")
    # Keys available running: ['directAvailableStamina', 'directBodyBattery', 'directDoubleCadence', 
    #    'directElevation', 'directFractionalCadence', 'directGradeAdjustedSpeed', 
    #    'directGroundContactBalanceLeft', 'directGroundContactTime', 'directHeartRate', 
    #    'directLatitude', 'directLongitude', 'directPerformanceCondition', 
    #    'directPotentialStamina', 'directPower', 'directRespirationRate', 
    #    'directRunCadence', 'directSpeed', 'directStrideLength', 'directTimestamp', 
    #    'directVerticalOscillation', 'directVerticalRatio', 'directVerticalSpeed', 
    #    'sumAccumulatedPower', 'sumDistance', 'sumDuration', 'sumElapsedDuration', 'sumMovingDuration']
    # Keys available strenght: ['directBodyBattery', 'directCaloriesBurnRate', 'directHeartRate', 
    #    'directTimestamp', 'sumDistance', 'sumDuration', 'sumElapsedDuration', 'sumMovingDuration']
    # Keys available: ['directAirTemperature', 'directBodyBattery', 'directDoubleCadence', 'directElevation', 
    #    'directFractionalCadence', 'directHeartRate', 'directLatitude', 'directLongitude', 'directRunCadence', 
    #    'directSpeed', 'directTimestamp', 'directVerticalSpeed', 'sumDistance', 'sumDuration', 
    #    'sumElapsedDuration', 'sumMovingDuration']



    if not rows or not positions:
        # A VALID answer (manual activity, or recorded without sensors):
        # an empty series. It gets stored, so we never ask Garmin again.
        return make_details([])

    if "directTimestamp" not in positions:
        # Self-diagnosing error: if Garmin renames keys, you can read the
        # real names right here.
        raise ProviderError(
            "Garmin detail format not recognised (no 'directTimestamp'). "
            f"Keys available: {sorted(positions)}"
        )

    def column(key: str):
        i = positions[key]
        return [row[i] if i < len(row) else None for row in rows]

    timestamps = column("directTimestamp")  # milliseconds since 1970

    # Keep only the rows that have a time; express time as seconds since
    # the first one.
    keep = [i for i, t in enumerate(timestamps) if t is not None]
    if not keep:
        return make_details([])
    start = timestamps[keep[0]]

    def pick(keys: tuple, convert):
        """One channel. Several possible key names: the first with a value wins."""
        columns = [column(k) for k in keys if k in positions]
        values = []
        for i in keep:
            value = next((c[i] for c in columns if c[i] is not None), None)
            values.append(None if value is None else convert(value))
        return values

    # Rounding keeps the stored JSON compact without losing useful precision
    # (6 decimals of a degree is about 10 cm).
    return make_details(
        time_s=[round((timestamps[i] - start) / 1000) for i in keep],
        heart_rate=pick(("directHeartRate",), lambda v: int(round(v))),
        speed_ms=pick(("directSpeed",), lambda v: round(v, 3)),
        altitude_m=pick(("directElevation",), lambda v: round(v, 1)),
        distance_m=pick(("sumDistance",), lambda v: round(v, 1)),
        latitude=pick(("directLatitude",), lambda v: round(v, 6)),
        longitude=pick(("directLongitude",), lambda v: round(v, 6)),
        cadence=pick(("directRunCadence", "directBikeCadence"), lambda v: int(round(v))),
        power=pick(("directPower",), lambda v: int(round(v))),
        respiration_rate=pick(("directRespirationRate",), lambda v: int(round(v))),
        vertical_speed=pick(("directVerticalSpeed",), lambda v: round(v,1)),
    )


def parse_garmin_json_gz(data: bytes) -> ActivityDetails:
    """Raw bytes (gzip-compressed JSON) -> ActivityDetails."""
    try:
        raw = json.loads(gzip.decompress(data))
    except (OSError, ValueError) as e:  # bad gzip / bad JSON
        raise ProviderError(f"Could not read the stored Garmin JSON: {e}")
    return details_from_payload(raw)
