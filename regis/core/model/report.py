"""Report value object — a thin wrapper over the analysis report envelope."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

REPORT_SCHEMA_VERSION = 9
"""Current report-structure contract version (see report.schema.json).

v9 added ``conclusion`` to each playbook result: whether the playbook accepts the
image.  v8 removed the top-level copies of the first playbook (``playbook``, ``rules``,
``rules_summary``, ``tier``, ``tier_id``, ``badges``): every verdict is in
``playbooks``.  v7 added ``producers``: for each analyzer result, what it depends on and the tool
that ran.  v6 added ``observed``, ``threshold`` and ``missing_keys`` to each playbook rule
entry, so a refusal can be explained from the report alone.  v5 removed the ``snapshot_date`` field (an editorial doc-site marker, not a
data-freshness indicator).  v4 removed the legacy
``pages``/``sections``/``scorecards``/``widgets`` rendering subsystem (and the
per-section ``levels_summary``/``tags_summary``); playbook results are now
rules-based only.
"""


@dataclass
class Report:
    """Wraps the report envelope payload (the JSON-Schema-validated dict).

    Intentionally thin in P1: the dict payload remains the source of truth.
    Rich field-level modeling is deferred to a later phase.
    """

    payload: dict[str, Any]

    @property
    def schema_version(self) -> int | None:
        """The integer envelope schema version, or None if absent/non-integer."""
        value = self.payload.get("schemaVersion")
        return value if isinstance(value, int) else None
