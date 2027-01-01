"""Presentation-template rendering must stay local (no remote clone).

Regression coverage for the CI slowdown where the default playbook referenced
the regis repo by git URL, so every ``regis analyze`` cloned the whole repo
(~25s per test on CI). Templates are now resolved from the installed package.
"""

from importlib import resources
from pathlib import Path

import cookiecutter.main as _cc_main
import cookiecutter.repository as _cc_repo
import pytest
import yaml

from regis.adapters.driven.report.presentation_renderer import (
    render_presentation_templates,
)


def test_packaged_template_resolved_to_local_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A ``package`` template is passed to Cookiecutter as a local path, never cloned."""
    seen: list[str] = []
    monkeypatch.setattr(
        _cc_main, "cookiecutter", lambda template, **kw: seen.append(str(template))
    )

    report = {
        "request": {
            "registry": "registry-1.docker.io",
            "repository": "library/nginx",
            "tag": "latest",
            "digest": "latest",
        },
        "playbooks": [
            {
                "templates": [
                    {"package": "regis", "directory": "cookiecutters/mr-evidence"}
                ]
            }
        ],
    }

    render_presentation_templates(report, str(tmp_path))

    assert len(seen) == 1, "expected exactly one template render"
    template_arg = seen[0]
    assert not _cc_repo.is_repo_url(template_arg), (
        f"packaged template must resolve to a local path, got a repo URL: {template_arg!r}"
    )
    assert template_arg.endswith("cookiecutters/mr-evidence")
    assert Path(template_arg).is_dir()


def test_mr_evidence_renders_with_v4_playbook_result(tmp_path: Path) -> None:
    """The packaged mr-evidence template renders against a v4 playbook result.

    Regression for the v4 schema bump (#703) that dropped ``passed_scorecards`` /
    ``total_scorecards`` from the playbook result: the template still referenced
    them, so Cookiecutter's StrictUndefined aborted the render with
    ``'dict object' has no attribute 'passed_scorecards'``.
    """
    report = {
        "request": {
            "registry": "registry-1.docker.io",
            "repository": "library/busybox",
            "tag": "latest",
            "digest": "sha256:fd8d9aa",
            "timestamp": "2026-06-09",
        },
        "playbooks": [
            {
                "playbook_name": "regis",
                "score": 69,
                "templates": [
                    {"package": "regis", "directory": "cookiecutters/mr-evidence"}
                ],
            },
            {"playbook_name": "second", "score": 42, "tier": "Gold"},
        ],
        "results": {},
    }

    render_presentation_templates(report, str(tmp_path))

    produced = list(tmp_path.rglob("SECURITY_EVIDENCE.md"))
    assert produced, "mr-evidence template failed to produce SECURITY_EVIDENCE.md"
    text = produced[0].read_text(encoding="utf-8")
    assert "library/busybox" in text
    assert "69%" in text
    assert "42%" in text and text.count("**Tier**: `Gold`") == 1


def test_default_playbook_templates_are_packaged() -> None:
    """The shipped default playbook must not clone a remote template."""
    pb_path = resources.files("regis") / "playbooks" / "default" / "playbook.yaml"
    playbook = yaml.safe_load(pb_path.read_text(encoding="utf-8"))
    templates = playbook["spec"]["presentation"].get("templates", [])
    assert templates, "default playbook should surface at least one template"
    for tmpl in templates:
        assert "url" not in tmpl, (
            f"default playbook template uses a remote url ({tmpl.get('url')!r}); "
            "use a packaged template to avoid a git clone on every analyze"
        )
        assert tmpl.get("package"), "expected a packaged template reference"


def _report_with(template: dict) -> dict:
    return {
        "request": {
            "registry": "registry-1.docker.io",
            "repository": "library/nginx",
            "tag": "latest",
            "digest": "latest",
        },
        "playbooks": [{"templates": [template]}],
    }


def test_hooks_never_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Every Cookiecutter call disables hooks, packaged or remote."""
    calls: list[dict] = []
    monkeypatch.setattr(
        _cc_main, "cookiecutter", lambda template, **kw: calls.append(kw)
    )

    render_presentation_templates(
        _report_with({"package": "regis", "directory": "cookiecutters/mr-evidence"}),
        str(tmp_path),
    )
    render_presentation_templates(
        _report_with({"url": "https://github.com/my-org/evidence-template"}),
        str(tmp_path),
        allow_remote=True,
    )

    assert len(calls) == 2
    assert all(kw["accept_hooks"] is False for kw in calls)


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/my-org/evidence-template",
        "gh:my-org/evidence-template",
        "git+https://example.com/repo.git",
        "https://example.com/template.zip",
    ],
)
def test_remote_template_refused_by_default(
    url: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A template named by remote URL is skipped unless remote templates are allowed."""
    seen: list[str] = []
    monkeypatch.setattr(
        _cc_main, "cookiecutter", lambda template, **kw: seen.append(str(template))
    )

    render_presentation_templates(_report_with({"url": url}), str(tmp_path))

    assert seen == []
    assert "--allow-remote-templates" in capsys.readouterr().err


def test_remote_template_rendered_when_allowed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[str] = []
    monkeypatch.setattr(
        _cc_main, "cookiecutter", lambda template, **kw: seen.append(str(template))
    )
    url = "https://github.com/my-org/evidence-template"

    render_presentation_templates(
        _report_with({"url": url}), str(tmp_path), allow_remote=True
    )

    assert seen == [url]


def test_local_path_template_rendered_by_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A local directory named by ``url`` is not remote: it renders without opt-in."""
    seen: list[str] = []
    monkeypatch.setattr(
        _cc_main, "cookiecutter", lambda template, **kw: seen.append(str(template))
    )
    local = tmp_path / "my-template"
    local.mkdir()

    render_presentation_templates(
        _report_with({"url": str(local)}), str(tmp_path / "out")
    )

    assert seen == [str(local)]
