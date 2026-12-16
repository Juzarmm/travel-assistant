"""Small client for Open-Meteo. It needs no API key and no account."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from datetime import date, timedelta

import httpx

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT = 10.0
CACHE_SECONDS = 600.0

_CACHE: dict[tuple, tuple[float, dict]] = {}
_CACHE_LOCK = threading.Lock()

_WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Fog",
    51: "Light drizzle",
    53: "Drizzle",
    55: "Heavy drizzle",
    61: "Light rain",
    63: "Rain",
    65: "Heavy rain",
    66: "Freezing rain",
    67: "Freezing rain",
    71: "Light snow",
    73: "Snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Rain showers",
    81: "Rain showers",
    82: "Heavy showers",
    85: "Snow showers",
    86: "Snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with hail",
    99: "Thunderstorm with hail",
}


class WeatherError(Exception):
    """The weather service failed or the place was not found."""


@dataclass(frozen=True)
class Place:
    name: str
    country: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class DayWeather:
    day: date
    temp_max: float
    temp_min: float
    rain_chance: int
    code: int

    @property
    def summary(self) -> str:
        return describe(self.code)

    @property
    def outdoor_ok(self) -> bool:
        """Rain chance below 60% means the plan can stay outside."""
        return self.rain_chance < 60


def describe(code: int) -> str:
    return _WEATHER_CODES.get(int(code), "Unknown")


def clear_cache() -> None:
    """Forget every saved answer. The tests use this."""
    with _CACHE_LOCK:
        _CACHE.clear()


def _request(url: str, params: dict, client: httpx.Client | None) -> dict:
    try:
        if client is None:
            with httpx.Client(timeout=TIMEOUT) as fresh:
                response = fresh.get(url, params=params)
        else:
            response = client.get(url, params=params)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as exc:
        raise WeatherError(f"Weather service failed: {exc}") from exc
    except ValueError as exc:
        raise WeatherError("Weather service sent a bad answer.") from exc


def _get(url: str, params: dict, client: httpx.Client | None) -> dict:
    """Get JSON, and keep the answer for 10 minutes.

    A client object means the caller controls the transport, so no cache is used.
    """
    if client is not None:
        return _request(url, params, client)

    key = (url, tuple(sorted(params.items())))
    now = time.monotonic()
    with _CACHE_LOCK:
        saved = _CACHE.get(key)
        if saved is not None and saved[0] > now:
            return saved[1]

    data = _request(url, params, None)
    with _CACHE_LOCK:
        _CACHE[key] = (now + CACHE_SECONDS, data)
    return data


def find_place(name: str, *, client: httpx.Client | None = None) -> Place:
    query = name.strip()
    if not query:
        raise WeatherError("Enter a place name.")
    data = _get(
        GEOCODE_URL,
        {"name": query, "count": 1, "language": "en", "format": "json"},
        client,
    )
    results = data.get("results") or []
    if not results:
        raise WeatherError(f"No place found for {query!r}.")
    first = results[0]
    return Place(
        name=str(first.get("name", query)),
        country=str(first.get("country", "")),
        latitude=float(first["latitude"]),
        longitude=float(first["longitude"]),
    )


def forecast(
    place: Place,
    start: date,
    days: int,
    *,
    client: httpx.Client | None = None,
) -> list[DayWeather]:
    if days < 1:
        raise ValueError("Ask for at least one day.")
    end = start + timedelta(days=days - 1)
    data = _get(
        FORECAST_URL,
        {
            "latitude": place.latitude,
            "longitude": place.longitude,
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,"
            "precipitation_probability_max",
            "timezone": "auto",
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        },
        client,
    )
    daily = data.get("daily") or {}
    times = daily.get("time") or []
    if len(times) < days:
        raise WeatherError("The forecast does not cover these dates. Try dates closer to today.")
    result = []
    for index in range(days):
        result.append(
            DayWeather(
                day=start + timedelta(days=index),
                temp_max=float(daily["temperature_2m_max"][index]),
                temp_min=float(daily["temperature_2m_min"][index]),
                rain_chance=int(daily["precipitation_probability_max"][index] or 0),
                code=int(daily["weather_code"][index]),
            )
        )
    return result
