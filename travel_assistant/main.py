"""FastAPI app: a small chat page and a JSON/plan API."""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import planner, render, weather

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"

app = FastAPI(
    title="Travel Assistant",
    version="1.0.0",
    description=(
        "Give a place, a start date, a number of days and some interests. "
        "The app gets the weather from Open-Meteo and builds a day plan."
    ),
)


app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


class PlanRequest(BaseModel):
    destination: str = Field(min_length=1, max_length=80)
    start_date: date
    days: int = Field(default=3, ge=1, le=14)
    interests: list[str] = Field(default_factory=list)


def _file_name(place_name: str) -> str:
    """Make a plain ASCII file name, so any place name is safe in a header."""
    plain = unicodedata.normalize("NFKD", place_name).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")
    return f"trip-plan-{slug or 'trip'}.md"


def _build(request: PlanRequest) -> planner.Plan:
    try:
        place = weather.find_place(request.destination)
        forecast = weather.forecast(place, request.start_date, request.days)
    except weather.WeatherError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return planner.build_plan(place, request.start_date, request.days, request.interests, forecast)


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/plan")
def create_plan(request: PlanRequest) -> dict:
    return render.to_dict(_build(request))


@app.post("/api/plan.md")
def download_plan(request: PlanRequest) -> Response:
    plan = _build(request)
    name = _file_name(plan.place.name)
    return Response(
        content=render.to_markdown(plan),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )
