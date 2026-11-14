"""Tests of the HTTP API, as the frontend would use it."""
from sqlalchemy import func, select

from app import models
from app.providers import garmin
from tests.helpers import add_activity

ATHLETE = {"name": "Anna", "sex": "F", "birth_date": "1995-04-12"}


def test_create_and_list_athletes(client):
    response = client.post("/athletes", json=ATHLETE)
    assert response.status_code == 201
    assert response.json()["name"] == "Anna"

    listing = client.get("/athletes").json()
    assert [a["name"] for a in listing] == ["Anna"]


def test_invalid_sex_is_rejected(client):
    response = client.post("/athletes", json={**ATHLETE, "sex": "X"})
    assert response.status_code == 422  # validation error from Pydantic


def test_unknown_athlete_gives_404(client):
    assert client.get("/athletes/999").status_code == 404
    assert client.get("/athletes/999/stats").status_code == 404
    assert client.get("/athletes/999/activities").status_code == 404


def test_deleting_athlete_deletes_activities(client, db):
    athlete = client.post("/athletes", json=ATHLETE).json()
    add_activity(db, athlete["id"])

    assert client.delete(f"/athletes/{athlete['id']}").status_code == 204

    remaining = db.scalar(select(func.count(models.Activity.id)))
    assert remaining == 0  # the cascade worked


def test_sync_with_unknown_provider_gives_400(client):
    athlete = client.post("/athletes", json=ATHLETE).json()
    response = client.post(f"/athletes/{athlete['id']}/sync?provider=xyz")
    assert response.status_code == 400


def test_sync_with_fake_provider_then_stats(client):
    athlete = client.post("/athletes", json=ATHLETE).json()
    sync = client.post(f"/athletes/{athlete['id']}/sync?mode=all&provider=fake")
    assert sync.status_code == 200
    assert sync.json()["added"] > 0

    stats = client.get(f"/athletes/{athlete['id']}/stats").json()
    assert stats["activity_count"] == sync.json()["added"]


def test_garmin_not_connected_gives_readable_error(client, monkeypatch, tmp_path):
    # IMPORTANT: point the token folder to an empty temporary folder.
    # Otherwise, on YOUR machine, athlete 1 may have real tokens and
    # this test would contact the real Garmin.
    monkeypatch.setattr(garmin, "TOKEN_ROOT", tmp_path)

    athlete = client.post("/athletes", json=ATHLETE).json()
    response = client.post(f"/athletes/{athlete['id']}/sync?provider=garmin")

    assert response.status_code == 502
    assert "not connected" in response.json()["detail"]
