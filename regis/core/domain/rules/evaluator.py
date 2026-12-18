"""Rules evaluation engine."""

from __future__ import annotations

import logging
import re
import warnings
from datetime import datetime, timezone
from typing import Any

import json_logic
from json_logic import jsonLogic

from regis.core.domain.playbook.context import (
    MissingDataTracker,
    _build_context,
    _TrackedList,
)
from regis.core.domain.rules.fingerprint import ruleset_fingerprint
from regis.utils.predicates import is_empty, is_falsy, is_truthy, is_url, matches

logger = logging.getLogger(__name__)

# Pattern for interpolating ${path.to.var}
# Uses [^${}]+ to match only innermost expressions (no nested braces/dollars),
# enabling multi-pass resolution of nested patterns like ${outer.${inner}}.
_INTERPOLATION_RE = re.compile(r"\$\{([^${}]+)\}")


def _warn_legacy_rule_key() -> None:
    """Emit a deprecation warning for a legacy `rule:` template-reference entry.

    Playbook entries should reference a criterion template via the `criterion:`
    key. The `rule:` key is retained as a deprecated alias during the
    rule -> criterion vocabulary migration.
    """
    warnings.warn(
        "Playbook entries using the 'rule:' key to reference a criterion "
        "template are deprecated; use 'criterion:' instead. "
        "Run 'regis playbook migrate' to update your playbooks automatically.",
        DeprecationWarning,
        stacklevel=3,
    )


def _interpolate_string(template: str, context: dict[str, Any]) -> str:
    """Interpolate ${vars} in a string using the context."""
    if not template:
        return template

    def _repl(match: re.Match[str]) -> str:
        var_path = match.group(1).strip()
        # Find in context (can be flat key or nested)
        if var_path in context:
            return str(context[var_path])
        parts = var_path.split(".")
        curr: Any = context
        for part in parts:
            if isinstance(curr, dict) and part in curr:
                curr = curr[part]
            elif isinstance(curr, list):
                if part == "length":
                    curr = len(curr)
                else:
                    try:
                        idx = int(part)
                        curr = curr[idx]
                    except (ValueError, IndexError):
                        return match.group(0)
            else:
                return "MISSING"
        return str(curr)

    # Multiple passes to handle nested interpolation like ${outer.${inner}}
    for _ in range(5):
        new_template = _INTERPOLATION_RE.sub(_repl, template)
        if new_template == template:
            break
        template = new_template
    return template


def get_criterion_templates(analyzers_present: list[str]) -> list[dict[str, Any]]:
    """Gather the criterion template catalog from analyzers present in the report.

    This is a *catalogue* of reusable, parameterized conditions (the core
    ``registry-domain-whitelist`` plus each present analyzer's
    ``default_criteria()``). Templates are resolved on reference by
    :func:`resolve_rules`; they are never evaluated unless a playbook declares
    them.
    """
    from regis.core.domain.analyzers.discovery import discover_analyzers

    analyzers = discover_analyzers()
    default_rules = []

    # Add core rules manually
    default_rules.append(
        {
            "slug": "registry-domain-whitelist",
            "provider": "core",
            "description": "Checks if requested image registry domain is in the domains list.",
            "level": "critical",
            "tags": ["security"],
            "params": {
                "domains": ["docker.io", "registry-1.docker.io", "quay.io", "ghcr.io"]
            },
            "condition": {
                "in": [
                    {"var": "request.registry"},
                    {"var": "criterion.params.domains"},
                ]
            },
            "messages": {
                "pass": "Image registry domain '${request.registry}' is in the domains list.",  # nosec B105
                "fail": "Image registry domain '${request.registry}' is not in the domains list.",
            },
        }
    )

    for name in analyzers_present:
        if name in analyzers:
            cls = analyzers[name]
            rules = cls.default_criteria()
            for rule in rules:
                rule["provider"] = name
            default_rules.extend(rules)

    return default_rules


