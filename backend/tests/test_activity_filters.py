"""Tests of the filters of GET /athletes/{id}/activities."""
from datetime import datetime

from app import models
from tests.helpers import make_athlete


def add(db, athlete_id, category, start):
    db.add(models.Activity(
        athlete_id=athlete_id, source="test", name=f"{category} {start:%d}",
        sport=category, sport_category=category, start_time=start, duration_s=60,
    ))
    db.commit()


def ids_days(response):
    return [datetime.fromisoformat(a["start_time"]).day for a in response.json()]


def test_filters(client, db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 3, 1, 8))
    add(db, athlete.id, "cycling", datetime(2025, 3, 5, 8))
    add(db, athlete.id, "running", datetime(2025, 3, 10, 23, 30))
    add(db, athlete.id, "running", datetime(2025, 3, 20, 8))
    url = f"/athletes/{athlete.id}/activities"

    # No filter: everything, most recent first.
    assert ids_days(client.get(url)) == [20, 10, 5, 1]
    # Limit: the most recent ones.
    assert ids_days(client.get(url + "?limit=2")) == [20, 10]
    # Window: both days included (the 10th at 23:30 is still in).
    assert ids_days(client.get(url + "?start=2025-03-05&end=2025-03-10")) == [10, 5]
    # Class, and class + limit (limit applies AFTER the filter).
    assert ids_days(client.get(url + "?sport_category=running&limit=2")) == [20, 10]
    assert ids_days(client.get(url + "?sport_category=cycling")) == [5]


def test_filter_errors(client, db):
    athlete = make_athlete(db)
    url = f"/athletes/{athlete.id}/activities"
    assert client.get(url + "?start=2025-04-01&end=2025-03-01").status_code == 400
    assert client.get(url + "?limit=0").status_code == 422
