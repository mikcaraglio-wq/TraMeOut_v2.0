"""Tests of the HTTP API, as the frontend would use it."""
from sqlalchemy import func, select

from app import models
from app.providers import garmin
from app.services import download
from tests.helpers import add_activity

ATHLETE = {"name": "Anna", "sex": "F", "birth_date": "1995-04-12"}


def first_activity_id(client, athlete_id):
    return client.get(f"/athletes/{athlete_id}/activities").json()[0]["id"]


def test_create_and_list_athletes(client):
    response = client.post("/athletes", json=ATHLETE)
    assert response.status_code == 201
    assert response.json()["name"] == "Anna"

    listing = client.get("/athletes").json()
    assert [a["name"] for a in listing] == ["Anna"]


def test_update_athlete(client):
    athlete = client.post("/athletes", json=ATHLETE).json()
    response = client.put(f"/athletes/{athlete['id']}", json={**ATHLETE, "name": "Anna B."})
    assert response.status_code == 200
    assert client.get(f"/athletes/{athlete['id']}").json()["name"] == "Anna B."


def test_invalid_sex_is_rejected(client):
    response = client.post("/athletes", json={**ATHLETE, "sex": "X"})
    assert response.status_code == 422  # validation error from Pydantic


def test_unknown_athlete_gives_404(client):
    assert client.get("/athletes/999").status_code == 404
    assert client.get("/athletes/999/activities").status_code == 404
    assert client.get("/athletes/999/sync/status").status_code == 404


def test_athlete_heart_rates_must_be_plausible(client):
    assert client.post("/athletes", json={**ATHLETE, "max_hr": 300}).status_code == 422
    assert client.post("/athletes", json={**ATHLETE, "max_hr": 0}).status_code == 422
    assert client.post("/athletes", json={**ATHLETE, "max_hr": 190}).status_code == 201


def test_unknown_activity_gives_404(client):
    assert client.get("/activities/999").status_code == 404
    assert client.get("/activities/999/details").status_code == 404


def test_deleting_athlete_deletes_activities(client, db):
    athlete = client.post("/athletes", json=ATHLETE).json()
    add_activity(db, athlete["id"])

    assert client.delete(f"/athletes/{athlete['id']}").status_code == 204

    assert db.scalar(select(func.count(models.Activity.id))) == 0  # the cascade worked


def test_sync_with_unknown_provider_gives_400(client):
    athlete = client.post("/athletes", json=ATHLETE).json()
    response = client.post(f"/athletes/{athlete['id']}/sync?provider=xyz")
    assert response.status_code == 400


def test_sync_of_unknown_athlete_gives_404(client):
    assert client.post("/athletes/999/sync?provider=fake").status_code == 404


def test_second_sync_while_one_is_running_gives_409(client):
    athlete = client.post("/athletes", json=ATHLETE).json()
    download.begin(athlete["id"])  # as if a download were in progress

    response = client.post(f"/athletes/{athlete['id']}/sync?provider=fake")

    assert response.status_code == 409


def test_sync_with_fake_provider_then_activities(client):
    athlete = client.post("/athletes", json=ATHLETE).json()
    response = client.post(f"/athletes/{athlete['id']}/sync?mode=all&provider=fake")
    assert response.status_code == 202  # accepted: the work runs in background

    # TestClient finishes background tasks before returning, so the
    # status is already final.
    status = client.get(f"/athletes/{athlete['id']}/sync/status").json()
    assert status["state"] == "done"
    assert status["added"] > 0
    assert status["done"] == status["total"] == status["added"]  # all recordings too

    activities = client.get(f"/athletes/{athlete['id']}/activities").json()
    assert len(activities) == status["added"]


def test_get_one_activity(client):
    athlete = client.post("/athletes", json=ATHLETE).json()
    client.post(f"/athletes/{athlete['id']}/sync?mode=all&provider=fake")

    response = client.get(f"/activities/{first_activity_id(client, athlete['id'])}")

    assert response.status_code == 200
    activity = response.json()
    assert activity["athlete_id"] == athlete["id"]
    assert activity["source"] == "fake"
    assert activity["sport_category"] in {"running", "cycling", "other"}


def test_garmin_not_connected_is_reported_in_the_status(client, monkeypatch, tmp_path):
    # Point the token folder to an empty temporary folder. Otherwise, on
    # YOUR machine, athlete 1 has real tokens and this test would contact
    # the real Garmin.
    monkeypatch.setattr(garmin, "TOKEN_ROOT", tmp_path)

    athlete = client.post("/athletes", json=ATHLETE).json()
    assert client.post(f"/athletes/{athlete['id']}/sync?provider=garmin").status_code == 202

    # The failure happens in the background, so it shows up in the STATUS.
    status = client.get(f"/athletes/{athlete['id']}/sync/status").json()
    assert status["state"] == "failed"
    assert "not connected" in status["message"]


def test_details_of_activity_without_provider_gives_404(client, db):
    athlete = client.post("/athletes", json=ATHLETE).json()
    add_activity(db, athlete["id"])  # source="test": no provider to ask

    activity_id = first_activity_id(client, athlete["id"])
    assert client.get(f"/activities/{activity_id}/details").status_code == 404


def test_details_with_fake_provider(client):
    athlete = client.post("/athletes", json=ATHLETE).json()
    client.post(f"/athletes/{athlete['id']}/sync?mode=all&provider=fake")

    response = client.get(f"/activities/{first_activity_id(client, athlete['id'])}/details")

    assert response.status_code == 200
    assert set(response.json()) == {
        "time_s", "heart_rate", "speed_ms", "altitude_m", "distance_m",
        "latitude", "longitude", "cadence", "power", "respiration_rate", "vertical_speed",
    }

def test_summary_endpoint_returns_the_stored_record(client):
    athlete = client.post("/athletes", json=ATHLETE).json()
    client.post(f"/athletes/{athlete['id']}/sync?mode=all&provider=fake")

    response = client.get(f"/activities/{first_activity_id(client, athlete['id'])}/summary")

    assert response.status_code == 200
    assert "maxHR" in response.json()


def test_summary_of_an_activity_without_one_gives_404(client, db):
    athlete = client.post("/athletes", json=ATHLETE).json()
    add_activity(db, athlete["id"])  # created by hand: no summary stored

    response = client.get(f"/activities/{first_activity_id(client, athlete['id'])}/summary")

    assert response.status_code == 404
