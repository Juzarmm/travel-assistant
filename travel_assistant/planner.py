"""Turn a place, some dates and a forecast into a simple day plan."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .weather import DayWeather, Place

INTERESTS = ("food", "history", "nature", "shopping", "art")
SLOTS = ("Morning", "Afternoon", "Evening")


@dataclass(frozen=True)
class Activity:
    title: str
    category: str
    indoor: bool


@dataclass(frozen=True)
class Slot:
    name: str
    activity: Activity


@dataclass(frozen=True)
class DayPlan:
    day: date
    weather: DayWeather
    slots: tuple[Slot, ...]


@dataclass(frozen=True)
class Plan:
    place: Place
    interests: tuple[str, ...]
    days: tuple[DayPlan, ...]


CATALOGUE = (
    Activity("Walk the old town", "history", False),
    Activity("Visit the city museum", "history", True),
    Activity("Eat at the local market", "food", False),
    Activity("Take a cooking class", "food", True),
    Activity("Join a street food walk", "food", False),
    Activity("Spend time in a city park", "nature", False),
    Activity("Walk in the botanical garden", "nature", False),
    Activity("Ride to a viewpoint", "nature", False),
    Activity("Shop on the main street", "shopping", False),
    Activity("Browse the mall", "shopping", True),
    Activity("See the art gallery", "art", True),
    Activity("Take a photo walk", "art", False),
    Activity("Visit the aquarium", "nature", True),
    Activity("Rent a bike along the river", "nature", False),
    Activity("Try a dessert workshop", "food", True),
    Activity("Visit a history exhibition", "history", True),
    Activity("See a photography exhibition", "art", True),
    Activity("Shop at a covered souk", "shopping", True),
)


def _clean_interests(interests: list[str] | tuple[str, ...] | None) -> tuple[str, ...]:
    wanted = [item.strip().lower() for item in (interests or []) if item and item.strip()]
    kept = [item for item in dict.fromkeys(wanted) if item in INTERESTS]
    return tuple(kept) if kept else INTERESTS


def _pool(interests: tuple[str, ...]) -> list[Activity]:
    chosen = [activity for activity in CATALOGUE if activity.category in interests]
    return chosen or list(CATALOGUE)


def _pick(
    candidates: list[Activity],
    prefer_indoor: bool,
    step: int,
    used_today: set[str],
    used_trip: set[str],
) -> Activity:
    """Choose an activity. Do not repeat one already used this day or this trip."""
    allowed = [item for item in candidates if item.indoor] if prefer_indoor else list(candidates)
    if prefer_indoor and not allowed:
        allowed = [item for item in CATALOGUE if item.indoor]

    for blocked in (used_trip, used_today):
        options = [item for item in allowed if item.title not in blocked]
        if options:
            return options[step % len(options)]

    if prefer_indoor:
        # The chosen interests have no free indoor place, so borrow one.
        borrowed = [
            item
            for item in CATALOGUE
            if item.indoor and item.title not in used_today and item.title not in used_trip
        ]
        if borrowed:
            return borrowed[step % len(borrowed)]

    return allowed[step % len(allowed)]


def build_plan(
    place: Place,
    start: date,
    days: int,
    interests: list[str] | tuple[str, ...] | None,
    days_weather: list[DayWeather],
) -> Plan:
    if days < 1:
        raise ValueError("Ask for at least one day.")
    if len(days_weather) < days:
        raise ValueError("The forecast is shorter than the trip.")

    kept = _clean_interests(interests)
    pool = _pool(kept)
    plan_days = []
    used_trip: set[str] = set()
    for index in range(days):
        weather = days_weather[index]
        prefer_indoor = not weather.outdoor_ok
        slots = []
        used_today: set[str] = set()
        for slot_index, slot_name in enumerate(SLOTS):
            step = index * len(SLOTS) + slot_index
            activity = _pick(pool, prefer_indoor, step, used_today, used_trip)
            used_today.add(activity.title)
            used_trip.add(activity.title)
            slots.append(Slot(slot_name, activity))
        plan_days.append(DayPlan(weather.day, weather, tuple(slots)))

    return Plan(place=place, interests=kept, days=tuple(plan_days))
