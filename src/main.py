"""Entrypoint for checking the nearest Saturday schedule and notifying Telegram."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from src.config import load_config
from src.diff import (
    ScheduleEntry,
    diff_schedules,
    filter_entries_for_date,
    format_diff_message,
    format_schedule_message,
    nearest_saturday,
)
from src.portal import PortalClient
from src.telegram import send_telegram_message


@dataclass(frozen=True)
class ScheduleState:
    target_date: str
    entries: list[ScheduleEntry]


def load_state(state_path: Path) -> ScheduleState | None:
    """Load the previously saved Saturday schedule snapshot, or None if missing."""
    if not state_path.exists():
        return None
    raw = json.loads(state_path.read_text(encoding="utf-8"))
    return ScheduleState(
        target_date=str(raw["target_date"]),
        entries=[ScheduleEntry.from_dict(item) for item in raw.get("entries", [])],
    )


def save_state(state_path: Path, target_date: str, entries: list[ScheduleEntry]) -> None:
    """Persist the target Saturday's schedule snapshot to disk."""
    state_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "target_date": target_date,
        "entries": [entry.to_dict() for entry in entries],
    }
    state_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def run() -> None:
    config = load_config()
    state_path = Path(config.state_file)
    override = os.getenv("TODAY_OVERRIDE", "").strip()
    today_date = date.fromisoformat(override) if override else None
    target_sat = nearest_saturday(today=today_date, timezone=config.timezone)
    target_iso = target_sat.isoformat()

    client = PortalClient(
        base_url=config.portal_base_url,
        username=config.portal_username,
        password=config.portal_password,
    )
    client.login()
    all_entries = client.fetch_schedule(target_date=target_sat)
    current_entries = filter_entries_for_date(all_entries, target_sat)

    previous_state = load_state(state_path)
    if previous_state is None or previous_state.target_date != target_iso:
        save_state(state_path, target_iso, current_entries)
        print(
            f"Initialized baseline for Saturday {target_iso} "
            f"with {len(current_entries)} classes."
        )
        if config.notify_on_first_run:
            send_telegram_message(
                config.telegram_bot_token,
                config.telegram_chat_id,
                format_schedule_message(current_entries, target_sat),
            )
        return

    diff = diff_schedules(previous_state.entries, current_entries)
    if not diff.has_changes:
        print(f"No schedule changes for Saturday {target_iso}.")
        return

    message = format_diff_message(
        diff,
        target_date=target_sat,
        current_entries=current_entries,
    )
    send_telegram_message(config.telegram_bot_token, config.telegram_chat_id, message)
    save_state(state_path, target_iso, current_entries)
    print(
        f"Sent schedule update for {target_iso}: "
        f"+{len(diff.added)} -{len(diff.removed)} ~{len(diff.modified)}"
    )


if __name__ == "__main__":
    run()
