"""rules command group."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import click

from regis.core.domain.analyzers.discovery import discover_analyzers
from regis.core.domain.rules.breach import breached_slugs


def _declared_rules(rules_path: str | None) -> list[dict[str, Any]]:
    """The rules of the playbook given with ``--rules``, validated like any playbook.

    The file used to be read as a bare ``{rules: [...]}``: a v1alpha1 playbook, whose
    rules sit under ``spec``, then declared nothing, without a word.
    """
    if not rules_path:
        return []
    import jsonschema

    from regis.core.domain.playbook.loader import PlaybookVersionError, load_playbook

    try:
        playbook = load_playbook(rules_path)
    except jsonschema.ValidationError as exc:
        where = ".".join(str(p) for p in exc.absolute_path) or "<root>"
        raise click.ClickException(f"{exc.message} (at {where})") from exc
    except PlaybookVersionError as exc:
        raise click.ClickException(str(exc)) from exc
    except Exception as exc:  # YAML/JSON parse errors, missing file
        raise click.ClickException(f"Failed to load playbook: {exc}") from exc
    return list(playbook["spec"].get("rules") or [])


def _render_rule_markdown(rule: dict[str, Any]) -> str:
    """Render a single rule as a Markdown page, read as is on GitHub (no front matter)."""
    slug = rule.get("slug", "unknown")
    description = rule.get("description", "n/a")
    provider = rule.get("provider", "custom")
    level = rule.get("level", "info")
    tags = rule.get("tags", [])
    params = rule.get("params", {})
    # Params that are CEL expressions (cve-matching's `where`) have no default.
    expressions = list(rule.get("expression_params") or [])
    condition = rule.get("condition", {})
    messages = rule.get("messages", {})

    lines = [
        f"# {slug}",
        "",
        description,
        "",
        "| Provider | Level | Tags |",
        "| :--- | :--- | :--- |",
        f"| {provider} | {level.capitalize()} | {', '.join(tags)} |",
        "",
    ]

    if params or expressions:
        lines.append("## Parameters")
        lines.append("")
        lines.append("| Name | Default Value | Description |")
        lines.append("| :--- | :--- | :--- |")
        for k in expressions:
            lines.append(f"| `{k}` | required | A CEL expression |")
        for k, v in params.items():
            lines.append(f"| `{k}` | `{v}` | n/a |")
        lines.append("")

    if messages:
        lines.append("## Messages")
        lines.append("")
        lines.append("| Type | Message |")
        lines.append("| :--- | :--- |")
        if "pass" in messages:
            lines.append(f"| **Pass** | {messages['pass']} |")
        if "fail" in messages:
            lines.append(f"| **Fail** | {messages['fail']} |")
        lines.append("")

    lines.append("## Playbook Example")
    lines.append("")
    lines.append("```yaml")
    lines.append("rules:")
    lines.append(f"  - provider: {provider}")

    criterion_name = slug
    if "." in slug:
        criterion_name = slug.split(".", 1)[1]

    lines.append(f"    criterion: {criterion_name}")

    if params or expressions:
        lines.append("    options:")
        import yaml

        example = {**dict.fromkeys(expressions, "<CEL expression>"), **params}
        params_yaml = yaml.dump(example, default_flow_style=False).strip()
        for p_line in params_yaml.splitlines():
            lines.append(f"      {p_line}")

    lines.append("```")
    lines.append("")

    if condition:
        lines.append("## Condition")
        lines.append("")
        lines.append("```cel")
        lines.append(str(condition))
        lines.append("```")
        lines.append("")

    return "\n".join(lines)


@click.group(name="rules")
def rules_group():
    """Manage and evaluate rules."""
    pass


@rules_group.command(name="list")
@click.option(
    "-r",
    "--rules",
    "rules_path",
    help="A playbook whose rules replace the catalogue.",
)
@click.option(
    "-f",
    "--format",
    "output_format",
    type=click.Choice(["text", "markdown"], case_sensitive=False),
    default="text",
    help="Output format (default: text).",
)
@click.option(
    "-o",
    "--output",
    "output_file",
    help="Output filename for the rules list.",
)
@click.option(
    "-D",
    "--output-dir",
    "output_dir",
    type=click.Path(file_okay=False, dir_okay=True, writable=True),
    help="Directory to write individual rule markdown files (markdown format only).",
)
@click.option(
    "--index/--no-index",
    "generate_index",
    default=False,
    help="Generate an index.md file in the output directory (default: off).",
)
@click.option(
    "--filter-level",
    "filter_level",
    type=click.Choice(["info", "warning", "critical"], case_sensitive=False),
    default=None,
    help="Keep only rules at this level.",
)
@click.option(
    "--filter-provider",
    "filter_provider",
    default=None,
    help="Keep only rules whose provider matches (e.g. cve, hadolint).",
)
def list_rules(
    rules_path: str | None,
    output_format: str,
    output_file: str | None,
    output_dir: str | None = None,
    generate_index: bool = False,
    filter_level: str | None = None,
    filter_provider: str | None = None,
) -> None:
    """List the available criteria catalogue (or the resolved set for a rules file)."""

    from regis.core.domain.rules.evaluator import get_criterion_templates, resolve_rules

    analyzers = discover_analyzers()
    templates = get_criterion_templates(list(analyzers.keys()))

    declared = _declared_rules(rules_path)

    # No rules file (or a file with no rules) -> show the full catalogue
    # (discovery). With declared rules -> show exactly what they resolve to.
    final_rules = resolve_rules(templates, declared) if declared else list(templates)

    if filter_level:
        wanted_level = filter_level.lower()
        final_rules = [
            r for r in final_rules if r.get("level", "info").lower() == wanted_level
        ]
    if filter_provider:
        final_rules = [r for r in final_rules if r.get("provider") == filter_provider]

    final_rules.sort(key=lambda r: r.get("slug", ""))

    if not final_rules:
        click.echo("No rules found.")
        return

    if output_format.lower() == "markdown":
        if output_dir:
            out_root = Path(output_dir)
            out_root.mkdir(parents=True, exist_ok=True)

            for rule in final_rules:
                provider = rule.get("provider", "custom")
                slug = rule.get("slug", "unknown")

                rule_dir = out_root / provider
                rule_dir.mkdir(parents=True, exist_ok=True)

                rule_content = _render_rule_markdown(rule)
                (rule_dir / f"{slug}.md").write_text(rule_content, encoding="utf-8")

            click.echo(
                f"  ✓ {len(final_rules)} rule files written to {output_dir}", err=True
            )

            if generate_index:
                index_lines = []
                index_lines.append(
                    "| Provider | Slug | Description | Level | Tags | Parameters |"
                )
                index_lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
                for rule in final_rules:
                    provider = rule.get("provider", "custom")
                    slug = rule.get("slug", "n/a")
                    description = rule.get("description", "n/a")
                    level = rule.get("level", "info")
                    tags = ", ".join(rule.get("tags", []))
                    params = rule.get("params", {})
                    params_str = ", ".join(f"`{k}={v}`" for k, v in params.items())

                    link = f"./{provider}/{slug}.md"
                    index_lines.append(
                        f"| {provider} | [`{slug}`]({link}) | {description} | {level} | {tags} | {params_str} |"
                    )
                index_content = "\n".join(index_lines) + "\n"
                (out_root / "index.md").write_text(index_content, encoding="utf-8")
                click.echo(f"  ✓ Index file written to {output_dir}/index.md", err=True)
            return

        lines = []
        lines.append("| Provider | Slug | Description | Level | Tags | Parameters |")
        lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")

        for rule in final_rules:
            provider = rule.get("provider", "custom")
            slug = rule.get("slug", "n/a")
            description = rule.get("description", "n/a")
            level = rule.get("level", "info")
            tags = ", ".join(rule.get("tags", []))
            params = rule.get("params", {})
            params_str = ""
            if params:
                params_str = ", ".join(f"`{k}={v}`" for k, v in params.items())
            lines.append(
                f"| {provider} | `{slug}` | {description} | {level} | {tags} | {params_str} |"
            )
        content = "\n".join(lines) + "\n"
    else:
        lines = []
        for rule in final_rules:
            enabled = rule.get("enable", True)
            enabled_mark = "[x]" if enabled else "[ ]"
            params = rule.get("params", {})
            params_str = ""
            if params:
                params_str = f" ({', '.join(f'{k}={v}' for k, v in params.items())})"
            lines.append(
                f"  {enabled_mark} {rule.get('slug', 'unnamed'):25s} {rule.get('level', 'info'):8s} {rule.get('description', '')}{params_str}"
            )
        content = "\n".join(lines) + "\n"

    if output_file:
        Path(output_file).write_text(content, encoding="utf-8")
        click.echo(f"  Rules list written to {output_file}", err=True)
    else:
        click.echo(content)


@rules_group.command(name="show")
@click.argument("slug")
@click.option(
    "-r",
    "--rules",
    "rules_path",
    help="A playbook whose rules replace the catalogue.",
)
@click.option(
    "-f",
    "--format",
    "output_format",
    type=click.Choice(["json", "yaml"], case_sensitive=False),
    default="json",
    help="Output format (default: json).",
)
def show_rule(slug: str, rules_path: str | None, output_format: str) -> None:
    """Display the full definition of a specific rule."""
    import yaml

    from regis.core.domain.rules.evaluator import get_criterion_templates, resolve_rules

    analyzers = discover_analyzers()
    templates = get_criterion_templates(list(analyzers.keys()))

    declared = _declared_rules(rules_path)

    final_rules = resolve_rules(templates, declared) if declared else list(templates)
    matching_rule = next((r for r in final_rules if r.get("slug") == slug), None)

    if not matching_rule:
        raise click.ClickException(f"Rule '{slug}' not found.")

    if output_format.lower() == "yaml":
        click.echo(
            yaml.safe_dump(matching_rule, default_flow_style=False, allow_unicode=True),
            nl=False,
        )
    else:
        click.echo(json.dumps(matching_rule, indent=2))


@rules_group.command(name="evaluate")
@click.argument("input_path", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "-r",
    "--rules",
    "rules_path",
    help="A playbook whose rules to evaluate (default: the built-in playbook).",
)
@click.option(
    "-o",
    "--output",
    "output_file",
    help="Output filename for the evaluation result (JSON format).",
)
@click.option(
    "--fail",
    is_flag=True,
    default=False,
    help="Fail command execution if any rule is breached.",
)
@click.option(
    "--fail-level",
    default="critical",
    type=click.Choice(["info", "warning", "critical"], case_sensitive=False),
    help="Minimum rule level that triggers a command failure (default: critical).",
)
def eval_rules(
    input_path: str,
    rules_path: str | None,
    output_file: str | None,
    fail: bool,
    fail_level: str,
) -> None:
    """Evaluate a regis JSON report against rules."""

    from regis.core.domain.rules.evaluator import evaluate_rules

    from regis.core.application.playbook_runner import unjudged
    from regis.utils.report import validate_report

    try:
        report_data = json.loads(Path(input_path).read_text(encoding="utf-8"))
    except Exception as exc:
        raise click.ClickException(f"Failed to load report file: {exc}") from exc
    if isinstance(report_data, dict):
        report_data = unjudged(report_data)
    validate_report(report_data)

    if not rules_path:
        # as documented: without --rules, the rules of the built-in playbook
        from regis.core.application.playbook_runner import default_playbook_paths

        rules_path = next(iter(default_playbook_paths()), None)
    result = evaluate_rules(report_data, {"rules": _declared_rules(rules_path)})

    if output_file:
        Path(output_file).write_text(
            json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        click.echo(f"Evaluation report written to {output_file}", err=True)
    else:
        score = result["score"]
        click.echo(
            f"\nRules Evaluation Score: {score}% "
            f"({len(result['passed_rules'])}/{len(result['all_rules'])})"
        )
        click.echo("-" * 40)
        for r in result["rules"]:
            icon = "✅" if r["passed"] else "❌"
            if r["status"] == "incomplete":
                icon = "⚠️"
            elif r["status"] == "error":
                icon = "‼️"
            click.echo(f"{icon} [{r['slug']}] {r['message']}")

    if fail:
        breaches = breached_slugs(result["rules"], fail_level)
        if breaches:
            click.echo(
                f"\nError: Evaluation failed due to {len(breaches)} rule breaches at level '{fail_level}' or above.",
                err=True,
            )
            sys.exit(1)
