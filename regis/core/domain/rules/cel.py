"""CEL conditions: compile once, evaluate against a report, tell what was read.

A playbook condition (criterion, tier, badge, link, checklist item, template)
is a CEL expression (https://cel.dev) evaluated by ``cel-python``. This module
is the only one that knows the CEL engine; the rest of regis sees a
:class:`Condition` and an :class:`Outcome`.

Three things on top of plain CEL:

* **Read tracking.** The context is handed to CEL as mappings and lists that
  record every key read and every key found missing or ``null``. A condition
  that read a missing key is ``incomplete``, whatever it returned: CEL absorbs
  errors in ``||`` and ``&&`` (``error || true`` is ``true``), so without this a
  rule on an analyzer that did not run could pass (#980). ``has(x.y)`` is a
  presence test, not a read.
* **A static view.** :attr:`Condition.paths` lists the fields an expression
  reads, from its syntax tree, so a playbook can be checked when it loads
  (:mod:`regis.core.domain.rules.check`).
* **regis functions.** The string predicates for ``--meta`` values
  (``is_true``, ``is_false``, ``is_url``, ``is_empty``, ``is_set``) here; the
  rules engine registers ``cve_count`` and ``days_until``.
"""

from __future__ import annotations

import contextvars
import functools
import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import celpy
import celpy.celtypes as ct
import lark
from celpy.evaluation import CELEvalError, Evaluator

logger = logging.getLogger(__name__)

#: Statuses of an evaluated condition.
PASSED = "passed"
FAILED = "failed"
INCOMPLETE = "incomplete"
ERROR = "error"

#: Path segment for an index computed at run time (``results.cve[level + "_count"]``).
DYNAMIC = "[*]"


class ConditionSyntaxError(ValueError):
    """A condition is not valid CEL."""


# ---------------------------------------------------------------------- tracking


@dataclass
class Tracker:
    """What one evaluation read, and which of those keys were missing."""

    read: set[str] = field(default_factory=set)
    missing: list[str] = field(default_factory=list)
    paused: int = 0

    def saw(self, path: str) -> None:
        if not self.paused:
            self.read.add(path)

    def miss(self, path: str) -> None:
        if not self.paused and path not in self.missing:
            self.missing.append(path)


_TRACKER: contextvars.ContextVar[Tracker | None] = contextvars.ContextVar(
    "regis_cel_tracker", default=None
)


def _join(path: str, key: Any) -> str:
    return f"{path}.{key}" if path else str(key)


class TrackedMap(ct.MapType):
    """A CEL map that reports its reads to the current :class:`Tracker`."""

    def __init__(self, items: dict[Any, Any], path: str) -> None:
        super().__init__(items)
        self.path = path

    def __getitem__(self, key: Any) -> Any:
        full = _join(self.path, key)
        tracker = _TRACKER.get()
        if tracker:
            tracker.saw(full)
        try:
            value = super().__getitem__(key)
        except KeyError:
            if tracker:
                tracker.miss(full)
            raise
        if value is None and tracker:
            tracker.miss(full)
        return value


class TrackedList(ct.ListType):
    """A CEL list whose indexed reads are tracked like map keys (``platforms.0.user``)."""

    def __init__(self, items: list[Any], path: str) -> None:
        super().__init__(items)
        self.path = path

    def __getitem__(self, index: Any) -> Any:
        if isinstance(index, slice):  # pragma: no cover - CEL has no slices
            return super().__getitem__(index)
        full = _join(self.path, index)
        tracker = _TRACKER.get()
        if tracker:
            tracker.saw(full)
        try:
            value = super().__getitem__(index)
        except IndexError:
            if tracker:
                tracker.miss(full)
            raise
        if value is None and tracker:
            tracker.miss(full)
        return value


