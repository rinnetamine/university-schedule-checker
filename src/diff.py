"""Schedule normalization, diffing, and Telegram message formatting."""

from __future__ import annotations

import html
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class ScheduleEntry:
    """Normalized representation of a single class/event in the schedule."""

    id: str
    date: str
    time: str
    subject: str
    room: str = ""
    teacher: str = ""
    notes: str = ""

    def to_dict(self) -> dict[str, str]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScheduleEntry:
        return cls(
            id=str(data["id"]),
            date=str(data.get("date", "")),
            time=str(data.get("time", "")),
            subject=str(data.get("subject", "")),
            room=str(data.get("room", "")),
            teacher=str(data.get("teacher", "")),
            notes=str(data.get("notes", "")),
        )


@dataclass(frozen=True)
class FieldChange:
    field: str
    old: str
    new: str


@dataclass(frozen=True)
class ModifiedEntry:
    old: ScheduleEntry
    new: ScheduleEntry
    changes: list[FieldChange]


@dataclass(frozen=True)
class ScheduleDiff:
    added: list[ScheduleEntry]
    removed: list[ScheduleEntry]
    modified: list[ModifiedEntry]

    @property
    def has_changes(self) -> bool:
        return bool(self.added or self.removed or self.modified)


_COMPARE_FIELDS = ("date", "time", "subject", "room", "teacher", "notes")


def nearest_saturday(today: date | None = None, timezone: str = "Europe/Riga") -> date:
    """Return today if it is Saturday, otherwise the upcoming Saturday."""
    if today is None:
        today = datetime.now(ZoneInfo(timezone)).date()
    # Monday=0 ... Saturday=5, Sunday=6
    days_ahead = (5 - today.weekday()) % 7
    return today + timedelta(days=days_ahead)


def filter_entries_for_date(
    entries: list[ScheduleEntry],
    target_date: date,
) -> list[ScheduleEntry]:
    """Keep only schedule entries whose date matches target_date (YYYY-MM-DD)."""
    iso = target_date.isoformat()
    dmy = target_date.strftime("%d.%m.%Y")
    return [e for e in entries if e.date in {iso, dmy}]


def diff_schedules(
    old_entries: list[ScheduleEntry],
    new_entries: list[ScheduleEntry],
) -> ScheduleDiff:
    """Compare two schedule snapshots and return added, removed, and modified entries."""
    old_by_id = {entry.id: entry for entry in old_entries}
    new_by_id = {entry.id: entry for entry in new_entries}

    added = [new_by_id[eid] for eid in sorted(new_by_id.keys() - old_by_id.keys())]
    removed = [old_by_id[eid] for eid in sorted(old_by_id.keys() - new_by_id.keys())]

    modified: list[ModifiedEntry] = []
    for eid in sorted(old_by_id.keys() & new_by_id.keys()):
        old_item = old_by_id[eid]
        new_item = new_by_id[eid]
        changes = [
            FieldChange(field=f, old=getattr(old_item, f), new=getattr(new_item, f))
            for f in _COMPARE_FIELDS
            if getattr(old_item, f) != getattr(new_item, f)
        ]
        if changes:
            modified.append(ModifiedEntry(old=old_item, new=new_item, changes=changes))

    return ScheduleDiff(added=added, removed=removed, modified=modified)


def _format_entry_summary(entry: ScheduleEntry) -> str:
    parts = [f"<b>{html.escape(entry.subject)}</b>"]
    when = " ".join(p for p in (entry.date, entry.time) if p)
    if when:
        parts.append(html.escape(when))
    if entry.room:
        parts.append(f"Room: {html.escape(entry.room)}")
    if entry.teacher:
        parts.append(f"Teacher: {html.escape(entry.teacher)}")
    if entry.notes:
        parts.append(f"Notes: {html.escape(entry.notes)}")
    return " | ".join(parts)


def format_schedule_lines(entries: list[ScheduleEntry]) -> list[str]:
    """Format a list of Saturday classes sorted by time."""
    if not entries:
        return ["<i>No classes scheduled.</i>"]

    lines: list[str] = []
    for entry in sorted(entries, key=lambda e: (e.time, e.subject)):
        detail = f" ({html.escape(entry.room)})" if entry.room else ""
        if entry.notes:
            detail += f" [{html.escape(entry.notes)}]"
        time_part = f"<code>{html.escape(entry.time)}</code> " if entry.time else ""
        lines.append(f"• {time_part}<b>{html.escape(entry.subject)}</b>{detail}")
    return lines


def format_schedule_message(entries: list[ScheduleEntry], target_date: date) -> str:
    """Format the full class list for a Saturday."""
    lines = [f"<b>Schedule for Saturday ({target_date.isoformat()})</b>"]
    lines.extend(format_schedule_lines(entries))
    return "\n".join(lines)


def format_diff_message(
    diff: ScheduleDiff,
    target_date: date | None = None,
    current_entries: list[ScheduleEntry] | None = None,
) -> str:
    """Format a ScheduleDiff (and optional full updated schedule) into Telegram HTML."""
    header = "<b>Schedule Update Detected</b>"
    if target_date is not None:
        header = f"<b>Schedule Update for Saturday ({target_date.isoformat()})</b>"
    lines: list[str] = [header]

    if diff.added:
        lines.append("\n<b>Added:</b>")
        for entry in diff.added:
            lines.append(f"+ {_format_entry_summary(entry)}")

    if diff.removed:
        lines.append("\n<b>Removed:</b>")
        for entry in diff.removed:
            lines.append(f"- {_format_entry_summary(entry)}")

    if diff.modified:
        lines.append("\n<b>Changed:</b>")
        for mod in diff.modified:
            header = f"~ <b>{html.escape(mod.new.subject)}</b> ({html.escape(mod.new.date)})"
            lines.append(header)
            for ch in mod.changes:
                old_val = html.escape(ch.old) or "<i>empty</i>"
                new_val = html.escape(ch.new) or "<i>empty</i>"
                lines.append(f"  {html.escape(ch.field)}: {old_val} -> {new_val}")

    if current_entries is not None:
        lines.append("\n<b>Current classes:</b>")
        lines.extend(format_schedule_lines(current_entries))

    return "\n".join(lines)
