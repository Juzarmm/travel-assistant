"""Export a plan as JSON or as a Markdown file the user can keep."""

from __future__ import annotations

from .planner import Plan


def to_dict(plan: Plan) -> dict:
    return {
        "place": {
            "name": plan.place.name,
            "country": plan.place.country,
            "latitude": plan.place.latitude,
            "longitude": plan.place.longitude,
        },
        "interests": list(plan.interests),
        "days": [
            {
                "date": day.day.isoformat(),
                "weather": {
                    "summary": day.weather.summary,
                    "temp_max": day.weather.temp_max,
                    "temp_min": day.weather.temp_min,
                    "rain_chance": day.weather.rain_chance,
                },
                "slots": [
                    {
                        "slot": slot.name,
                        "title": slot.activity.title,
                        "category": slot.activity.category,
                        "indoor": slot.activity.indoor,
                    }
                    for slot in day.slots
                ],
            }
            for day in plan.days
        ],
    }


def to_markdown(plan: Plan) -> str:
    place = plan.place.name
    if plan.place.country:
        place = f"{place}, {plan.place.country}"
    first = plan.days[0].day
    last = plan.days[-1].day
    lines = [
        f"# Trip plan: {place}",
        "",
        f"{len(plan.days)} days, {first.isoformat()} to {last.isoformat()}",
        f"Interests: {', '.join(plan.interests)}",
        "",
        "Weather comes from Open-Meteo. Times are local.",
        "",
    ]
    for number, day in enumerate(plan.days, start=1):
        weather = day.weather
        lines.append(f"## Day {number} - {day.day.strftime('%a %d %b %Y')}")
        lines.append(
            f"Weather: {weather.summary}, {weather.temp_min:.0f} to {weather.temp_max:.0f} C, "
            f"rain chance {weather.rain_chance}%"
        )
        for slot in day.slots:
            where = "indoors" if slot.activity.indoor else "outdoors"
            lines.append(f"- **{slot.name}:** {slot.activity.title} ({where})")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
