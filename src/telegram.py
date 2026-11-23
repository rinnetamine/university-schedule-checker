"""Telegram Bot API client for sending and pinning group notifications."""

from __future__ import annotations

import requests

MAX_MESSAGE_LENGTH = 4096


def _split_message(text: str, limit: int = MAX_MESSAGE_LENGTH) -> list[str]:
    if len(text) <= limit:
        return [text]

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for line in text.splitlines(keepends=True):
        if len(line) > limit:
            if current:
                chunks.append("".join(current))
                current = []
                current_len = 0
            for i in range(0, len(line), limit):
                chunks.append(line[i : i + limit])
            continue

        if current_len + len(line) > limit:
            chunks.append("".join(current))
            current = [line]
            current_len = len(line)
        else:
            current.append(line)
            current_len += len(line)

    if current:
        chunks.append("".join(current))
    return chunks


def unpin_previous_bot_message(bot_token: str, chat_id: str) -> None:
    """Unpin the chat's current pinned message if this bot sent it."""
    base = f"https://api.telegram.org/bot{bot_token}"
    try:
        response = requests.post(f"{base}/getChat", json={"chat_id": chat_id}, timeout=15)
        pinned = response.json().get("result", {}).get("pinned_message")
    except (requests.RequestException, ValueError) as exc:
        print(f"Warning: could not read pinned message: {exc}")
        return
    if not pinned:
        return
    # The bot's user id is the numeric prefix of its token; leave pins made by people alone.
    if str(pinned.get("from", {}).get("id")) != bot_token.split(":", 1)[0]:
        return
    response = requests.post(
        f"{base}/unpinChatMessage",
        json={"chat_id": chat_id, "message_id": pinned["message_id"]},
        timeout=15,
    )
    if not response.ok or not response.json().get("ok"):
        print(f"Warning: could not unpin message {pinned['message_id']}: {response.text}")


def pin_telegram_message(
    bot_token: str,
    chat_id: str,
    message_id: int,
    *,
    disable_notification: bool = True,
) -> None:
    """Silently pin a message in a Telegram chat/group."""
    url = f"https://api.telegram.org/bot{bot_token}/pinChatMessage"
    response = requests.post(
        url,
        json={
            "chat_id": chat_id,
            "message_id": message_id,
            "disable_notification": disable_notification,
        },
        timeout=15,
    )
    if not response.ok:
        print(f"Warning: could not pin message {message_id}: {response.text}")
        return
    payload = response.json()
    if not payload.get("ok"):
        print(f"Warning: could not pin message {message_id}: {payload}")


def send_telegram_message(
    bot_token: str,
    chat_id: str,
    text: str,
    *,
    disable_notification: bool = True,
    pin: bool = True,
) -> None:
    """Send an HTML-formatted message to a Telegram chat or group and optionally pin it."""
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    first_message_id: int | None = None

    for chunk in _split_message(text):
        response = requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": chunk,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
                "disable_notification": disable_notification,
            },
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        if not payload.get("ok"):
            raise RuntimeError(f"Telegram API error: {payload}")
        if first_message_id is None:
            first_message_id = payload.get("result", {}).get("message_id")

    if pin and first_message_id is not None:
        unpin_previous_bot_message(bot_token, chat_id)
        pin_telegram_message(
            bot_token,
            chat_id,
            first_message_id,
            disable_notification=disable_notification,
        )
