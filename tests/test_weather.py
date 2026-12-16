from datetime import date

import httpx
import pytest

from travel_assistant import weather


def make_client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_find_place_returns_first_result():
    def handler(request):
        assert request.url.host == "geocoding-api.open-meteo.com"
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "name": "Lisbon",
                        "country": "Portugal",
                        "latitude": 38.72,
                        "longitude": -9.14,
                    }
                ]
            },
        )

    place = weather.find_place("Lisbon", client=make_client(handler))
    assert place.name == "Lisbon"
    assert place.country == "Portugal"
    assert place.latitude == pytest.approx(38.72)


def test_find_place_raises_when_nothing_found():
    client = make_client(lambda request: httpx.Response(200, json={"results": []}))
    with pytest.raises(weather.WeatherError, match="No place found"):
        weather.find_place("Atlantis", client=client)


def test_find_place_rejects_blank_name():
    with pytest.raises(weather.WeatherError, match="Enter a place"):
        weather.find_place("   ")


def test_forecast_parses_days():
    def handler(request):
        assert request.url.host == "api.open-meteo.com"
        return httpx.Response(
            200,
            json={
                "daily": {
                    "time": ["2026-05-01", "2026-05-02"],
                    "weather_code": [2, 61],
                    "temperature_2m_max": [21.4, 18.0],
                    "temperature_2m_min": [13.6, 12.0],
                    "precipitation_probability_max": [10, 75],
                }
            },
        )

    place = weather.Place("Lisbon", "Portugal", 38.72, -9.14)
    days = weather.forecast(place, date(2026, 5, 1), 2, client=make_client(handler))
    assert len(days) == 2
    assert days[0].summary == "Partly cloudy"
    assert days[0].outdoor_ok is True
    assert days[1].rain_chance == 75
    assert days[1].outdoor_ok is False


def test_forecast_raises_when_dates_are_far_away():
    client = make_client(
        lambda request: httpx.Response(
            200,
            json={
                "daily": {
                    "time": [],
                    "weather_code": [],
                    "temperature_2m_max": [],
                    "temperature_2m_min": [],
                    "precipitation_probability_max": [],
                }
            },
        )
    )
    place = weather.Place("Lisbon", "Portugal", 38.72, -9.14)
    with pytest.raises(weather.WeatherError, match="does not cover"):
        weather.forecast(place, date(2026, 5, 1), 3, client=client)


def test_repeated_calls_use_the_cache(monkeypatch):
    calls = []

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "results": [
                    {"name": "Lisbon", "country": "Portugal", "latitude": 38.72, "longitude": -9.14}
                ]
            }

    class FakeClient:
        def __init__(self, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def get(self, url, params=None):
            calls.append(url)
            return FakeResponse()

    monkeypatch.setattr(weather.httpx, "Client", FakeClient)
    weather.clear_cache()
    weather.find_place("Lisbon")
    weather.find_place("Lisbon")
    assert len(calls) == 1


def test_a_client_call_skips_the_cache(monkeypatch):
    calls = []

    def handler(request):
        calls.append(str(request.url))
        return httpx.Response(200, json={"results": []})

    client = make_client(handler)
    for _ in range(2):
        with pytest.raises(weather.WeatherError):
            weather.find_place("Nowhere", client=client)
    assert len(calls) == 2


def test_http_failure_becomes_weather_error():
    client = make_client(lambda request: httpx.Response(503))
    with pytest.raises(weather.WeatherError, match="Weather service failed"):
        weather.find_place("Lisbon", client=client)
