"""CookiecutterPresentationRenderer — renders a playbook's presentation templates."""

from __future__ import annotations

from importlib import resources
from typing import Any

import click

from regis.core.model.report import Report
from regis.core.ports.presentation_renderer import PresentationRenderer
from regis.utils.report import format_output_path


def escape_jinja(obj: Any) -> Any:
    """Recursively escape Jinja brackets in dictionary values.

    Cookiecutter recursively evaluates extra_context using Jinja2 before
    template processing. If the context contains strings like '{{ variable }}',
    it will throw UndefinedErrors unless those variables are in the global scope.
    We wrap such strings in {% raw %}...{% endraw %} so they are passed verbatim.
    """
    if isinstance(obj, dict):
        return {k: escape_jinja(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [escape_jinja(v) for v in obj]
    elif isinstance(obj, str):
        if "{{" in obj or "{%" in obj:
            return f"{{% raw %}}{obj}{{% endraw %}}"
        return obj
    return obj


def render_presentation_templates(
    report: dict[str, Any],
    output_dir_template: str | None,
    *,
    allow_remote: bool = False,
) -> None:
    """Execute Cookiecutter templates surfaced by playbook presentation directives.

    Cookiecutter hooks never run (``accept_hooks=False``): a playbook, possibly
    fetched over https, must not execute code on the machine that renders it.
    A template given by remote ``url`` (git or zip URL) is also refused unless
    ``allow_remote`` is set, because Cookiecutter renders its files with an
    unsandboxed Jinja environment. Packaged and local templates always render.
    """
    playbooks = report.get("playbooks", [])
    valid_templates = []
    for pb in playbooks:
        for tmpl in pb.get("templates", []):
            if tmpl not in valid_templates:
                valid_templates.append(tmpl)

    if valid_templates:
        try:
            from cookiecutter.main import cookiecutter
            from cookiecutter.config import BUILTIN_ABBREVIATIONS
            from cookiecutter.repository import (
                expand_abbreviations,
                is_repo_url,
                is_zip_file,
            )
        except ImportError:
            click.echo(
                "  Warning: cookiecutter not found. Cannot evaluate presentation templates.",
                err=True,
            )
        else:
            for tmpl_def in valid_templates:
                tmpl_url = tmpl_def.get("url")
                tmpl_pkg = tmpl_def.get("package")
                tmpl_dir = tmpl_def.get("directory")
                label = tmpl_url or tmpl_pkg
                expanded = (
                    expand_abbreviations(tmpl_url, BUILTIN_ABBREVIATIONS)
                    if tmpl_url and not tmpl_pkg
                    else ""
                )
                remote = bool(expanded) and (
                    is_repo_url(expanded)
                    or (is_zip_file(expanded) and "://" in expanded)
                )
                if remote and not allow_remote:
                    click.echo(
                        f"  Warning: skipping remote presentation template '{label}': "
                        "pass --allow-remote-templates to render it.",
                        err=True,
                    )
                    continue
                click.echo(f"  Rendering presentation template: {label}...", err=True)
                try:
                    out_dir = format_output_path(
                        output_dir_template or ".", report, "json"
                    )
                    out_dir.mkdir(parents=True, exist_ok=True)

                    kwargs = {
                        "no_input": True,
                        "extra_context": {"regis": escape_jinja(report)},
                        "output_dir": str(out_dir),
                        "overwrite_if_exists": True,
                        "accept_hooks": False,
                    }

                    if tmpl_pkg:
                        # Packaged template: resolve to a local path so Cookiecutter
                        # renders in-place (no git clone / network access).
                        base = resources.files(tmpl_pkg)
                        template_arg = str(base / tmpl_dir) if tmpl_dir else str(base)
                    else:
                        template_arg = tmpl_url
                        if tmpl_dir:
                            kwargs["directory"] = tmpl_dir

                    cookiecutter(template_arg, **kwargs)
                except Exception as exc:
                    click.echo(
                        f"  Warning: Failed to render template '{label}': {exc}",
                        err=True,
                    )


class CookiecutterPresentationRenderer(PresentationRenderer):
    """Renders presentation templates with Cookiecutter.

    Constructor-configured with the output-dir template (mirrors FileReportSink).
    """

    def __init__(self, *, output_dir_template: str, allow_remote: bool = False) -> None:
        self._output_dir_template = output_dir_template
        self._allow_remote = allow_remote

    def render(self, report: Report) -> None:
        render_presentation_templates(
            report.payload, self._output_dir_template, allow_remote=self._allow_remote
        )
