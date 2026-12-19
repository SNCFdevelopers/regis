"""Tests du schéma Playbook v1alpha1 (enveloppe Kubernetes)."""

from __future__ import annotations

import importlib.resources
import json

import jsonschema
import pytest
from referencing import Registry, Resource


def _load_schema() -> dict:
    pkg = importlib.resources.files("regis.schemas.playbook.v1alpha1")
    return json.loads(pkg.joinpath("playbook.schema.json").read_text(encoding="utf-8"))


def _validator() -> jsonschema.Draft202012Validator:
    schema = _load_schema()
    registry = Registry().with_resources(
        [(schema["$id"], Resource.from_contents(schema))]
    )
    return jsonschema.Draft202012Validator(schema, registry=registry)


VALID = {
    "apiVersion": "regis.io/v1alpha1",
    "kind": "Playbook",
    "metadata": {
        "name": "default",
        "title": "RegiS Default Playbook",
        "labels": {"app.kubernetes.io/version": "1.0.0"},
    },
    "spec": {
        "rules": [
            {"provider": "cve", "rule": "cve-count", "slug": "x", "level": "info"}
        ]
    },
}


def test_valid_envelope_passes() -> None:
    _validator().validate(VALID)


def test_missing_kind_fails() -> None:
    doc = {k: v for k, v in VALID.items() if k != "kind"}
    with pytest.raises(jsonschema.ValidationError):
        _validator().validate(doc)


def test_bad_metadata_name_fails() -> None:
    doc = {**VALID, "metadata": {**VALID["metadata"], "name": "Invalid Name"}}
    with pytest.raises(jsonschema.ValidationError):
        _validator().validate(doc)


def test_missing_version_label_fails() -> None:
    doc = {**VALID, "metadata": {**VALID["metadata"], "labels": {}}}
    with pytest.raises(jsonschema.ValidationError):
        _validator().validate(doc)


def test_non_semver_version_label_fails() -> None:
    doc = {
        **VALID,
        "metadata": {
            **VALID["metadata"],
            "labels": {"app.kubernetes.io/version": "1.2"},
        },
    }
    with pytest.raises(jsonschema.ValidationError):
        _validator().validate(doc)


def test_additional_property_in_spec_fails() -> None:
    doc = {**VALID, "spec": {**VALID["spec"], "pages": []}}
    with pytest.raises(jsonschema.ValidationError):
        _validator().validate(doc)


def test_criterion_key_allowed_on_rule_entry() -> None:
    """The `criterion` key is accepted alongside the legacy `rule` key."""
    doc = {
        **VALID,
        "spec": {
            "rules": [
                {
                    "provider": "cve",
                    "criterion": "cve-count",
                    "slug": "x",
                    "level": "info",
                }
            ]
        },
    }
    _validator().validate(doc)


def _signed_by(signers: list) -> dict:
    doc = json.loads(json.dumps(VALID))
    doc["spec"]["rules"] = [
        {
            "provider": "provenance",
            "criterion": "signed-by",
            "options": {"signers": signers},
        }
    ]
    return doc


@pytest.mark.parametrize(
    "signer",
    [
        {"identity": "https://example/wf.yml@refs/heads/main", "issuer": "https://i"},
        {"key": "sha256:" + "0a" * 32},
    ],
)
def test_signed_by_accepts_pairs_and_key_fingerprints(signer) -> None:
    _validator().validate(_signed_by([signer]))


@pytest.mark.parametrize(
    "signer",
    [
        {"key": "sha256:" + "0A" * 32},
        {"key": "0a" * 32},
        {"key": "sha256:abc"},
        {"identity": "https://example/wf.yml"},
        {"key": "sha256:" + "0a" * 32, "identity": "x"},
    ],
)
def test_signed_by_rejects_malformed_signers(signer) -> None:
    with pytest.raises(jsonschema.ValidationError):
        _validator().validate(_signed_by([signer]))


def _rule(provider: str, criterion: str, options: dict) -> dict:
    doc = json.loads(json.dumps(VALID))
    doc["spec"]["rules"] = [
        {"provider": provider, "criterion": criterion, "options": options}
    ]
    return doc


def test_options_of_a_criterion_are_accepted() -> None:
    _validator().validate(
        _rule(
            "cve",
            "cve-count-by-package",
            {"level": "high", "fix": "available", "min_epss": 0.5, "max_count": 0},
        )
    )


@pytest.mark.parametrize(
    "options",
    [
        {"min_epss": "high"},  # read with float(): failed halfway through an evaluation
        {"min_epss": 2},
        {"fix": "sometimes"},
        {"max_count": -1},
        {"max_cuont": 0},  # an unknown option was silently ignored
    ],
)
def test_wrong_or_unknown_options_are_refused(options: dict) -> None:
    with pytest.raises(jsonschema.ValidationError):
        _validator().validate(_rule("cve", "cve-count-by-package", options))