def to_cel(value: Any, path: str = "") -> Any:
    """Convert a JSON-like value to CEL, with tracked mappings and lists.

    A list of mappings that all carry a ``slug`` (the evaluated ``rules``) is
    exposed as a map by slug: ``rules["cve-critical"].passed``.
    """
    if isinstance(value, Mapping):
        return TrackedMap(
            {
                ct.StringType(str(k)): to_cel(v, _join(path, k))
                for k, v in value.items()
            },
            path,
        )
    if isinstance(value, (list, tuple)):
        if value and all(isinstance(v, Mapping) and "slug" in v for v in value):
            return to_cel({str(v["slug"]): v for v in value}, path)
        return TrackedList(
            [to_cel(v, _join(path, i)) for i, v in enumerate(value)], path
        )
    if value is None or isinstance(value, (bool, int, float, str)):
        return celpy.json_to_cel(value)
    if isinstance(value, datetime):
        return ct.TimestampType(value)
    return ct.StringType(str(value))


def to_python(value: Any) -> Any:
    """Convert a CEL value back to plain Python (for regis functions)."""
    if isinstance(value, Mapping):
        return {str(k): to_python(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_python(v) for v in value]
    if isinstance(value, ct.BoolType):
        return bool(value)
    if isinstance(value, (ct.IntType, ct.UintType)):
        return int(value)
    if isinstance(value, ct.DoubleType):
        return float(value)
    if isinstance(value, ct.StringType):
        return str(value)
    return value


def mark_missing(container: Any, *keys: Any) -> None:
    """Record ``<container path>.<keys...>`` as missing (for regis functions)."""
    tracker = _TRACKER.get()
    path = getattr(container, "path", None)
    if tracker and path is not None:
        tracker.miss(".".join([path, *(str(k) for k in keys)]))


# ---------------------------------------------------------------------- engine


class _TrackingEvaluator(Evaluator):
    """The cel-python interpreter, with two changes for read tracking.

    ``has()`` is kept out of the tracking, and ``&&`` / ``||`` skip their right
    side when the left one decides. cel-python evaluates both sides, so the
    guard in ``!has(results.sbom) || results.sbom.has_sbom`` would still read
    the missing ``results.sbom`` and make the condition ``incomplete``.
    """

    def sub_evaluator(self, ast: lark.Tree) -> Evaluator:
        # cel-python builds a plain Evaluator for a macro's body: without this,
        # `list.filter(v, has(v.EPSS) && v.EPSS > 0.1)` would read the missing
        # EPSS and make the condition incomplete.
        return _TrackingEvaluator(ast, activation=self.activation)

    def _short_circuit(self, tree: lark.Tree, decides: bool) -> Any:
        if len(tree.children) == 2:
            left = self.visit(tree.children[0])
            if isinstance(left, ct.BoolType) and bool(left) is decides:
                return left
        return None

    def conditionalor(self, tree: lark.Tree) -> Any:
        decided = self._short_circuit(tree, True)
        return decided if decided is not None else super().conditionalor(tree)

    def conditionaland(self, tree: lark.Tree) -> Any:
        decided = self._short_circuit(tree, False)
        return decided if decided is not None else super().conditionaland(tree)

    def macro_has_eval(self, exprlist: lark.Tree) -> ct.BoolType:
        tracker = _TRACKER.get()
        if tracker:
            tracker.paused += 1
        try:
            return super().macro_has_eval(exprlist)
        finally:
            if tracker:
                tracker.paused -= 1


class _TrackingRunner(celpy.InterpretedRunner):
    def evaluate(self, context: Any) -> Any:
        return _TrackingEvaluator(
            ast=self.ast, activation=self.new_activation()
        ).evaluate(context)


_ENV = celpy.Environment(runner_class=_TrackingRunner)

_FUNCTIONS: dict[str, Callable[..., Any]] = {}


def register_function(name: str, impl: Callable[..., Any]) -> None:
    """Make *impl* callable from every condition as ``name(...)``.

    *impl* receives CEL values and returns a CEL value or a
    :class:`~celpy.evaluation.CELEvalError`.
    """
    _FUNCTIONS[name] = impl


def function_names() -> list[str]:
    """Names of the regis functions available to conditions."""
    return sorted(_FUNCTIONS)


@dataclass(frozen=True)
class Outcome:
    """The result of evaluating a condition."""

    status: str
    read: frozenset[str] = frozenset()
    missing: tuple[str, ...] = ()
    error: str | None = None

    @property
    def passed(self) -> bool:
        return self.status == PASSED


class Condition:
    """A compiled CEL condition."""

    def __init__(self, source: str) -> None:
        if not isinstance(source, str) or not source.strip():
            raise ConditionSyntaxError(f"a condition is a CEL string, got {source!r}")
        self.source = source
        try:
            self._ast = _ENV.compile(source)
        except celpy.CELParseError as exc:
            raise ConditionSyntaxError(f"{source!r}: {exc}") from exc
        self.paths: frozenset[str] = frozenset(_static_paths(self._ast))
        bound = _bound_variables(self._ast)
        #: Top-level names the condition reads from its context.
        self.roots: frozenset[str] = frozenset(
            name
            for node in self._ast.find_data("ident")
            if (name := str(node.children[0])) not in bound
        )
        self.paths = frozenset(
            rebound for p in self.paths if (rebound := _rebind(p, bound)) is not None
        )

    def evaluate(self, context: Mapping[str, Any]) -> Outcome:
        """Evaluate against *context*: a mapping of CEL values (see :func:`to_cel`)."""
        tracker = Tracker()
        # A top-level name the context lacks, or holds null, is missing data.
        for name in sorted(self.roots):
            if context.get(name) is None:
                tracker.miss(name)
        token = _TRACKER.set(tracker)
        try:
            program = _ENV.program(self._ast, functions=dict(_FUNCTIONS))
            value = program.evaluate(dict(context))
            error = value.args[0] if isinstance(value, CELEvalError) else None
        except CELEvalError as exc:
            value, error = None, str(exc.args[0] if exc.args else exc)
        except Exception as exc:  # noqa: BLE001 - a function raising is a condition error
            value, error = None, f"{type(exc).__name__}: {exc}"
        finally:
            _TRACKER.reset(token)

        read, missing = frozenset(tracker.read), tuple(tracker.missing)
        if missing:
            return Outcome(INCOMPLETE, read, missing)
        if error is None and not isinstance(value, ct.BoolType):
            error = f"the condition returned {type(value).__name__}, not a bool"
        if error is not None:
            return Outcome(ERROR, read, (), str(error))
        return Outcome(PASSED if value else FAILED, read)


def splice(source: str, params: Mapping[str, Any] | None, names: Any) -> str:
    """Put CEL expressions given as criterion params into a template's condition.

    A criterion template lists in ``expression_params`` the params that are
    themselves CEL expressions (the ``where`` of ``cve-matching``). Each one
    replaces ``${criterion.params.<name>}`` in *source*, in parentheses, after
    it compiled on its own: a param cannot close the template's brackets.
    """
    for name in names or ():
        expression = (params or {}).get(name)
        if not isinstance(expression, str) or not expression.strip():
            raise ConditionSyntaxError(
                f"criterion param '{name}' is a CEL expression, got {expression!r}"
            )
        try:
            _ENV.compile(expression)
        except celpy.CELParseError as exc:
            raise ConditionSyntaxError(
                f"criterion param '{name}': {expression!r}: {exc}"
            ) from exc
        source = source.replace(f"${{criterion.params.{name}}}", f"({expression})")
    return source


@functools.lru_cache(maxsize=1024)
def compile_condition(source: str) -> Condition:
    """Compile *source*, memoized: the same condition is evaluated for every image."""
    return Condition(source)


def evaluate(source: str, context: Mapping[str, Any]) -> Outcome:
    """Compile (memoized) and evaluate *source* against a plain-Python *context*.

    Only the top-level keys the condition names are converted to CEL.
    """
    condition = compile_condition(source)
    cel_context = {
        key: to_cel(context[key], key) for key in condition.roots if key in context
    }
    return condition.evaluate(cel_context)


# ---------------------------------------------------------------------- static paths


def _static_paths(tree: lark.Tree) -> set[str]:
    """The dotted paths an expression reads, from its syntax tree.

    ``a.b.c`` gives ``a.b.c``; ``a.b["c"]`` gives ``a.b.c``; ``a.b[0].c`` gives
    ``a.b.0.c``; an index computed at run time gives ``a.b[*]``. Paths only
    tested by ``has()`` are left out, and so are the prefixes of longer paths.
    Comprehension variables (``x`` in ``list.exists(x, ...)``) come out as
    one-segment paths; callers keep the roots they know.
    """
    found: set[str] = set()

    def visit(node: Any) -> None:
        if not isinstance(node, lark.Tree):
            return
        if node.data == "ident_arg" and str(node.children[0]) == "has":
            return
        if node.data in ("member_dot", "member_index", "ident"):
            parts = _chain(node)
            if parts:
                found.add(".".join(parts).replace("." + DYNAMIC, DYNAMIC))
                if node.data == "member_index":
                    visit(node.children[1])
                else:
                    visit(node.children[0])
                return
        for child in node.children:
            visit(child)

    visit(tree)
    return {
        p
        for p in found
        if not any(
            o.startswith(p + ".") or o.startswith(p + "[") for o in found if o != p
        )
    }


def _chain(node: Any) -> list[str] | None:
    if not isinstance(node, lark.Tree):
        return None
    if node.data in ("member", "primary") and len(node.children) == 1:
        return _chain(node.children[0])
    if node.data == "ident":
        return [str(node.children[0])]
    if node.data == "member_dot":
        base = _chain(node.children[0])
        return None if base is None else [*base, str(node.children[1])]
    if node.data == "member_index":
        base = _chain(node.children[0])
        if base is None:
            return None
        key = _literal(node.children[1])
        return [*base, DYNAMIC if key is None else str(key)]
    return None


_MACROS = {"all", "exists", "exists_one", "map", "filter"}


def _bound_variables(tree: lark.Tree) -> dict[str, str | None]:
    """Names bound by comprehension macros, with the list they range over.

    ``results.cve.vulnerabilities.filter(v, v.EPSS > 0.5)`` binds ``v`` to
    ``results.cve.vulnerabilities[*]``, so ``v.EPSS`` is checked as an item
    field. ``None`` when the list is not a plain path (a function's result).
    """
    bound: dict[str, str | None] = {}
    for node in tree.find_data("member_dot_arg"):
        if str(node.children[1]) in _MACROS and len(node.children) > 2:
            first = node.children[2].children[0] if node.children[2].children else None
            name = _identifier(first)
            if name:
                base = _chain(node.children[0])
                over = ".".join(base) + DYNAMIC if base else None
                # A name bound twice to different lists is not checked.
                bound[name] = over if bound.get(name, over) == over else None
    return bound


def _rebind(path: str, bound: Mapping[str, str | None], depth: int = 0) -> str | None:
    """Rewrite a path that starts with a bound variable onto its list; ``None`` to drop it."""
    root = path.split(".")[0].split("[")[0]
    if root not in bound:
        return path
    base = bound[root]
    if base is None or depth > len(bound):
        return None
    base = _rebind(base, bound, depth + 1)
    return None if base is None else base + path[len(root) :]


def _identifier(node: Any) -> str | None:
    while (
        isinstance(node, lark.Tree) and node.data != "ident" and len(node.children) == 1
    ):
        node = node.children[0]
    if isinstance(node, lark.Tree) and node.data == "ident":
        return str(node.children[0])
    return None


def _literal(node: Any) -> str | int | None:
    while (
        isinstance(node, lark.Tree)
        and node.data != "literal"
        and len(node.children) == 1
    ):
        node = node.children[0]
    if isinstance(node, lark.Tree) and node.data == "literal":
        token = str(node.children[0])
        if token[:1] in ('"', "'"):
            return token[1:-1]
        if token.isdigit():
            return int(token)
    return None


# ---------------------------------------------------------------------- regis functions


def _predicate(fn: Callable[[Any], bool]) -> Callable[[Any], ct.BoolType]:
    return lambda value: ct.BoolType(fn(to_python(value)))


def _register_builtins() -> None:
    from regis.utils.predicates import is_empty, is_falsy, is_truthy, is_url

    register_function("is_true", _predicate(is_truthy))
    register_function("is_false", _predicate(is_falsy))
    register_function("is_url", _predicate(is_url))
    register_function("is_empty", _predicate(is_empty))
    register_function("is_set", _predicate(lambda v: not is_empty(v)))


_register_builtins()
