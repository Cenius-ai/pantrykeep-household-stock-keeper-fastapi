"""Small in-process throttle for failed sign-in attempts.

Single-process deployment, so a windowed in-memory bucket is enough: it stops
online password guessing without adding a service. Successful sign-ins clear the
bucket for that identity.
"""

from __future__ import annotations

import time

MAX_FAILURES = 10
WINDOW_SECONDS = 15 * 60
MAX_TRACKED_KEYS = 5000

_failures: dict[tuple[str, str], list[float]] = {}


def _key(client_ip: str, email: str) -> tuple[str, str]:
    return (client_ip or "unknown", (email or "").strip().lower())


def _recent(key: tuple[str, str], now: float) -> list[float]:
    return [stamp for stamp in _failures.get(key, []) if now - stamp < WINDOW_SECONDS]


def is_locked_out(client_ip: str, email: str) -> bool:
    """True once this identity has failed too often inside the window."""
    return len(_recent(_key(client_ip, email), time.monotonic())) >= MAX_FAILURES


def record_failure(client_ip: str, email: str) -> None:
    now = time.monotonic()
    key = _key(client_ip, email)
    _failures[key] = _recent(key, now) + [now]
    if len(_failures) > MAX_TRACKED_KEYS:
        for stale_key in [k for k, v in _failures.items() if not _recent(k, now)]:
            del _failures[stale_key]


def clear_failures(client_ip: str, email: str) -> None:
    _failures.pop(_key(client_ip, email), None)


def reset() -> None:
    """Test hook: forget all recorded failures."""
    _failures.clear()
