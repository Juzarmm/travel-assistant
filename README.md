# Travel Assistant

A small web app that builds a day-by-day trip plan. You give a place, a start
date, a number of days and your interests. The app gets the weather forecast
and fills each day with morning, afternoon and evening activities. If rain is
likely, it picks indoor activities. You can download the plan as a Markdown file.

Live weather data comes from [Open-Meteo](https://open-meteo.com/). It needs no
API key.

## What it does

- Finds any city by name (Open-Meteo geocoding).
- Reads a daily forecast: temperature, rain chance and a short description.
- Builds a plan with three activities per day from the interests you pick.
- Swaps outdoor activities for indoor ones on days with a high rain chance.
- Exports the plan as `.md` so you can keep or print it.
- Keeps each answer for 10 minutes, so a second look at the same plan is fast.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn travel_assistant.main:app --reload
```

Open http://127.0.0.1:8000.

## Test it

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The checks run on every push (`.github/workflows/ci.yml`). Tests use a fake
weather service, so they need no network.

## API

`POST /api/plan`

```json
{"destination": "Lisbon", "start_date": "2026-05-01", "days": 3, "interests": ["food", "history"]}
```

`POST /api/plan.md` takes the same body and returns the plan as a file.

## What I would add next

- A country picker, for names that exist in more than one country.
- More activities, and a walk time between them.
- A small map of each day.

## Limits

- The forecast covers about 16 days. Dates further away return a clear error.
- This version does not track flights. Flight data needs a paid key, so the
  plan uses only weather.
- Activities come from a small built-in list. They are ideas, not bookings.

## Structure

```
travel_assistant/
  weather.py   Open-Meteo client (geocoding + forecast)
  planner.py   plan builder: interests, rain rules, slots
  render.py    JSON and Markdown export
  main.py      FastAPI app and routes
web/           chat page (HTML, CSS, vanilla JS)
tests/         planner, weather and API tests
```
