from collections import Counter
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from schedule import due


def instants(values, zone, through=None):
    if not isinstance(values, list):
        raise ValueError("timestamps must be supplied as an array")
    counts = Counter()
    for raw in values:
        if not isinstance(raw, str):
            raise ValueError("each timestamp must be a string")
        local = datetime.fromisoformat(raw)
        if local.utcoffset() is None:
            raise ValueError("explicit UTC offsets are required")
        try:
            utc = local.astimezone(timezone.utc)
            in_zone = utc.astimezone(zone)
        except OverflowError as exc:
            raise ValueError("instant falls outside the supported date range") from exc
        if local.utcoffset() != in_zone.utcoffset():
            raise ValueError("timestamp offset disagrees with the declared time zone")
        if through is not None and utc > through:
            raise ValueError("observation after injected clock")
        counts[utc.isoformat()] += 1
    return counts


def evaluate(data, fixture_path):
    if {"schedule", "version", "tzdb", "gap", "fold", "through"}.intersection(data):
        zone, through, times = due(data)
    else:
        zone, through, times = ZoneInfo(data["zone"]), None, data["expected"]
    expected = instants(times, zone)
    observed = instants(data["observed"], zone, through)
    if any(count > 1 for count in expected.values()):
        raise ValueError("expected instants must be unique")
    findings = []
    for instant in sorted(expected.keys() | observed.keys()):
        count = observed[instant]
        if expected[instant] and count == 0:
            findings.append({"code": "missing_execution", "instant": instant})
        if not expected[instant] and count > 0:
            findings.append({"code": "unexpected_execution", "instant": instant})
        if count > 1:
            findings.append({"code": "duplicate_execution", "instant": instant, "count": count})
    return findings
