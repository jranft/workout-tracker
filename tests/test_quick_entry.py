from datetime import date

from app import WORKOUT_TYPES
from quick_entry import parse_workout_text

TODAY = date(2026, 11, 30)


def parse(text):
    return parse_workout_text(text, WORKOUT_TYPES, today=TODAY)


def test_full_peleton_example():
    fields, notes = parse(
        "peleton 01:14:27 625 active calories 116 avg hr 123 max hr November 29 "
        "5:15pm - 6:29pm 27.46 miles 60 cadence 213 output 63 resistance"
    )
    assert fields == {
        "workout_type": "Peleton",
        "workout_date": "2026-11-29",
        "start_time": "17:15",
        "end_time": "18:29",
        "duration": "01:14:27",
        "miles": "27.46",
        "active_calories": "625",
        "avg_heart_rate": "116",
        "max_heart_rate": "123",
        "avg_cadence": "60",
        "peleton_output": "213",
        "peleton_resistance": "63",
    }
    assert notes == []


def test_label_before_number_and_aliases():
    fields, _ = parse("Peloton ride yesterday, calories: 400, avg HR 120, max HR: 150, 45 min")
    assert fields["workout_type"] == "Peleton"
    assert fields["workout_date"] == "2026-11-29"
    assert fields["active_calories"] == "400"
    assert fields["avg_heart_rate"] == "120"
    assert fields["max_heart_rate"] == "150"
    assert fields["duration"] == "00:45:00"


def test_most_specific_type_wins():
    assert parse("gym bike blue 30 min")[0]["workout_type"] == "Gym Bike Blue"
    assert parse("treadmill run 3 miles")[0]["workout_type"] == "Treadmill"
    assert parse("walked 2.1 miles")[0]["workout_type"] == "Outdoor Walk"


def test_start_inherits_end_meridiem_unless_that_is_after_end():
    assert parse("run 5:15 - 6:29pm")[0]["start_time"] == "17:15"
    fields, _ = parse("run 11:30 - 12:15pm")
    assert (fields["start_time"], fields["end_time"]) == ("11:30", "12:15")


def test_duration_from_start_and_end_when_missing():
    fields, notes = parse("elliptical 7am-7:45am")
    assert fields["duration"] == "00:45:00"
    assert any("start and end" in n for n in notes)


def test_date_without_year_never_lands_in_future():
    assert parse("run dec 15")[0]["workout_date"] == "2025-12-15"
    assert parse("run 11/29")[0]["workout_date"] == "2026-11-29"


def test_watts_go_to_avg_power_except_for_output_bikes():
    assert parse("elliptical 150 watts")[0]["avg_power"] == "150"
    assert parse("peleton 150 watts")[0]["peleton_output"] == "150"


def test_rowing_and_stairs():
    fields, _ = parse("rowing 5000m 00:22:10")
    assert fields["meters"] == "5000" and fields["duration"] == "00:22:10"
    fields, _ = parse("stair stepper 42 flights 1200 ft elevation")
    assert fields["flights"] == "42" and fields["elevation_gain"] == "1200"


def test_reports_unknowns():
    fields, notes = parse("did a thing 30 widgets")
    assert "workout_type" not in fields
    assert any("workout type" in n for n in notes)
    assert any("widgets" in n for n in notes)
