"""Pulling signed playbooks from a registry, and pushing them, through fakes of regctl and cosign."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from importlib import resources
from pathlib import Path
from typing import Any

import pytest

from regis.adapters.driven.playbook import bundle, oci
from regis.adapters.driven.playbook.oci import (
    ARTIFACT_TYPE,
    CONFIG_MEDIA_TYPE,
    LAYER_MEDIA_TYPE,
    OciPlaybookStore,
    OciReference,
    Signer,
)
from regis.core.domain.errors import (
    PlaybookError,
    RegistryError,
    ToolError,
    UntrustedPlaybookError,
)

KEY = {"key": "sha256:" + "b" * 64}


def _sha(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


class FakeRegistry:
    """Serves one playbook artifact the way regctl prints it."""

    def __init__(self, tmp_path: Path, **manifest_overrides: Any) -> None:
        src = tmp_path / "src"
        shutil.copytree(str(resources.files("regis") / "playbooks" / "default"), src)
        self.layer = bundle.pack(src)
        manifest = {
            "schemaVersion": 2,
            "mediaType": oci.MANIFEST_MEDIA_TYPE,
            "artifactType": ARTIFACT_TYPE,
            "config": {
                "mediaType": CONFIG_MEDIA_TYPE,
                "digest": _sha(b"{}"),
                "size": 2,
            },
            "layers": [
                {
                    "mediaType": LAYER_MEDIA_TYPE,
                    "digest": _sha(self.layer),
                    "size": len(self.layer),
                }
            ],
        }
        manifest.update(manifest_overrides)
        self.manifest = json.dumps(manifest).encode()
        self.digest = _sha(self.manifest)
        self.calls: list[list[str]] = []
        self.fail: str | None = None

    def __call__(self, registry: str, args: list[str]) -> bytes:
        self.calls.append(args)
        if self.fail and args[0] == self.fail:
            raise RegistryError("boom")
        if args[:2] == ["image", "digest"]:
            return (self.digest + "\n").encode()
        if args[:2] == ["manifest", "get"]:
            return self.manifest
        if args[:2] == ["blob", "get"]:
            return self.layer
        if args[:2] == ["artifact", "put"]:
            return b""
        raise AssertionError(args)


def _cosign(returncode: int = 0, stdout: str = "[]", stderr: str = ""):
    calls: list[list[str]] = []

    def run(registry: str, args: list[str]) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        return subprocess.CompletedProcess(args, returncode, stdout, stderr)

    run.calls = calls  # type: ignore[attr-defined]
    return run


def _signers(*signers: Signer, gaps: tuple[str, ...] = ()):
    return lambda: (list(signers), list(gaps))


KEY_SIGNER = Signer(KEY, ("--key", "/k.pub"))
URI = "oci://registry.example.com/playbooks/default:1.0.0"


def _store(tmp_path, registry, cosign=None, signers=None) -> OciPlaybookStore:
    return OciPlaybookStore(
        cache_dir=tmp_path / "cache",
        regctl=registry,
        cosign=cosign or _cosign(),
        signers=signers or _signers(KEY_SIGNER),
    )


# --------------------------------------------------------------------------- refs


@pytest.mark.parametrize(
    ("uri", "expected"),
    [
        ("oci://r.io/a/b:1", OciReference("r.io", "a/b", "1", None)),
        ("oci://r.io:5000/a:t", OciReference("r.io:5000", "a", "t", None)),
        (
            "oci://r.io/a@sha256:" + "c" * 64,
            OciReference("r.io", "a", None, "sha256:" + "c" * 64),
        ),
        (
            "oci://r.io/a:t@sha256:" + "c" * 64,
            OciReference("r.io", "a", "t", "sha256:" + "c" * 64),
        ),
    ],
)
def test_parse(uri, expected):
    assert OciReference.parse(uri) == expected


@pytest.mark.parametrize(
    "uri",
    [
        "https://r.io/a:1",
        "oci://r.io/a",
        "oci://r.io",
        "oci://r.io/a:",
        "oci://r.io/a@sha256:abc",
        "oci://r.io/a@md5:" + "c" * 64,
    ],
)
def test_parse_refuses(uri):
    with pytest.raises(PlaybookError):
        OciReference.parse(uri)


def test_is_oci():
    assert oci.is_oci("oci://r/a:1")
    assert not oci.is_oci("./playbook.yaml")
    assert not oci.is_oci(Path("oci:"))


# --------------------------------------------------------------------------- fetch


def test_fetch_resolves_verifies_then_pulls_by_digest(tmp_path):
    registry = FakeRegistry(tmp_path)
    cosign = _cosign()
    fetched = _store(tmp_path, registry, cosign).fetch(URI)
    assert (fetched.path / "playbook.yaml").exists()
    assert fetched.source == {"uri": URI, "digest": registry.digest, "signer": KEY}
    ref = f"registry.example.com/playbooks/default@{registry.digest}"
    assert cosign.calls == [["verify", ref, "--key", "/k.pub"]]
    # everything after the tag is read by digest
    assert registry.calls[1] == ["manifest", "get", ref, "--format", "raw-body"]
    assert registry.calls[2][:2] == ["blob", "get"]


def test_fetch_verifies_before_pulling(tmp_path):
    registry = FakeRegistry(tmp_path)
    store = _store(
        tmp_path, registry, _cosign(1, stderr="Error: no matching signatures")
    )
    with pytest.raises(UntrustedPlaybookError, match="no trusted playbook signer"):
        store.fetch(URI)
    assert [c[0] for c in registry.calls] == ["image"]


def test_fetch_by_digest_does_not_resolve(tmp_path):
    registry = FakeRegistry(tmp_path)
    uri = f"oci://registry.example.com/playbooks/default@{registry.digest}"
    _store(tmp_path, registry).fetch(uri)
    assert registry.calls[0][0] == "manifest"


def test_fetch_uses_the_cache_and_still_verifies(tmp_path):
    registry = FakeRegistry(tmp_path)
    cosign = _cosign()
    store = _store(tmp_path, registry, cosign)
    first = store.fetch(URI)
    registry.calls.clear()
    again = store.fetch(URI)
    assert again.path == first.path
    assert [c[0] for c in registry.calls] == ["image"]
    assert len(cosign.calls) == 2


def test_fetch_without_signer_is_refused(tmp_path):
    store = _store(tmp_path, FakeRegistry(tmp_path), signers=_signers())
    with pytest.raises(
        UntrustedPlaybookError, match="no playbook signer is configured"
    ):
        store.fetch(URI)


def test_fetch_unsigned_allowed_says_so(tmp_path):
    store = _store(tmp_path, FakeRegistry(tmp_path), signers=_signers())
    fetched = store.fetch(URI, allow_unsigned=True)
    assert fetched.source["signer"] is None
    assert fetched.source["unsigned_allowed"] is True


def test_fetch_reports_why_a_signer_could_not_verify(tmp_path):
    def broken(registry, args):
        raise ToolError("cosign missing")

    store = _store(
        tmp_path,
        FakeRegistry(tmp_path),
        broken,
        _signers(KEY_SIGNER, Signer({"identity": "x", "issuer": "y"}, ())),
    )
    with pytest.raises(UntrustedPlaybookError) as info:
        store.fetch(URI)
    assert "cosign missing" in str(info.value)


def test_fetch_reports_an_unexpected_cosign_failure(tmp_path):
    store = _store(
        tmp_path, FakeRegistry(tmp_path), _cosign(1, stderr="network unreachable")
    )
    with pytest.raises(UntrustedPlaybookError, match="network unreachable"):
        store.fetch(URI)


def test_fetch_names_the_keyless_subject(tmp_path):
    signer = Signer({"identity": "https://ci/.*", "issuer": "https://issuer"}, ())
    stdout = json.dumps([{"optional": {"Subject": "https://ci/release"}}])
    fetched = _store(
        tmp_path, FakeRegistry(tmp_path), _cosign(stdout=stdout), _signers(signer)
    ).fetch(URI)
    assert fetched.source["signer"] == {
        "identity": "https://ci/release",
        "issuer": "https://issuer",
    }


@pytest.mark.parametrize("stdout", ["not json", "{}", "[1]", '[{"optional": {}}]'])
def test_fetch_keeps_the_configured_identity_without_a_subject(tmp_path, stdout):
    signer = Signer({"identity": "id", "issuer": "iss"}, ())
    fetched = _store(
        tmp_path, FakeRegistry(tmp_path), _cosign(stdout=stdout), _signers(signer)
    ).fetch(URI)
    assert fetched.source["signer"] == {"identity": "id", "issuer": "iss"}


@pytest.mark.parametrize(
    ("overrides", "match"),
    [
        (
            {"artifactType": "application/vnd.oci.image.config.v1+json"},
            "not a regis playbook",
        ),
        ({"config": {"mediaType": "application/json"}}, "not a regis playbook"),
        ({"layers": []}, "exactly one layer"),
        ({"layers": [{"mediaType": "application/x-tar"}]}, "exactly one layer"),
        (
            {
                "layers": [
                    {"mediaType": LAYER_MEDIA_TYPE, "digest": "sha256:x", "size": 10**9}
                ]
            },
            "declares",
        ),
        (
            {"layers": [{"mediaType": LAYER_MEDIA_TYPE, "digest": "md5:x", "size": 1}]},
            "no sha256",
        ),
    ],
)
def test_fetch_refuses_what_is_not_a_playbook(tmp_path, overrides, match):
    with pytest.raises(PlaybookError, match=match):
        _store(tmp_path, FakeRegistry(tmp_path, **overrides)).fetch(URI)


def test_fetch_checks_the_manifest_digest(tmp_path):
    registry = FakeRegistry(tmp_path)
    uri = "oci://registry.example.com/playbooks/default@sha256:" + "0" * 64
    with pytest.raises(PlaybookError, match="manifest .* does not match"):
        _store(tmp_path, registry).fetch(uri)


def test_fetch_refuses_a_large_manifest(tmp_path, monkeypatch):
    monkeypatch.setattr(oci, "MAX_MANIFEST_BYTES", 10)
    with pytest.raises(PlaybookError, match="exceeds 10 bytes"):
        _store(tmp_path, FakeRegistry(tmp_path)).fetch(URI)


def test_fetch_refuses_a_manifest_that_is_not_json(tmp_path):
    registry = FakeRegistry(tmp_path)
    registry.manifest = b"nope"
    registry.digest = _sha(b"nope")
    with pytest.raises(PlaybookError, match="not JSON"):
        _store(tmp_path, registry).fetch(URI)


@pytest.mark.parametrize(
    "tamper", [lambda b: b + b"!", lambda b: b[:20] + bytes([b[20] ^ 1]) + b[21:]]
)
def test_fetch_checks_the_layer_digest(tmp_path, tamper):
    registry = FakeRegistry(tmp_path)
    registry.layer = tamper(registry.layer)
    with pytest.raises(PlaybookError, match="layer .* does not match"):
        _store(tmp_path, registry).fetch(URI)
    assert [p.name for p in (tmp_path / "cache").glob("*")] == []


def test_fetch_leaves_no_staging_when_extraction_fails(tmp_path, monkeypatch):
    def refuse(layer, dest):
        raise bundle.BundleError("bad tar")

    monkeypatch.setattr(bundle, "extract", refuse)
    with pytest.raises(PlaybookError, match="bad tar"):
        _store(tmp_path, FakeRegistry(tmp_path)).fetch(URI)
    assert list((tmp_path / "cache").iterdir()) == []


def test_fetch_keeps_a_copy_cached_concurrently(tmp_path, monkeypatch):
    registry = FakeRegistry(tmp_path)
    real = bundle.extract

    def race(layer, dest):
        real(layer, dest)
        (tmp_path / "cache" / registry.digest.replace(":", "-") / "x").mkdir(
            parents=True
        )

    monkeypatch.setattr(bundle, "extract", race)
    fetched = _store(tmp_path, registry).fetch(URI)
    assert (fetched.path / "x").is_dir()
    assert [p.name for p in (tmp_path / "cache").iterdir()] == [fetched.path.name]


@pytest.mark.parametrize("step", ["image", "manifest", "blob"])
def test_fetch_turns_registry_errors_into_playbook_errors(tmp_path, step):
    registry = FakeRegistry(tmp_path)
    registry.fail = step
    with pytest.raises(PlaybookError, match="boom"):
        _store(tmp_path, registry).fetch(URI)


def test_fetch_refuses_a_digest_that_is_not_sha256(tmp_path):
    registry = FakeRegistry(tmp_path)
    registry.digest = "garbage"
    with pytest.raises(PlaybookError, match="no sha256 digest"):
        _store(tmp_path, registry).fetch(URI)


# --------------------------------------------------------------------------- push


def test_push_packs_and_pushes_without_signing(tmp_path):
    registry = FakeRegistry(tmp_path)
    cosign = _cosign()
    digest = _store(tmp_path, registry, cosign).push(
        tmp_path / "src",
        URI,
        {"apiVersion": "regis.io/v1alpha1", "slug": "default", "version": "1"},
    )
    assert digest == registry.digest
    put = registry.calls[0]
    assert put[:2] == ["artifact", "put"]
    assert put[put.index("--artifact-type") + 1] == ARTIFACT_TYPE
    assert put[put.index("--file-media-type") + 1] == LAYER_MEDIA_TYPE
    assert put[-1] == "registry.example.com/playbooks/default:1.0.0"
    assert cosign.calls == []


def test_push_refuses_a_digest(tmp_path):
    with pytest.raises(PlaybookError, match="push to a tag"):
        _store(tmp_path, FakeRegistry(tmp_path)).push(
            tmp_path / "src", "oci://r.io/a@sha256:" + "c" * 64, {}
        )


def test_push_reports_a_registry_refusal(tmp_path):
    registry = FakeRegistry(tmp_path)
    registry.fail = "artifact"
    with pytest.raises(PlaybookError, match="cannot push"):
        _store(tmp_path, registry).push(tmp_path / "src", URI, {})


# --------------------------------------------------------------------------- signers


def test_playbook_signers_reads_its_own_settings(tmp_path, monkeypatch):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    pem = (
        ec.generate_private_key(ec.SECP256R1())
        .public_key()
        .public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
    )
    key = tmp_path / "k.pub"
    key.write_bytes(pem)
    monkeypatch.setenv("REGIS_PLAYBOOK_ISSUER", "https://issuer")
    monkeypatch.setenv("REGIS_PLAYBOOK_IDENTITY_REGEXP", "^https://ci/")
    monkeypatch.setenv("REGIS_PLAYBOOK_PUBLIC_KEYS", f"{key}:{tmp_path / 'missing'}")
    monkeypatch.setenv("REGIS_COSIGN_TRUSTED_ROOT", "/root.json")
    monkeypatch.setenv("REGIS_COSIGN_PUBLIC_KEYS", str(key))  # image keys: ignored here
    signers, gaps = oci.playbook_signers()
    assert signers[0].name == {"identity": "^https://ci/", "issuer": "https://issuer"}
    assert "--certificate-identity-regexp" in signers[0].args
    assert signers[0].args[-2:] == ("--trusted-root", "/root.json")
    assert set(signers[1].name) == {"key"}
    assert signers[1].args[:2] == ("--key", str(key))
    assert len(signers) == 2
    assert len(gaps) == 1


def test_playbook_signers_ignore_image_signers(monkeypatch, tmp_path):
    monkeypatch.delenv("REGIS_PLAYBOOK_ISSUER", raising=False)
    monkeypatch.delenv("REGIS_PLAYBOOK_PUBLIC_KEYS", raising=False)
    monkeypatch.setenv("REGIS_DECLARATIONS_ISSUER", "https://issuer")
    monkeypatch.setenv("REGIS_DECLARATIONS_IDENTITY", "someone")
    assert oci.playbook_signers() == ([], [])


def test_playbook_signers_exact_identity_and_ignored_tlog(monkeypatch, tmp_path):
    monkeypatch.setenv("REGIS_PLAYBOOK_ISSUER", "iss")
    monkeypatch.setenv("REGIS_PLAYBOOK_IDENTITY", "id")
    monkeypatch.delenv("REGIS_PLAYBOOK_PUBLIC_KEYS", raising=False)
    monkeypatch.delenv("REGIS_COSIGN_TRUSTED_ROOT", raising=False)
    signers, _ = oci.playbook_signers()
    assert signers[0].args == (
        "--certificate-oidc-issuer",
        "iss",
        "--certificate-identity",
        "id",
    )


def test_default_cache_dir(monkeypatch, tmp_path):
    monkeypatch.setenv("REGIS_CACHE_DIR", str(tmp_path))
    assert oci.default_cache_dir() == tmp_path / "playbooks"
    monkeypatch.delenv("REGIS_CACHE_DIR")
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    assert oci.default_cache_dir() == tmp_path / "xdg" / "regis" / "playbooks"


# --------------------------------------------------------------------------- subprocess wrappers


def test_regctl_wrapper_passes_credentials(monkeypatch):
    seen = {}

    def fake(client, args, timeout=60):
        seen["client"] = client
        return b"out"

    monkeypatch.setattr(oci, "run_regctl_bytes", fake)
    monkeypatch.setattr(oci, "resolve_credentials", lambda registry: ("u", "p"))
    assert oci._regctl("r.io", ["x"]) == b"out"
    assert (seen["client"].registry, seen["client"].username) == ("r.io", "u")


def test_cosign_wrapper_writes_and_removes_a_docker_config(monkeypatch):
    seen = {}

    def run(argv, **kwargs):
        config = Path(kwargs["env"]["DOCKER_CONFIG"])
        seen["config"] = config
        seen["exists"] = (config / "config.json").exists()
        return subprocess.CompletedProcess(argv, 0, "[]", "")

    monkeypatch.setattr(oci, "ensure_tool", lambda name: "/bin/cosign")
    monkeypatch.setattr(oci, "resolve_credentials", lambda registry: ("u", "p"))
    monkeypatch.setattr(oci.subprocess, "run", run)
    assert oci._cosign("r.io", ["verify", "x"]).returncode == 0
    assert seen["exists"] and not seen["config"].exists()


def test_cosign_wrapper_times_out(monkeypatch):
    def run(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, 120)

    monkeypatch.setattr(oci, "ensure_tool", lambda name: "/bin/cosign")
    monkeypatch.setattr(oci, "resolve_credentials", lambda registry: (None, None))
    monkeypatch.setattr(oci.subprocess, "run", run)
    with pytest.raises(ToolError, match="timed out"):
        oci._cosign("r.io", ["verify"])
