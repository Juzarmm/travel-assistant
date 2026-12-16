from datetime import date

import pytest

from travel_assistant import planner, render
from travel_assistant.weather import DayWeather, Place

PLACE = Place("Lisbon", "Portugal", 38.72, -9.14)
START = date(2026, 5, 1)


def day(number, rain=10, code=2):
    return DayWeather(
        day=date(2026, 5, number),
        temp_max=21.0,
        temp_min=13.0,
        rain_chance=rain,
        code=code,
    )


def test_plan_has_three_slots_for_each_day():
    plan = planner.build_plan(PLACE, START, 3, ["food"], [day(1), day(2), day(3)])
    assert len(plan.days) == 3
    for planned in plan.days:
        assert [slot.name for slot in planned.slots] == list(planner.SLOTS)


def test_rainy_day_keeps_the_plan_indoors():
    plan = planner.build_plan(PLACE, START, 1, [], [day(1, rain=90, code=61)])
    assert all(slot.activity.indoor for slot in plan.days[0].slots)


def test_dry_day_can_use_outdoor_activities():
    plan = planner.build_plan(PLACE, START, 1, ["nature"], [day(1, rain=0)])
    assert any(not slot.activity.indoor for slot in plan.days[0].slots)


def test_one_day_does_not_repeat_an_activity():
    plan = planner.build_plan(PLACE, START, 1, ["food", "history"], [day(1, rain=95, code=61)])
    titles = [slot.activity.title for slot in plan.days[0].slots]
    assert len(set(titles)) == 3


def test_a_dry_day_does_not_repeat_an_activity():
    plan = planner.build_plan(PLACE, START, 1, [], [day(1, rain=0)])
    titles = [slot.activity.title for slot in plan.days[0].slots]
    assert len(set(titles)) == 3


def test_two_days_do_not_repeat_an_activity_when_the_list_is_long_enough():
    plan = planner.build_plan(PLACE, START, 2, [], [day(1, rain=0), day(2, rain=0)])
    titles = [slot.activity.title for planned in plan.days for slot in planned.slots]
    assert len(set(titles)) == 6


def test_rainy_two_days_keep_each_day_distinct():
    plan = planner.build_plan(
        PLACE, START, 2, ["food", "history"], [day(1, rain=90), day(2, rain=90)]
    )
    for planned in plan.days:
        titles = [slot.activity.title for slot in planned.slots]
        assert len(set(titles)) == 3


def test_a_rainy_three_day_trip_uses_nine_different_places():
    plan = planner.build_plan(PLACE, START, 3, [], [day(1, rain=90), day(2, rain=90), day(3, rain=90)])
    titles = [slot.activity.title for planned in plan.days for slot in planned.slots]
    assert len(set(titles)) == 9


def test_only_chosen_interests_are_used():
    plan = planner.build_plan(PLACE, START, 2, ["history", "art"], [day(1), day(2)])
    categories = {slot.activity.category for planned in plan.days for slot in planned.slots}
    assert categories <= {"history", "art"}
    assert plan.interests == ("history", "art")


def test_unknown_interests_fall_back_to_everything():
    plan = planner.build_plan(PLACE, START, 1, ["golf"], [day(1)])
    assert plan.interests == planner.INTERESTS


def test_short_forecast_is_rejected():
    with pytest.raises(ValueError, match="shorter"):
        planner.build_plan(PLACE, START, 3, [], [day(1)])


def test_markdown_has_a_heading_for_each_day():
    plan = planner.build_plan(PLACE, START, 2, ["food"], [day(1), day(2)])
    text = render.to_markdown(plan)
    assert text.startswith("# Trip plan: Lisbon, Portugal")
    assert "## Day 1" in text
    assert "## Day 2" in text
    assert "rain chance 10%" in text


def test_dict_export_has_the_expected_shape():
    plan = planner.build_plan(PLACE, START, 1, ["food"], [day(1)])
    data = render.to_dict(plan)
    assert data["place"]["name"] == "Lisbon"
    assert data["days"][0]["date"] == "2026-05-01"
    assert len(data["days"][0]["slots"]) == 3