def resolve_rules(
    templates: list[dict[str, Any]], declared: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Resolve declared playbook rules against the criterion template catalogue.

    The final set contains EXACTLY the declared rules: each is either an
    instantiation of a catalogue template (Case A: ``provider`` + ``criterion``)
    or a standalone/override rule (Case B). Catalogue templates that are not
    referenced are intentionally NOT included — there is no implicit inheritance.
    """
    # Internal map keyed by (provider, slug)
    merged: dict[tuple[str, str], dict[str, Any]] = {}

    # 1. Map templates by (provider, slug)
    for rule in templates:
        provider = rule.get("provider", "custom")
        slug = rule.get("slug", "unknown")
        merged[(provider, slug)] = rule.copy()

    # 2. Process declared rules
    processed_custom: list[dict[str, Any]] = []
    for rule_def in declared:
        provider = rule_def.get("provider")
        # Prefer the new `criterion:` key; fall back to the legacy `rule:` key.
        template_name = rule_def.get("criterion") or rule_def.get("rule")
        if "criterion" not in rule_def and rule_def.get("rule"):
            _warn_legacy_rule_key()
        options = rule_def.get("options", {})
        slug = rule_def.get("slug")

        # Case A: Instantiation (provider + criterion)
        if provider and template_name:
            # Find the template in the catalogue (merged)
            template = merged.get((provider, template_name))

            # Fallback for legacy full slugs or different provider naming
            if not template:
                for p_name in [provider, f"regis.core.domain.analyzers.{provider}"]:
                    if (p_name, template_name) in merged:
                        template = merged[(p_name, template_name)]
                        break

            # Last resort: load template directly from the analyzer class (handles the
            # case where the analyzer was not run but a custom rule references its template)
            if not template:
                from regis.core.domain.analyzers.discovery import discover_analyzers

                all_analyzers = discover_analyzers()
                prov_cls = all_analyzers.get(provider)
                if prov_cls:
                    for r in prov_cls.default_criteria():
                        if r.get("slug") == template_name:
                            r_copy = r.copy()
                            r_copy["provider"] = provider
                            template = r_copy
                            break

            if template:
                # Create a new instance
                instance = dict(template)
                if options:
                    instance["params"] = {**instance.get("params", {}), **options}

                # If no slug provided, generate one
                if not slug:
                    # Provide a scoped slug for the instance
                    if "level" in options:
                        slug = f"{template_name}.{options['level']}"
                    else:
                        slug = f"{template_name}.{len(processed_custom)}"

                instance["slug"] = slug
                # Remember which criterion template this instance came from, so
                # downstream (e.g. SARIF help_uri) can link to its docs.
                instance["criterion"] = template_name
                # Binding a criterion template in a playbook activates it by
                # default; criteria shipped with `enable: False` (opt-in) become
                # active when referenced. An explicit `enable: false` in the rule
                # definition still wins via the overrides applied below.
                instance["enable"] = True
                # Merge overrides from the custom rule definition itself
                overrides = {
                    k: v
                    for k, v in rule_def.items()
                    if k not in ("provider", "criterion", "rule", "options", "slug")
                }
                instance.update(overrides)
                processed_custom.append(instance)
            else:
                logger.warning(
                    "Rule template '%s' not found for provider '%s'",
                    template_name,
                    provider,
                )
                if slug:
                    # Normalize slug and provider so later loops don't get confused
                    rule_def["provider"] = provider
                    rule_def["slug"] = slug
                    processed_custom.append(rule_def)

        # Case B: Standard override or new rule
        # Note: a slug-only override here does NOT activate an opt-in
        # criterion (one shipped with `enable: False`); only a `criterion:`
        # binding (Case A) auto-enables. Use `criterion:` to bind + activate.
        else:
            rule_id = (
                rule_def.get("criterion")
                or rule_def.get("rule")
                or rule_def.get("slug")
            )
            if not rule_id:
                continue

            explicit_provider = rule_def.get("provider")
            if explicit_provider:
                custom_provider = explicit_provider
                rule_slug = rule_id
            elif "." in rule_id:
                custom_provider, rule_slug = rule_id.split(".", 1)
            else:
                custom_provider = "custom"
                rule_slug = rule_id

            rule_def["provider"] = custom_provider
            rule_def["slug"] = rule_slug
            processed_custom.append(rule_def)

    # 3. Assemble the final set from DECLARED rules only.
    # `merged` is the template catalogue, used above solely to resolve Case A
    # instantiations. Unreferenced templates are never auto-included.
    final_dict: dict[tuple[str, str], dict[str, Any]] = {}

    for rule in processed_custom:
        # Provider and slug are now properly formatted thanks to previous loop
        provider = rule.get("provider", "custom")
        slug = rule.get("slug")
        if not slug:
            # Should not happen for processed rules but as fallback
            slug = str(id(rule))

        key = (provider, slug)

        if key in final_dict:
            base_rule = final_dict[key]
            override_rule = dict(rule)

            if "messages" in override_rule and "messages" in base_rule:
                merged_msg = dict(base_rule["messages"])
                merged_msg.update(override_rule["messages"])
                override_rule["messages"] = merged_msg

            if "params" in override_rule and "params" in base_rule:
                merged_params = dict(base_rule["params"])
                merged_params.update(override_rule["params"])
                override_rule["params"] = merged_params

            final_dict[key] = {**base_rule, **override_rule}
        else:
            final_dict[key] = rule

    return list(final_dict.values())


def cve_count(targets: Any, params: Any) -> int | None:
    """Count the vulnerabilities of ``results.cve.targets`` that match a rule's scope.

    Scope: ``level`` (case-insensitive severity, or ``any``), ``package_types`` with
    ``exclude_package_types``, ``fix`` (``any``, ``available``, ``unavailable``),
    ``fix_states`` (grype's states, empty for any), ``known_exploited`` (``any``,
    ``yes``, ``no``: in CISA KEV) and ``min_epss`` (an EPSS score from 0 to 1; an
    entry without a score, such as a GHSA-only advisory, counts as 0).
    With a fix or KEV restriction, an entry without the field it reads marks the
    rule incomplete. Returns ``None`` when there are no targets (the scan did not
    run or failed), so a ``<=`` limit fails closed, as ``cve-count`` does.
    """
    if not isinstance(targets, list):
        return None
    if not isinstance(params, dict):
        return 0
    level = str(params.get("level", "")).upper()
    types = params.get("package_types") or []
    exclude = bool(params.get("exclude_package_types", False))
    fix = params.get("fix", "any")
    fix_states = params.get("fix_states") or []
    kev = params.get("known_exploited", "any")
    min_epss = float(params.get("min_epss") or 0)
    count = 0

    def has(vuln: dict[str, Any], key: str, i: int, j: int) -> bool:
        if key in vuln:
            return True
        if isinstance(targets, _TrackedList):
            targets.root._mark_missing(f"{targets.path}.{i}.Vulnerabilities.{j}.{key}")
        return False

    # Plain iteration reads the raw entries: tracking every vulnerability would
    # flood the rule's explanation. A missing field is reported by hand.
    for i, target in enumerate(list.__iter__(targets)):
        if not isinstance(target, dict):
            continue
        if (target.get("Target") in types) == exclude:
            continue
        for j, vuln in enumerate(target.get("Vulnerabilities") or []):
            if level != "ANY" and str(vuln.get("Severity", "")).upper() != level:
                continue
            if fix != "any":
                if not has(vuln, "Fixed", i, j):
                    continue
                if vuln["Fixed"] != (fix == "available"):
                    continue
            if fix_states:
                if not has(vuln, "FixState", i, j):
                    continue
                if vuln["FixState"] not in fix_states:
                    continue
            if kev != "any":
                if not has(vuln, "KnownExploited", i, j):
                    continue
                if vuln["KnownExploited"] != (kev == "yes"):
                    continue
            if min_epss and float(vuln.get("EPSS") or 0) < min_epss:
                continue
            count += 1
    return count


def days_until(value: Any) -> int | None:
    """Days from today (UTC) to an ISO date or date-time; ``None`` for anything else."""
    if not isinstance(value, str):
        return None
    try:
        when = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return (when.date() - datetime.now(timezone.utc).date()).days


def _add_custom_operations():
    """Add custom regis-specific operations to jsonLogic."""
    # intersects: any element of a is in b
    # Usage: {"intersects": [["val1", "val2"], ["val2", "val3"]]} -> True
    json_logic.add_operation(
        "intersects",
        lambda a, b: (
            any(x in b for x in a)
            if isinstance(a, list) and isinstance(b, list)
            else False
        ),
    )

    # contains_all: all elements of b are in a
    # Usage: {"contains_all": [["val1", "val2", "val3"], ["val1", "val2"]]} -> True
    json_logic.add_operation(
        "contains_all",
        lambda a, b: (
            all(x in a for x in b)
            if isinstance(a, list) and isinstance(b, list)
            else False
        ),
    )

    # subset: all elements of a are in b
    # Usage: {"subset": [["val1", "val2"], ["val1", "val2", "val3"]]} -> True
    json_logic.add_operation(
        "subset",
        lambda a, b: (
            all(x in b for x in a)
            if isinstance(a, list) and isinstance(b, list)
            else False
        ),
    )

    # keys: get keys of a dictionary
    # Usage: {"keys": [{"var": "labels"}]} -> ["key1", "key2"]
    json_logic.add_operation(
        "keys", lambda a: list(a.keys()) if isinstance(a, dict) else []
    )

    # get: get a value from a dictionary by key
    # Usage: {"get": [{"var": "results.cve"}, "critical_count"]}
    json_logic.add_operation(
        "get",
        lambda data, key: data.get(key) if isinstance(data, dict) else None,
    )

    # env_contains: any string in b is a substring of any string in a
    # Usage: {"env_contains": [{"var": "results.oci.platforms.0.env"}, ["DEBUG", "SECRET"]]}
    json_logic.add_operation(
        "env_contains",
        lambda a, b: (
            any(any(sub in s for s in a) for sub in b)
            if isinstance(a, list) and isinstance(b, list)
            else False
        ),
    )

    # Meta/string helpers — meta values arrive as strings, so these make rule
    # conditions over `metadata.*` ergonomic. All are defensive (falsy on
    # unexpected input). See regis/utils/predicates.py.
    # days_until: days from today to an ISO date (document:fact-not-before)
    json_logic.add_operation("days_until", days_until)

    json_logic.add_operation("is_true", is_truthy)
    json_logic.add_operation("is_false", is_falsy)
    json_logic.add_operation("is_url", is_url)
    json_logic.add_operation("is_empty", is_empty)
    json_logic.add_operation("is_set", lambda a: not is_empty(a))
    json_logic.add_operation("matches", matches)
    json_logic.add_operation("cve_count", cve_count)


_add_custom_operations()


_FACT_PREFIXES = ("results.", "request.")
_PARAM_PREFIXES = ("criterion.params.", "rule.params.")
_MAX_LISTED = 10
_ABSENT = object()


def _resolve(context: dict[str, Any], dotted: str) -> Any:
    """Walk a dotted path through nested dicts; ``_ABSENT`` if it does not resolve."""
    value: Any = context
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            return _ABSENT
        value = value[part]
    return value


def _summarize(value: Any) -> Any:
    """Keep scalars and short scalar lists; summarize the rest so report.json stays small."""
    # ponytail: size cap, not a renderer — expand per-type if operators need list contents
    if isinstance(value, list):
        if len(value) <= _MAX_LISTED and all(
            not isinstance(v, (dict, list)) for v in value
        ):
            return value
        return f"<list of {len(value)}>"
    if isinstance(value, dict):
        return f"<object with {len(value)} keys>"
    return value


def _explain(
    tracker: MissingDataTracker, context: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Read the observed facts and the threshold from the keys a condition accessed.

    Only the deepest accessed keys count (``results.cve`` is a step towards
    ``results.cve.fixed_count``, not a fact). Missing keys are left out: they are
    reported in ``missing_keys``.
    """
    keys = sorted(tracker.accessed_keys)
    leaves = [k for k in keys if not any(o.startswith(k + ".") for o in keys)]
    observed: dict[str, Any] = {}
    threshold: dict[str, Any] = {}
    for key in leaves:
        value = _resolve(context, key)
        if value is _ABSENT or value is None:
            continue
        if key.startswith(_FACT_PREFIXES):
            observed[key] = _summarize(value)
        else:
            param = next(
                (key[len(p) :] for p in _PARAM_PREFIXES if key.startswith(p)), None
            )
            if param is not None:
                threshold[param] = value
    return observed, threshold


def _incomplete_message(missing_keys: list[str]) -> str:
    """The message of a rule that read missing data: it was not checked."""
    if not missing_keys:
        return "Not evaluated: the condition could not be computed."
    return f"Not evaluated: missing {', '.join(missing_keys)}."


def evaluate_rules(
    report: dict[str, Any], rules_def: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Evaluate a set of rules against the analysis report.

    Args:
        report: The analysis report dict.
        rules_def: Optional parsed rules.yaml.
    """
    flat_context, _ = _build_context(report)

    request_info = report.get("request", {})
    analyzers_present = request_info.get("analyzers", [])

    templates = get_criterion_templates(analyzers_present)

    declared = []
    if rules_def and isinstance(rules_def.get("rules"), list):
        declared = rules_def["rules"]

    final_rules = resolve_rules(templates, declared)

    results = []

    # Filter out disabled rules first
    enabled_rules = [r for r in final_rules if r.get("enable", True)]

    for rule in enabled_rules:
        # Inject the current rule into the flattened context under both keys.
        # `criterion` is the new vocabulary; `rule` is kept as a legacy alias so
        # existing conditions/messages referencing {"var": "rule.params.x"}
        # keep working. Both point at the same object.
        flat_context["criterion"] = rule
        flat_context["rule"] = rule

        condition = rule.get("condition", {})
        tracker = MissingDataTracker(flat_context)
        try:
            passed = bool(jsonLogic(condition, tracker))
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Rule '%s' evaluation error: %s", rule.get("slug", "unknown"), exc
            )
            passed = False

        # A rule that read missing data never passes, whatever its condition
        # returned: a negated condition (``not in blocklist``) is true on an
        # absent value, so an analyzer that failed or did not run would let
        # the rule through and ``--fail`` exit 0 (#980, generalises #903).
        if tracker.missing_accessed:
            passed = False

        status = (
            "incomplete"
            if tracker.missing_accessed
            else ("passed" if passed else "failed")
        )

        if status == "incomplete":
            # Neither the pass nor the fail message holds: the rule was not
            # checked. "Blocked license(s) detected" when the SBOM did not run
            # would be false.
            message_resolved = _incomplete_message(tracker.missing_keys)
        else:
            messages = rule.get("messages", {})
            message_tmpl = messages.get("pass" if passed else "fail", "")
            message_resolved = _interpolate_string(message_tmpl, flat_context)

        involved_analyzers = set()
        for key in tracker.accessed_keys:
            if key.startswith("results."):
                parts = key.split(".")
                if len(parts) > 1:
                    involved_analyzers.add(parts[1])

        observed, threshold = _explain(tracker, flat_context)

        entry = {
            "slug": rule.get("slug", ""),
            "description": rule.get("description", ""),
            "level": rule.get("level", "info"),
            "tags": rule.get("tags", []),
            "passed": passed,
            "status": status,
            "message": message_resolved,
            "analyzers": sorted(involved_analyzers),
            "observed": observed,
            "threshold": threshold,
            "missing_keys": list(tracker.missing_keys)
            if status == "incomplete"
            else [],
        }
        if rule.get("criterion"):
            entry["criterion"] = rule["criterion"]
        results.append(entry)

    # Sort results to be deterministic: failures first over passes, then by level, then slug
    # Levels ordered by severity
    level_order = {"critical": 1, "warning": 2, "info": 3, "none": 4}

    results.sort(
        key=lambda r: (
            not r["passed"],
            level_order.get(str(r["level"]).lower(), 99),
            r["slug"],
        )
    )

    all_rule_slugs = [r["slug"] for r in results]
    passed_rule_slugs = [r["slug"] for r in results if r["passed"]]

    # Group by tag
    by_tag: dict[str, dict[str, Any]] = {}
    for r in results:
        for tag in r.get("tags", []):
            if tag not in by_tag:
                by_tag[tag] = {"rules": [], "passed_rules": [], "score": 0}

            # Use explicit cast or type checking for mypy
            rules_list = by_tag[tag]["rules"]
            passed_list = by_tag[tag]["passed_rules"]

            if isinstance(rules_list, list):
                rules_list.append(r["slug"])
            if r["passed"] and isinstance(passed_list, list):
                passed_list.append(r["slug"])

    for tag_stats in by_tag.values():
        t_rules = tag_stats.get("rules", [])
        t_passed = tag_stats.get("passed_rules", [])
        if isinstance(t_rules, list) and isinstance(t_passed, list):
            n_total = len(t_rules)
            n_passed = len(t_passed)
            if n_total > 0:
                tag_stats["score"] = round(n_passed / n_total * 100)

    return {
        "score": (
            round(len(passed_rule_slugs) / len(all_rule_slugs) * 100)
            if all_rule_slugs
            else 0
        ),
        "all_rules": all_rule_slugs,
        "passed_rules": passed_rule_slugs,
        "by_tag": by_tag,
        "rules": results,
        "ruleset_hash": ruleset_fingerprint(enabled_rules),
    }
