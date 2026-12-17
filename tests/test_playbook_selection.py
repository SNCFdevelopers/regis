"""Which analyzers a playbook reads (openspec change playbook-driven-analyzer-selection)."""

from __future__ import annotations

import pytest

from regis.core.domain.playbook.selection import analyzers_read_by


def _playbook(**spec: object) -> dict:
    return {"apiVersion": "regis.io/v1alpha1", "kind": "Playbook", "spec": spec}


def test_enabled_rule_provider_is_read() -> None:
    playbook = _playbook(rules=[{"provider": "oci", "criterion": "user-blacklist"}])
    assert analyzers_read_by([playbook]) == {"oci"}


def test_core_provider_is_not_an_analyzer() -> None:
    playbook = _playbook(
        rules=[{"provider": "core", "criterion": "registry-domain-whitelist"}]
    )
    assert analyzers_read_by([playbook]) == set()


def test_disabled_rule_does_not_count() -> None:
    playbook = _playbook(
        rules=[
            {"provider": "cve", "criterion": "cve-count", "enable": False},
            {
                "provider": "oci",
                "enable": False,
                "messages": {"fail": "${results.size.mb}"},
            },
            {"provider": "oci", "criterion": "user-blacklist"},
        ]
    )
    assert analyzers_read_by([playbook]) == {"oci"}


@pytest.mark.parametrize(
    "spec",
    [
        {"badges": [{"slug": "b", "condition": {"var": "results.size.total_bytes"}}]},
        {"links": [{"label": "l", "url": "https://x.test/{{ results.size.id }}"}]},
        {"tiers": [{"name": "Gold", "condition": {"!!": [{"var": "results.size"}]}}]},
        {"rules": [{"provider": "oci", "messages": {"fail": "${results.size.mb}"}}]},
    ],
)
def test_reference_anywhere_in_the_playbook_is_read(spec: dict) -> None:
    assert "size" in analyzers_read_by([_playbook(**spec)])


def test_declared_analyzers_are_read() -> None:
    assert analyzers_read_by([_playbook(analyzers=["popularity"])]) == {"popularity"}


def test_criterion_template_can_pull_another_analyzer() -> None:
    playbook = _playbook(rules=[{"provider": "cve", "criterion": "fix-available"}])
    criteria = {
        "cve": [
            {"slug": "fix-available", "condition": {"var": "results.sbom.total"}},
            {"slug": "cve-count", "condition": {"var": "results.secrets.total"}},
        ]
    }
    assert analyzers_read_by([playbook], criteria) == {"cve", "sbom"}


def test_legacy_rule_key_finds_its_template() -> None:
    playbook = _playbook(rules=[{"provider": "cve", "rule": "fix-available"}])
    criteria = {
        "cve": [{"slug": "fix-available", "condition": {"var": "results.sbom.x"}}]
    }
    assert analyzers_read_by([playbook], criteria) == {"cve", "sbom"}


def test_union_over_playbooks_and_normalized_shape() -> None:
    first = _playbook(rules=[{"provider": "oci"}])
    # The loader flattens ``spec`` onto the top level and keeps ``spec`` too.
    second = {"rules": [{"provider": "cve"}], "analyzers": ["size"]}
    assert analyzers_read_by([first, second]) == {"oci", "cve", "size"}


def test_empty_playbook_reads_nothing() -> None:
    assert analyzers_read_by([_playbook()]) == set()


def test_default_playbook_reads_eight_analyzers() -> None:
    from importlib import resources

    from regis.core.domain.playbook.loader import load_playbook

    default = load_playbook(str(resources.files("regis") / "playbooks" / "default"))
    assert analyzers_read_by([default]) == {
        "cve",
        "dockle",
        "freshness",
        "hadolint",
        "oci",
        "sbom",
        "scorecarddev",
        "secrets",
    }
