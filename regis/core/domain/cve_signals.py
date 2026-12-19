"""Summarize what a reviewer needs to triage the ``cve`` result (#906).

The severity counts say how bad a vulnerability could be. A reviewer also asks
whether a fix exists or ever will, whether it is exploited (CISA KEV), how
likely it is to be (EPSS), and which advisories no KEV-based rule can see
because they carry no CVE identifier. The HTML and Markdown reports show this
summary; it reads the result and never changes it.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any

#: grype's fix states, in the order a reviewer reads them.
FIX_STATES = ("fixed", "not-fixed", "wont-fix", "unknown")

#: How many vulnerabilities the "most likely exploited" list keeps.
TOP_EPSS = 5


@dataclass(frozen=True)
class CveSignals:
    """The triage view of a ``cve`` result."""

    #: Matches per fix state, every state present (0 when none).
    fix_states: dict[str, int] = field(default_factory=dict)
    #: Vulnerabilities listed in CISA KEV: ``id``, ``package``, ``date_added``.
    known_exploited: list[dict[str, str]] = field(default_factory=list)
    #: The highest EPSS scores: ``id``, ``package``, ``epss``, ``percentile``.
    top_epss: list[dict[str, Any]] = field(default_factory=list)
    #: Distinct advisory identifiers that are not CVE identifiers (GHSA, …).
    without_cve_id: list[str] = field(default_factory=list)
    #: Findings an OpenVEX statement set aside: ``id``, ``package``, ``status``,
    #: ``reason`` (justification or impact) and ``source`` (file, attestation).
    set_aside: list[dict[str, str]] = field(default_factory=list)

    @property
    def empty(self) -> bool:
        """Say whether the result holds no vulnerability at all."""
        return not any(self.fix_states.values()) and not self.set_aside


def without_cve_id(vulnerability_id: str) -> bool:
    """Say whether an advisory identifier cannot match CISA KEV (not ``CVE-…``)."""
    return not vulnerability_id.upper().startswith("CVE-")


def _entries(result: Mapping[str, Any]) -> Iterator[Mapping[str, Any]]:
    for entry in result.get("vulnerabilities") or []:
        if isinstance(entry, Mapping):
            yield entry


def cve_signals(result: Mapping[str, Any]) -> CveSignals:
    """Return the triage view of a ``cve`` result; empty lists when it has none."""
    states = dict.fromkeys(FIX_STATES, 0)
    kev: dict[tuple[str, str], dict[str, str]] = {}
    epss: dict[tuple[str, str], dict[str, Any]] = {}
    no_cve: set[str] = set()
    for entry in _entries(result):
        vid = str(entry.get("VulnerabilityID") or "")
        pkg = str(entry.get("PkgName") or "")
        state = entry.get("FixState")
        if state not in states:
            # A report older than FixState only knows Fixed.
            state = "fixed" if entry.get("Fixed") is True else "unknown"
        states[state] += 1
        if entry.get("KnownExploited") is True:
            kev[(vid, pkg)] = {
                "id": vid,
                "package": pkg,
                "date_added": str(entry.get("KEVDateAdded") or ""),
            }
        score = entry.get("EPSS")
        if isinstance(score, (int, float)) and not isinstance(score, bool):
            epss[(vid, pkg)] = {
                "id": vid,
                "package": pkg,
                "epss": score,
                "percentile": entry.get("EPSSPercentile"),
            }
        if vid and without_cve_id(vid):
            no_cve.add(vid)
    return CveSignals(
        fix_states=states,
        known_exploited=sorted(kev.values(), key=lambda k: (k["id"], k["package"])),
        top_epss=sorted(
            epss.values(), key=lambda e: (-e["epss"], e["id"], e["package"])
        )[:TOP_EPSS],
        without_cve_id=sorted(no_cve),
        set_aside=[
            {
                "id": str(e.get("VulnerabilityID") or ""),
                "package": str(e.get("PkgName") or ""),
                "status": str(e.get("VexStatus") or ""),
                "reason": str(e.get("VexJustification") or e.get("VexImpact") or ""),
                "source": str(e.get("VexSource") or ""),
            }
            for e in result.get("suppressed") or []
            if isinstance(e, Mapping)
        ],
    )
