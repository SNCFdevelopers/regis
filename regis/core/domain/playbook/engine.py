"""Playbook evaluation engine — backward-compatible re-export module.

All symbols are now implemented in the sub-modules of this package.
This file re-exports them so that existing imports of the form::

    from regis.core.domain.playbook.engine import evaluate, load_playbook, _flatten, ...

continue to work without modification.
"""

from __future__ import annotations

# Context helpers
from regis.core.domain.playbook.context import (
    NamedList,
    _flatten,
)

# Top-level orchestrator
from regis.core.domain.playbook.evaluator import evaluate

# Loader
from regis.core.domain.playbook.loader import (
    bundle_meta_schema_path,
    is_bundle,
    load_playbook,
)

# Template helpers
from regis.core.domain.playbook.templates import (
    _format_date,
    _format_datetime,
    _format_number,
    _format_time,
    _resolve_path,
    _resolve_template,
)

__all__ = [
    # context
    "NamedList",
    "_flatten",
    # templates
    "_format_date",
    "_format_datetime",
    "_format_number",
    "_format_time",
    "_resolve_path",
    "_resolve_template",
    # loader
    "load_playbook",
    "is_bundle",
    "bundle_meta_schema_path",
    # evaluator
    "evaluate",
]
