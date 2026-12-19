"""Base class for all analyzers."""

from __future__ import annotations

import json
import logging
import warnings
from abc import ABC, abstractmethod
from collections.abc import Mapping
from importlib import resources
from typing import Any

import jsonschema

from regis.core.domain.context import AnalysisContext
from regis.core.domain.errors import AnalyzerError

logger = logging.getLogger(__name__)


def _overrides_legacy_default_rules(cls: type) -> bool:
    """Return True if *cls* (or a non-base ancestor) overrides ``default_rules``.

    Used to honor third-party analyzers that only implement the deprecated
    :meth:`BaseAnalyzer.default_rules` API. Scans the MRO, ignoring
    :class:`BaseAnalyzer` itself, for a class declaring ``default_rules`` in its
    own ``__dict__``.
    """
    for klass in cls.__mro__:
        if klass is BaseAnalyzer:
            continue
        if "default_rules" in klass.__dict__:
            return True
    return False


class BaseAnalyzer(ABC):
    """Abstract base class for registry analyzers.

    Subclasses must define :attr:`name` and :attr:`schema_file` and implement
    :meth:`analyze`.
    """

    #: Human-readable name of the analyzer.
    name: str = ""

    #: Filename of the JSON Schema inside ``regis/reference/schemas/``.
    schema_file: str = ""

    #: Filename, inside ``regis/schemas/``, of the JSON Schema of the inputs this
    #: analyzer reads from ``--meta analyzers.<name>.<field>``. Empty: it reads none.
    meta_schema_file: str = ""

    @classmethod
    def meta_schema(cls) -> dict[str, Any] | None:
        """Return the metadata schema of this analyzer's inputs, or ``None``.

        The fragment in :attr:`meta_schema_file` describes the object under
        ``analyzers.<name>``; it is returned wrapped at that path, ready to join
        the ``allOf`` the metadata analyzer validates ``--meta`` against.
        """
        if not cls.meta_schema_file:
            return None
        ref = resources.files("regis.schemas").joinpath(cls.meta_schema_file)
        fragment = json.loads(ref.read_text(encoding="utf-8"))
        return {
            "type": "object",
            "properties": {
                "analyzers": {
                    "type": "object",
                    "properties": {cls.name: fragment},
                }
            },
        }

    #: Name of the external tool this analyzer runs, as the tools manifest
    #: spells it (``grype``). Empty when it runs none.
    tool: str = ""

    #: What a result depends on, recorded in the report's ``producers`` so a
    #: reader knows whether it can be reused: ``image`` (the image content
    #: alone), ``database`` (the image and a database), ``time`` (the date of the
    #: run or a remote state) or ``call`` (what the caller passed). The default
    #: allows no reuse, so an analyzer that declares nothing is never held to be
    #: reusable.
    depends_on: str = "time"

    @classmethod
    def database_of(cls, report: dict[str, Any]) -> dict[str, Any] | None:
        """Return what *report* says of the database it was matched against.

        Override in an analyzer whose result depends on a database. The report
        keeps ``built_at``, ``version`` and ``checksum`` of what is returned.
        """
        return None

    @classmethod
    def inputs_of(
        cls, report: dict[str, Any], declared: Mapping[str, Any]
    ) -> Mapping[str, Any] | None:
        """Return the inputs *report* was produced from, or ``None`` when it reads none.

        The report's ``producers`` entry keeps a digest of what is returned, so two
        results for the same digest tell apart when an input changed. *declared* is
        what ``--meta analyzers.<name>`` gave the run. By default an analyzer with a
        :attr:`meta_schema_file` used those values; override in an analyzer that
        resolves its inputs from other sources too, and return what it really used.
        """
        return declared if cls.meta_schema_file else None

    @classmethod
    def default_criteria(cls) -> list[dict[str, Any]]:
        """Return the default criteria (reusable, parameterized conditions).

        This is the canonical method analyzers override to ship reusable
        criterion templates. Override in subclasses to provide defaults.

        Back-compat: a direct subclass of :class:`BaseAnalyzer` that only
        overrides the legacy :meth:`default_rules` (renamed in the rule ->
        criterion migration) is still honored. The base implementation
        delegates to ``default_rules`` *only* when a subclass has actually
        overridden it; otherwise it returns its own (empty) defaults.

        The recursion guard is essential: the deprecated :meth:`default_rules`
        shim delegates back to ``default_criteria``, so without it an analyzer
        overriding neither method would loop forever between the two. Override
        detection uses an MRO ``__dict__`` scan
        (:func:`_overrides_legacy_default_rules`) rather than the identity check
        ``cls.default_rules is not BaseAnalyzer.default_rules`` — the latter
        cannot distinguish a subclass that declared its own ``default_rules``
        from one that merely inherits the base shim, and reintroduces the
        recursion it was meant to prevent.
        """
        if _overrides_legacy_default_rules(cls):
            # External subclass overrode only the legacy method — honor it.
            # No warning here: the subclass is the one carrying the deprecated
            # API, and it is exercised at evaluation time, not here.
            return cls.default_rules()
        return []

    @classmethod
    def default_rules(cls) -> list[dict[str, Any]]:
        """Deprecated alias for :meth:`default_criteria`.

        Retained as a back-compat shim during the rule -> criterion vocabulary
        migration. Emits a :class:`DeprecationWarning` and delegates to
        :meth:`default_criteria`. Third-party plugins that override this method
        keep working (see :meth:`default_criteria`).
        """
        warnings.warn(
            "BaseAnalyzer.default_rules() is deprecated; "
            "override and call default_criteria() instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        return cls.default_criteria()

    @abstractmethod
    def analyze(self, ctx: AnalysisContext) -> dict[str, Any]:
        """Run the analysis and return a report dict conforming to the JSON Schema."""

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate(self, report: dict[str, Any]) -> None:
        """Validate *report* against this analyzer's JSON Schema.

        Args:
            report: The report dict to validate.

        Raises:
            AnalyzerError: If the report does not conform to the schema.
        """
        schema = self._load_schema()
        try:
            jsonschema.validate(instance=report, schema=schema)
        except jsonschema.ValidationError as exc:
            raise AnalyzerError(
                f"Report from analyzer '{self.name}' failed schema validation: {exc.message}"
            ) from exc

    def _load_schema(self) -> dict[str, Any]:
        """Load the JSON Schema file from the ``regis.schemas`` package."""
        schema_ref = resources.files("regis.schemas").joinpath(self.schema_file)
        schema_text = schema_ref.read_text(encoding="utf-8")
        return json.loads(schema_text)  # type: ignore[no-any-return]
