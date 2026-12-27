"""Convert local readings to and from quota-aware-dispatch pool fragments."""

from datetime import datetime, timezone

# Canonical labels emitted by the public planner's normalize.py. Duet is
# a separate bonus, not standard Gemini app or Antigravity capacity.
POOLS = {
    "codex-short": ("codex", "short"),
    "codex-weekly": ("codex", "week"),
    "claude-5h": ("claude", "short"),
    "claude-weekly": ("claude", "week"),
    "claude-specialist_weekly": ("fable", "week"),
    "gemini-app-current": ("gemini", "short"),
    "gemini-app-weekly": ("gemini", "week"),
    "agy-short": ("agy", "short"),
    "agy-weekly": ("agy", "week"),
}
ALIASES = {"claude-current": "claude-5h", "gemini-app-5h": "gemini-app-current"}
KIND = {"short": "short", "week": "weekly"}
MAX_SPAN = {"short": 6 * 3600, "week": 8 * 86400}


def _valid(field, pct, observed, reset, now):
    return (
        all(type(n) in (int, float) for n in (pct, observed, reset, now))
        and 0 <= pct <= 100
        and 0 < observed <= now < reset <= 253402300799
        and now - observed <= 900
        and reset - observed <= MAX_SPAN[field]
    )


def _iso(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat()


def _seconds(text):
    if not isinstance(text, str):
        raise ValueError("Expected a timestamp with a timezone")
    stamp = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("Missing timezone")
    return stamp.timestamp()


def export_pools(records, now):
    """Emit fresh windows only. The coordinator verifies billing and pending work."""
    pools = {}
    for label, (source, field) in POOLS.items():
        record = records.get(source)
        if not isinstance(record, dict):
            continue
        row, observed = record.get(field), record.get("asof")
        if not isinstance(row, (list, tuple)) or len(row) != 2:
            continue
        left, reset = row
        if _valid(field, left, observed, reset, now):
            pools[label] = dict(
                kind=KIND[field],
                remaining_pct=round(left, 8),
                observed_at=_iso(observed),
                reset_at=_iso(reset),
                pending_pct=None,
                subscription_only=None,
            )
    return {"pools": pools}


def import_pools(packet, now):
    """Validate before saving. Each source must have a single capture time."""
    pools = packet.get("pools") if isinstance(packet, dict) else None
    if not isinstance(pools, dict) or not pools:
        raise ValueError("Expected nonempty pools")
    records = {}
    for label, pool in pools.items():
        key = ALIASES.get(label, label)
        if key not in POOLS or not isinstance(pool, dict):
            raise ValueError("Unrecognized pool")
        source, field = POOLS[key]
        observed = _seconds(pool.get("observed_at"))
        reset = _seconds(pool.get("reset_at"))
        left = pool.get("remaining_pct")
        if pool.get("kind") != KIND[field] or not _valid(field, left, observed, reset, now):
            raise ValueError(f"Invalid or stale quota for {key}")
        record = records.setdefault(source, dict(asof=observed, short=None, week=None))
        if record["asof"] != observed or record[field] is not None:
            raise ValueError(f"Mixed observations or duplicate window for {source}")
        record[field] = [left, reset]
    return records
