"""Simple in-memory + SQLite-backed sliding-window rate limiter."""
from __future__ import annotations

from collections import defaultdict
import sqlite3
import threading
import time

from fastapi import HTTPException, Request

from .database import get_connection, transaction

_LOCK = threading.RLock()
_MEMORY_HITS: dict[str, list[float]] = defaultdict(list)


def get_client_ip(request: Request) -> str:
    xff = (request.headers.get("x-forwarded-for") or "").strip()
    if xff:
        return xff.split(",")[0].strip() or "unknown"
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def clear_rate_limits() -> None:
    """Reset in-memory rate-limit counters (used during dev/test database resets)."""
    with _LOCK:
        _MEMORY_HITS.clear()
    try:
        with transaction() as conn:
            conn.execute("DELETE FROM rate_limits")
    except sqlite3.Error:
        pass


def _prune_and_count_sqlite(key: str, cutoff: float) -> int | None:
    try:
        conn = get_connection()
        try:
            conn.execute("DELETE FROM rate_limits WHERE key = ? AND ts < ?", (key, cutoff))
            row = conn.execute("SELECT COUNT(*) FROM rate_limits WHERE key = ? AND ts >= ?", (key, cutoff)).fetchone()
            return int(row[0]) if row else 0
        finally:
            conn.close()
    except sqlite3.Error:
        return None


def _record_sqlite(key: str, now_ts: float, cutoff: float) -> bool:
    try:
        with transaction() as conn:
            conn.execute("DELETE FROM rate_limits WHERE key = ? AND ts < ?", (key, cutoff))
            conn.execute("INSERT INTO rate_limits (key, ts) VALUES (?, ?)", (key, now_ts))
        return True
    except sqlite3.Error:
        return False


def _clear_key_sqlite(key: str) -> None:
    try:
        with transaction() as conn:
            conn.execute("DELETE FROM rate_limits WHERE key = ?", (key,))
    except sqlite3.Error:
        pass


def check_rate_limit(key: str, limit: int, window_seconds: int, detail: str) -> None:
    """Raise HTTP 429 if key has reached `limit` hits inside `window_seconds`."""
    cutoff = time.time() - window_seconds
    with _LOCK:
        mem = [ts for ts in _MEMORY_HITS.get(key, []) if ts >= cutoff]
        _MEMORY_HITS[key] = mem
        mem_count = len(mem)

    db_count = _prune_and_count_sqlite(key, cutoff)
    effective = max(mem_count, db_count or 0)
    if effective >= limit:
        raise HTTPException(status_code=429, detail=detail)


def record_rate_limit_hit(key: str, window_seconds: int) -> None:
    """Record a rate-limited event in both memory and SQLite fallback."""
    now_ts = time.time()
    cutoff = now_ts - window_seconds
    with _LOCK:
        mem = [ts for ts in _MEMORY_HITS.get(key, []) if ts >= cutoff]
        mem.append(now_ts)
        _MEMORY_HITS[key] = mem
    _record_sqlite(key, now_ts, cutoff)


def enforce_rate_limit(key: str, limit: int, window_seconds: int, detail: str) -> None:
    """Check and immediately record a rate-limited request."""
    check_rate_limit(key, limit, window_seconds, detail)
    record_rate_limit_hit(key, window_seconds)


def reset_rate_limit_key(key: str) -> None:
    """Clear rate-limit history for a key (e.g., after a successful login)."""
    with _LOCK:
        _MEMORY_HITS.pop(key, None)
    _clear_key_sqlite(key)
