"""Student portal client for logging in and fetching the schedule from my.tsi.lv."""

from __future__ import annotations

import hashlib
import os
import re
from datetime import date
from pathlib import Path
import requests
from bs4 import BeautifulSoup, Tag

from src.diff import ScheduleEntry


class PortalLoginError(RuntimeError):
    """Raised when logging into the student portal fails."""


_SUBJECT_ROOM_RE = re.compile(r"^(?P<subject>.+?)\s*\((?P<detail>[^()]+)\)\s*$")


class PortalClient:
    """HTTP session client for https://my.tsi.lv."""

    LOGIN_PATH = "/login"
    SCHEDULE_PATH = "/schedule"

    def __init__(self, base_url: str, username: str, password: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                )
            }
        )

    def login(self) -> None:
        """Log into my.tsi.lv using form credentials."""
        login_url = f"{self.base_url}{self.LOGIN_PATH}"
        resp = self.session.get(login_url, timeout=20)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")
        payload: dict[str, str] = {
            "username": self.username,
            "password": self.password,
        }

        csrf_input = soup.find("input", {"name": "csrf_token"})
        if csrf_input and csrf_input.get("value"):
            payload["csrf_token"] = str(csrf_input["value"])

        post_resp = self.session.post(
            login_url,
            data=payload,
            timeout=20,
            allow_redirects=True,
        )
        post_resp.raise_for_status()

        post_soup = BeautifulSoup(post_resp.text, "html.parser")
        error_el = post_soup.select_one("p.error")
        error_text = error_el.get_text(strip=True) if error_el else ""
        if error_text or "/login" in post_resp.url:
            raise PortalLoginError(
                error_text or "Portal login failed (still on /login page)."
            )

    def fetch_schedule(self, target_date: date | None = None) -> list[ScheduleEntry]:
        """Fetch and parse the schedule from my.tsi.lv/schedule."""
        schedule_url = f"{self.base_url}{self.SCHEDULE_PATH}"
        resp = self.session.get(schedule_url, timeout=20, allow_redirects=True)
        resp.raise_for_status()
        if "/login" in resp.url:
            raise PortalLoginError("Session expired or redirected back to /login.")

        html_text = resp.text
        if os.getenv("DUMP_SCHEDULE_HTML", "").strip() in {"1", "true", "yes"}:
            Path("debug_schedule.html").write_text(html_text, encoding="utf-8")

        # If target_date falls outside the current month's grid, advance one month.
        if target_date is not None and f'id="{target_date.isoformat()}"' not in html_text:
            next_resp = self.session.post(
                schedule_url,
                data={"next": "next"},
                timeout=20,
                allow_redirects=True,
            )
            next_resp.raise_for_status()
            if "/login" not in next_resp.url:
                html_text = next_resp.text

        return self._parse_schedule(html_text)

    def _parse_schedule(self, html_text: str) -> list[ScheduleEntry]:
        """Parse my.tsi.lv's wide-screen monthly calendar table."""
        soup = BeautifulSoup(html_text, "html.parser")
        table = soup.select_one("div.table-wrapper.wide-screen table.montbl")
        if table is None:
            raise ValueError(
                "Could not find my.tsi.lv schedule table "
                "('div.table-wrapper.wide-screen table.montbl')."
            )

        entries: list[ScheduleEntry] = []
        for cell in table.select("tbody td[id]"):
            day_iso = str(cell.get("id", "")).strip()
            if not day_iso:
                continue

            for item_div in cell.find_all("div", recursive=False):
                # Skip the day-number header div; lecture blocks have 2 child divs.
                children = item_div.find_all("div", recursive=False)
                if len(children) < 2:
                    continue

                time_text = children[0].get_text(" ", strip=True)
                raw_desc = children[1].get_text(" ", strip=True).lstrip(":").strip()
                if not time_text and not raw_desc:
                    continue

                subject, room, notes = self._split_description(item_div, raw_desc)
                raw_key = f"{day_iso}|{time_text}|{subject}"
                entry_id = hashlib.sha1(raw_key.encode("utf-8")).hexdigest()[:12]

                entries.append(
                    ScheduleEntry(
                        id=entry_id,
                        date=day_iso,
                        time=time_text,
                        subject=subject,
                        room=room,
                        notes=notes,
                    )
                )

        return entries

    @staticmethod
    def _split_description(item_div: Tag, raw_desc: str) -> tuple[str, str, str]:
        """Extract subject, room, and cancellation note from a lecture block."""
        style = str(item_div.get("style", "")).lower()
        is_red = "color:red" in style.replace(" ", "")

        subject = raw_desc
        room = ""
        notes = "canceled" if is_red else ""

        match = _SUBJECT_ROOM_RE.match(raw_desc)
        if match:
            subject = match.group("subject").strip()
            detail = match.group("detail").strip()
            if detail.lower() == "canceled":
                notes = "canceled"
            else:
                room = detail

        return subject, room, notes
