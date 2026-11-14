"""Unit tests for schedule diffing, Saturday selection, and message formatting."""

from datetime import date

from src.diff import (
    ScheduleEntry,
    diff_schedules,
    filter_entries_for_date,
    format_diff_message,
    format_schedule_message,
    nearest_saturday,
)


def test_diff_no_changes() -> None:
    items = [
        ScheduleEntry(id="1", date="2026-11-16", time="09:00", subject="Math", room="101"),
    ]
    diff = diff_schedules(items, items)
    assert not diff.has_changes


def test_diff_added_removed_and_modified() -> None:
    old = [
        ScheduleEntry(id="1", date="2026-11-16", time="09:00", subject="Math", room="101"),
        ScheduleEntry(id="2", date="2026-11-16", time="11:00", subject="Physics", room="202"),
    ]
    new = [
        ScheduleEntry(id="1", date="2026-11-16", time="09:00", subject="Math", room="305"),
        ScheduleEntry(id="3", date="2026-11-17", time="10:00", subject="CS <101>", room="Lab A"),
    ]

    diff = diff_schedules(old, new)
    assert diff.has_changes
    assert [e.id for e in diff.added] == ["3"]
    assert [e.id for e in diff.removed] == ["2"]
    assert len(diff.modified) == 1
    assert diff.modified[0].changes[0].field == "room"
    assert diff.modified[0].changes[0].old == "101"
    assert diff.modified[0].changes[0].new == "305"

    msg = format_diff_message(diff, target_date=date(2026, 11, 14), current_entries=new)
    assert "Schedule Update for Saturday (2026-11-14)" in msg
    assert "CS &lt;101&gt;" in msg
    assert "101 -> 305" in msg
    assert "Physics" in msg
    assert "Current classes:" in msg
    assert "<code>09:00</code>" in msg

    full_msg = format_schedule_message(new, date(2026, 11, 14))
    assert "Schedule for Saturday (2026-11-14)" in full_msg
    assert "Math" in full_msg


def test_nearest_saturday() -> None:
    # Saturday -> same day
    assert nearest_saturday(date(2026, 11, 14)) == date(2026, 11, 14)
    # Sunday -> next Saturday (+6 days)
    assert nearest_saturday(date(2026, 11, 15)) == date(2026, 11, 21)
    # Wednesday -> upcoming Saturday (+3 days)
    assert nearest_saturday(date(2026, 11, 18)) == date(2026, 11, 21)


def test_filter_entries_for_date() -> None:
    target = date(2026, 11, 21)
    entries = [
        ScheduleEntry(id="1", date="2026-11-21", time="09:00", subject="Math"),
        ScheduleEntry(id="2", date="21.11.2026", time="11:00", subject="Physics"),
        ScheduleEntry(id="3", date="2026-11-22", time="10:00", subject="Other"),
    ]
    filtered = filter_entries_for_date(entries, target)
    assert [e.id for e in filtered] == ["1", "2"]
