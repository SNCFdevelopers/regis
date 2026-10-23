"""Widget templates come from the playbook, so they render in a Jinja2 sandbox.

Regression for the audit finding that a playbook string reached a plain
``jinja2.Environment``: ``{{ cycler.__init__.__globals__ }}`` then walked into
Python internals, which made any playbook author (or anyone on the path a
playbook is fetched over) a code author in the regis process.
"""

from __future__ import annotations

import pytest
from jinja2.sandbox import SecurityError

from regis.core.domain.playbook.templates import (
    _WIDGET_ENV,
    _resolve_path,
    _resolve_template,
)

_ESCAPE = "{{ cycler.__init__.__globals__ }}"
_MRO = "{{ ''.__class__.__mro__[1].__subclasses__() }}"


def test_widget_env_refuses_python_internals() -> None:
    with pytest.raises(SecurityError):
        _WIDGET_ENV.from_string(_MRO).render()
    assert _WIDGET_ENV.from_string(_ESCAPE).render() == ""


def test_resolve_template_never_leaks_internals() -> None:
    for probe in (_ESCAPE, _MRO):
        rendered = _resolve_template(probe, {})
        assert rendered in ("", probe)
        assert "builtins" not in rendered and "<" not in rendered


def test_resolve_path_cannot_mutate_the_context() -> None:
    context = {"report": {"score": 42}}
    assert _resolve_path("{{ report.clear() }}", context) == "{{ report.clear() }}"
    assert context == {"report": {"score": 42}}


def test_filters_and_lookups_still_work_in_the_sandbox() -> None:
    context = {
        "n": 1234567,
        "d": "2024-03-04T05:06:07",
        "playbooks": [{"score": 85, "name": "<p>"}],
    }
    assert _resolve_template("{{ n | format_number }}", context) == "1,234,567"
    assert _resolve_template("{{ d | format_date }}", context) == "2024-03-04"
    assert (
        _resolve_template("{{ d | format_datetime }}", context) == "2024-03-04 05:06:07"
    )
    assert _resolve_template("{{ d | format_time }}", context) == "05:06:07"
    assert _resolve_template("{{ playbooks.0.score }}%", context) == "85%"
    assert _resolve_template("{{ playbooks.0.name }}", context) == "&lt;p&gt;"
    assert _resolve_template("{{ missing.deeper }}", context) == ""
    assert _resolve_path("playbooks.0.score", context) == 85
    assert _resolve_path("{{ playbooks.0.score | format_number }}", context) == "85"
