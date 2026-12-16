from datetime import date

import pytest
from fastapi.testclient import TestClient

from travel_assistant import main, weather

client = TestClient(main.app)

PLACE = weather.Place("Lisbon", "Portugal", 38.72, -9.14)


@pytest.fixture(autouse=True)
def fake_weather(monkeypatch):
    def fake_place(name, **_kwargs):
        if name.strip().lower() == "nowhere":
            raise weather.WeatherError("No place found for 'nowhere'.")
        return PLACE

    def fake_forecast(place, start, days, **_kwargs):
        return [
            weather.DayWeather(
                day=date(start.year, start.month, start.day),
                temp_max=21.0,
                temp_min=13.0,
                rain_chance=10,
                code=2,
            )
            for _ in range(days)
        ]

    monkeypatch.setattr(main.weather, "find_place", fake_place)
    monkeypatch.setattr(main.weather, "forecast", fake_forecast)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_index_page_is_served():
    response = client.get("/")
    assert response.status_code == 200
    assert "Travel Assistant" in response.text


def test_plan_endpoint_returns_days():
    response = client.post(
        "/api/plan",
        json={
            "destination": "Lisbon",
            "start_date": "2026-05-01",
            "days": 2,
            "interests": ["food"],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["place"]["country"] == "Portugal"
    assert len(body["days"]) == 2
    assert body["days"][0]["weather"]["summary"] == "Partly cloudy"


def test_download_returns_markdown_file():
    response = client.post(
        "/api/plan.md",
        json={"destination": "Lisbon", "start_date": "2026-05-01", "days": 1},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/markdown")
    assert "attachment" in response.headers["content-disposition"]
    assert response.text.startswith("# Trip plan: Lisbon")


def test_unknown_place_gives_a_clear_error():
    response = client.post(
        "/api/plan",
        json={"destination": "nowhere", "start_date": "2026-05-01", "days": 1},
    )
    assert response.status_code == 502
    assert "No place found" in response.json()["detail"]


def test_file_name_has_no_accented_letters():
    assert main._file_name("Zurich") == "trip-plan-zurich.md"
    assert main._file_name("Z\u00fcrich") == "trip-plan-zurich.md"
    assert main._file_name("S\u00e3o Paulo") == "trip-plan-sao-paulo.md"
    assert main._file_name("!!!") == "trip-plan-trip.md"


def test_download_header_is_ascii_only():
    response = client.post(
        "/api/plan.md",
        json={"destination": "Z\u00fcrich", "start_date": "2026-05-01", "days": 1},
    )
    assert response.status_code == 200
    header = response.headers["content-disposition"]
    header.encode("ascii")
    assert "trip-plan-lisbon.md" in header


def test_too_many_days_is_rejected():
    response = client.post(
        "/api/plan",
        json={"destination": "Lisbon", "start_date": "2026-05-01", "days": 40},
    )
    assert response.status_code == 422
