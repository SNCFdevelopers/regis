"""What a report's ``producers`` entries say, and when a replayed result has aged.

An entry records what a result depends on besides the image (``depends_on``),
the database it was matched against and a digest of the inputs it used. Two
results for the same image digest are the same result when their entries match;
``regis evaluate`` warns when it replays one whose dependency has aged.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

_DURATION = re.compile(r"^\s*(\d+)\s*([smhd])\s*$")
_UNITS = {"s": "seconds", "m": "minutes", "h": "hours", "d": "days"}


def inputs_digest(inputs: Mapping[str, Any]) -> str:
    """Return ``sha256:<hex>`` of *inputs* in canonical JSON (sorted keys, no spaces)."""
    canonical = json.dumps(
        inputs, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    )
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def parse_duration(text: str) -> timedelta:
    """Parse ``<n>s|m|h|d`` (``90m``, ``24h``, ``7d``) into a :class:`timedelta`.

    Raises:
        ValueError: When *text* is not a whole number followed by one unit.
    """
    match = _DURATION.match(text)
    if match is None:
        raise ValueError(
            f"invalid duration {text!r}: expected a number and a unit (s, m, h, d), e.g. 24h"
        )
    return timedelta(**{_UNITS[match.group(2)]: int(match.group(1))})


def format_duration(delta: timedelta) -> str:
    """Return *delta* as its two largest units (``3d 2h``, ``5h 12m``, ``40s``)."""
    seconds = max(int(delta.total_seconds()), 0)
    parts: list[str] = []
    for unit, size in (("d", 86400), ("h", 3600), ("m", 60), ("s", 1)):
        count, seconds = divmod(seconds, size)
        if count:
            parts.append(f"{count}{unit}")
    return " ".join(parts[:2]) or "0s"


def _moment(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


@dataclass(frozen=True)
class AgedResult:
    """A replayed result whose dependency is older than the accepted age."""

    analyzer: str
    #: ``time`` or ``database``: what has aged.
    depends_on: str
    #: How old the dependency is; ``None`` when the report gives no readable date.
    age: timedelta | None

    def describe(self, max_age: timedelta) -> str:
        """Say, in one sentence, why this result may no longer hold."""
        limit = format_duration(max_age)
        if self.age is None:
            what = (
                "its vulnerability database has no readable build date"
                if self.depends_on == "database"
                else "the report has no readable analysis date"
            )
            return f"results.{self.analyzer} may have aged: {what}."
        age = format_duration(self.age)
        if self.depends_on == "database":
            return (
                f"results.{self.analyzer} was matched against a database built "
                f"{age} ago (over {limit})."
            )
        return (
            f"results.{self.analyzer} depends on the date and was produced {age} ago "
            f"(over {limit})."
        )


def aged_results(
    report: Mapping[str, Any], *, now: datetime, max_age: timedelta
) -> list[AgedResult]:
    """Return the results of *report* that have aged past *max_age* at *now*.

    A ``time`` result ages from the analysis date (``request.timestamp``); a
    ``database`` result from the build date of its database, or the analysis
    date when the report has none. ``image`` and ``call`` results never age, and
    an analyzer that failed has no result to replay. A report without
    ``producers`` gives nothing: see :func:`has_producers`.
    """
    producers = report.get("producers")
    results = report.get("results")
    if not isinstance(producers, Mapping) or not isinstance(results, Mapping):
        return []
    request = report.get("request")
    analyzed_at = (
        _moment(request.get("timestamp")) if isinstance(request, Mapping) else None
    )
    aged: list[AgedResult] = []
    for name in sorted(producers):
        entry = producers[name]
        result = results.get(name)
        if not isinstance(entry, Mapping) or not isinstance(result, Mapping):
            continue
        if "error" in result:
            continue
        depends_on = entry.get("depends_on")
        if depends_on == "database":
            database = entry.get("database")
            since = (
                _moment(database.get("built_at"))
                if isinstance(database, Mapping)
                else None
            ) or analyzed_at
        elif depends_on == "time":
            since = analyzed_at
        else:
            continue
        age = now - since if since is not None else None
        if age is None or age > max_age:
            aged.append(AgedResult(name, str(depends_on), age))
    return aged


def aged_warnings(
    report: Mapping[str, Any], *, max_age: timedelta, now: datetime | None = None
) -> list[str]:
    """Say, one sentence each, which results of *report* may no longer hold.

    Ages are measured at *now*, the current time by default.
    """
    if not has_producers(report):
        return [
            "The report does not say what produced its results (no producers): "
            "it cannot tell which ones have aged."
        ]
    moment = now or datetime.now(timezone.utc)
    return [
        aged.describe(max_age)
        for aged in aged_results(report, now=moment, max_age=max_age)
    ]


def has_producers(report: Mapping[str, Any]) -> bool:
    """Whether *report* says what produced its results."""
    return isinstance(report.get("producers"), Mapping)
