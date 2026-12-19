"""A playbook is read from a local path; no URL is fetched by the loader."""

from __future__ import annotations

import pytest
import responses

from regis.core.domain.errors import PlaybookError
from regis.core.domain.playbook.engine import load_playbook


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com/playbook.yaml",
        "http://example.com/playbook.yaml",
        "oci://registry.example.com/playbooks/default:1.0.0",
    ],
)
@responses.activate
def test_load_playbook_refuses_a_url(url):
    """https:// brings no integrity nor publisher; oci:// is pulled before loading."""
    with pytest.raises(PlaybookError, match="regis playbook push"):
        load_playbook(url)
    assert not responses.calls


def test_bundle_without_yaml_loads_its_json(tmp_path):
    import json
    from importlib import resources

    import yaml

    text = (
        resources.files("regis") / "playbooks" / "default" / "playbook.yaml"
    ).read_text()
    (tmp_path / "playbook.json").write_text(json.dumps(yaml.safe_load(text)))
    assert load_playbook(tmp_path)["kind"] == "Playbook"
