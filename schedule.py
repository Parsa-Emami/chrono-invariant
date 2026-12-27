"""Resolve an explicit, bounded list of wall times against a frozen clock."""
import base64
import hashlib
import io
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

PIN = "55765debe3eac652e52f6aa5bd565390799984f53c1262a11675d105b64158fd"
FIELDS = {"version", "zone", "tzdb", "through", "gap", "fold", "schedule", "observed"}
WALL = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"


def pinned_zone(key, version):
    raw = Path(__file__).with_name("data").joinpath("zones.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("TZDB snapshot mismatch")
    snapshot = json.loads(raw)
    if version != snapshot["version"] or not isinstance(key, str) or key not in snapshot["zones"]:
        raise ValueError("zone or TZDB release unavailable")
    payload = base64.b64decode(snapshot["zones"][key]["tzif"], validate=True)
    return ZoneInfo.from_file(io.BytesIO(payload), key=key)


def due(data):
    if set(data) != FIELDS or type(data["version"]) is not int or data["version"] != 1:
        raise ValueError("unsupported schedule contract")
    if data["gap"] not in ("skip", "reject") or data["fold"] not in ("earlier", "later", "both"):
        raise ValueError("unsupported transition policy")
    if not isinstance(data["through"], str) or not re.fullmatch(WALL + "Z", data["through"]):
        raise ValueError("through requires a UTC timestamp")
    clock = datetime.fromisoformat(data["through"])
    times = data["schedule"]
    if not isinstance(times, list) or not 1 <= len(times) <= 4096:
        raise ValueError("expected 1 to 4096 wall times")
    zone = pinned_zone(data["zone"], data["tzdb"])
    expected = []
    seen = set()
    for text in times:
        if not isinstance(text, str) or not re.fullmatch(WALL, text) or text in seen:
            raise ValueError("unique local timestamps required")
        seen.add(text)
        wall = datetime.fromisoformat(text)
        try:
            candidates = {wall.replace(tzinfo=zone, fold=f).astimezone(timezone.utc) for f in (0, 1)}
            valid = sorted(t for t in candidates if t.astimezone(zone).replace(tzinfo=None) == wall)
        except OverflowError as exc:
            raise ValueError("unrepresentable schedule") from exc
        if not valid and data["gap"] == "reject":
            raise ValueError("nonexistent wall time")
        if data["fold"] == "earlier":
            valid = valid[:1]
        elif data["fold"] == "later":
            valid = valid[-1:]
        expected.extend(t.astimezone(zone).isoformat() for t in valid if t <= clock)
    return zone, clock, expected
