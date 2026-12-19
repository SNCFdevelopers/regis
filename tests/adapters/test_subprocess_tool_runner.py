"""SubprocessToolRunner delegates to scanner wrappers and raises ToolError."""

import base64
import json
from types import SimpleNamespace

import pytest

from regis.adapters.driven.tools import subprocess_tool_runner as mod
from regis.adapters.driven.tools.public_keys import PublicKey
from regis.adapters.driven.tools.subprocess_tool_runner import SubprocessToolRunner
from regis.core.domain.errors import RegistryError, ToolError
from regis.core.model.image_reference import ImageReference
from regis.core.ports.tool_runner import ToolResult, ToolRunner

IMAGE = ImageReference(
    registry="docker.io", repository="library/nginx", tag="1.27", platform="linux/amd64"
)


def test_is_a_tool_runner() -> None:
    assert isinstance(SubprocessToolRunner(), ToolRunner)


def test_full_ref_uses_at_separator_for_digest(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_run_grype(image, username, password, platform, timeout):
        captured["image"] = image
        return {"matches": []}

    monkeypatch.setattr(mod, "run_grype", fake_run_grype)
    digest_image = ImageReference(
        registry="docker.io",
        repository="library/nginx",
        tag="sha256:" + "a" * 64,
        platform="linux/amd64",
    )
    SubprocessToolRunner().scan_vulnerabilities(digest_image)
    assert captured["image"] == f"docker.io/library/nginx@sha256:{'a' * 64}"


def test_scan_vulnerabilities_delegates_to_grype(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_run_grype(image, username, password, platform, timeout):
        captured.update(
            image=image, username=username, password=password, platform=platform
        )
        return {"matches": []}

    monkeypatch.setattr(mod, "run_grype", fake_run_grype)
    runner = SubprocessToolRunner("alice", "s3cret")
    assert runner.scan_vulnerabilities(IMAGE) == {"matches": []}
    assert captured == {
        "image": "docker.io/library/nginx:1.27",
        "username": "alice",
        "password": "s3cret",
        "platform": "linux/amd64",
    }


def test_generate_sbom_delegates_to_syft(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_run_syft(image, username, password, platform, timeout):
        captured.update(
            image=image, username=username, password=password, platform=platform
        )
        return {"bomFormat": "CycloneDX"}

    monkeypatch.setattr(mod, "run_syft", fake_run_syft)
    runner = SubprocessToolRunner("alice", "s3cret")
    assert runner.generate_sbom(IMAGE) == {"bomFormat": "CycloneDX"}
    assert captured == {
        "image": "docker.io/library/nginx:1.27",
        "username": "alice",
        "password": "s3cret",
        "platform": "linux/amd64",
    }


def test_scan_secrets_delegates_to_trufflehog_without_platform(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_run_trufflehog(image, username, password, timeout=300):
        captured.update(image=image, username=username, password=password)
        return [{"DetectorName": "AWS"}]

    monkeypatch.setattr(mod, "run_trufflehog", fake_run_trufflehog)
    assert SubprocessToolRunner("u", "p").scan_secrets(IMAGE) == [
        {"DetectorName": "AWS"}
    ]
    assert captured == {
        "image": "docker.io/library/nginx:1.27",
        "username": "u",
        "password": "p",
    }


def test_scanner_raises_tool_error_directly(monkeypatch) -> None:
    def boom(*args, **kwargs):
        raise ToolError("grype failed: boom")

    monkeypatch.setattr(mod, "run_grype", boom)
    with pytest.raises(ToolError) as exc_info:
        SubprocessToolRunner().scan_vulnerabilities(IMAGE)
    assert "grype failed: boom" in str(exc_info.value)


def test_lint_dockerfile_parses_issue_list(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_run(cmd, **kwargs):
        captured["cmd"] = cmd
        captured["input"] = kwargs.get("input")
        return SimpleNamespace(stdout='[{"code": "DL3008"}]', stderr="", returncode=1)

    monkeypatch.setattr(mod, "ensure_tool", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    assert SubprocessToolRunner().lint_dockerfile("FROM scratch") == [
        {"code": "DL3008"}
    ]
    assert captured["cmd"] == ["/usr/bin/hadolint", "-f", "json", "-"]
    assert captured["input"] == "FROM scratch"


def test_lint_dockerfile_empty_output_is_empty_list(monkeypatch) -> None:
    monkeypatch.setattr(mod, "ensure_tool", lambda name: "/usr/bin/hadolint")
    monkeypatch.setattr(
        mod.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(stdout="  \n", stderr="", returncode=0),
    )
    assert SubprocessToolRunner().lint_dockerfile("FROM scratch") == []


def test_lint_dockerfile_invalid_json_raises_tool_error(monkeypatch) -> None:
    monkeypatch.setattr(mod, "ensure_tool", lambda name: "/usr/bin/hadolint")
    monkeypatch.setattr(
        mod.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(stdout="not json", stderr="", returncode=0),
    )
    with pytest.raises(ToolError):
        SubprocessToolRunner().lint_dockerfile("FROM scratch")


def test_lint_dockerfile_missing_tool_raises_tool_error(monkeypatch) -> None:
    def boom(name):
        raise ToolError("hadolint not available")

    monkeypatch.setattr(mod, "ensure_tool", boom)
    with pytest.raises(ToolError):
        SubprocessToolRunner().lint_dockerfile("FROM scratch")


def test_audit_image_parses_report_and_injects_creds(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_run(cmd, **kwargs):
        captured["cmd"] = cmd
        captured["env"] = kwargs.get("env")
        return SimpleNamespace(
            stdout='{"summary": {"fatal": 0}, "details": []}', stderr="", returncode=0
        )

    monkeypatch.setattr(mod, "ensure_tool", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    result = SubprocessToolRunner("alice", "s3cret").audit_image(IMAGE)
    assert result == {"summary": {"fatal": 0}, "details": []}
    assert captured["cmd"] == [
        "/usr/bin/dockle",
        "-f",
        "json",
        "docker.io/library/nginx:1.27",
    ]
    assert captured["env"]["DOCKER_USER"] == "alice"
    assert captured["env"]["DOCKER_PASSWORD"] == "s3cret"


def test_audit_image_no_creds_omits_docker_env(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_run(cmd, **kwargs):
        captured["env"] = kwargs.get("env")
        return SimpleNamespace(stdout='{"summary": {}}', stderr="", returncode=0)

    monkeypatch.setattr(mod, "ensure_tool", lambda name: "/usr/bin/dockle")
    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    SubprocessToolRunner().audit_image(IMAGE)
    assert "DOCKER_USER" not in captured["env"]
    assert "DOCKER_PASSWORD" not in captured["env"]


def test_audit_image_no_output_raises_tool_error(monkeypatch) -> None:
    monkeypatch.setattr(mod, "ensure_tool", lambda name: "/usr/bin/dockle")
    monkeypatch.setattr(
        mod.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(
            stdout="", stderr="connection refused", returncode=1
        ),
    )
    with pytest.raises(ToolError) as exc_info:
        SubprocessToolRunner().audit_image(IMAGE)
    assert "connection refused" in str(exc_info.value)


def test_audit_image_missing_tool_raises_tool_error(monkeypatch) -> None:
    def boom(name):
        raise ToolError("dockle not available")

    monkeypatch.setattr(mod, "ensure_tool", boom)
    with pytest.raises(ToolError) as exc_info:
        SubprocessToolRunner().audit_image(IMAGE)
    assert "dockle not available" in str(exc_info.value)


def test_audit_image_invalid_json_raises_tool_error(monkeypatch) -> None:
    monkeypatch.setattr(mod, "ensure_tool", lambda name: "/usr/bin/dockle")
    monkeypatch.setattr(
        mod.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(
            stdout="2026 not json", stderr="pull failed", returncode=3
        ),
    )
    with pytest.raises(ToolError) as exc_info:
        SubprocessToolRunner().audit_image(IMAGE)
    message = str(exc_info.value)
    assert "exit code 3" in message
    assert "2026 not json" in message
    assert "pull failed" in message


def test_audit_image_skips_log_lines_before_the_json(monkeypatch) -> None:
    monkeypatch.setattr(mod, "ensure_tool", lambda name: "/usr/bin/dockle")
    monkeypatch.setattr(
        mod.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(
            stdout='2026/12/08 10:00:00 pulling image\n{"details": []}\n',
            stderr="",
            returncode=0,
        ),
    )
    assert SubprocessToolRunner().audit_image(IMAGE) == {"details": []}


def test_run_returns_tool_result_with_exit_code(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_run(cmd, **kwargs):
        captured["cmd"] = cmd
        captured["timeout"] = kwargs.get("timeout")
        return SimpleNamespace(stdout="out", stderr="err", returncode=3)

    monkeypatch.setattr(mod, "ensure_tool", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    result = SubprocessToolRunner().run("cosign", ["version"], timeout=5)
    assert result == ToolResult(stdout="out", stderr="err", exit_code=3)
    assert captured["cmd"] == ["/usr/bin/cosign", "version"]
    assert captured["timeout"] == 5


def test_run_missing_tool_raises_tool_error(monkeypatch) -> None:
    def boom(name):
        raise ToolError("cosign not available")

    monkeypatch.setattr(mod, "ensure_tool", boom)
    with pytest.raises(ToolError) as exc_info:
        SubprocessToolRunner().run("cosign", ["version"])
    assert "cosign not available" in str(exc_info.value)


def test_run_timeout_raises_tool_error(monkeypatch) -> None:
    monkeypatch.setattr(mod, "ensure_tool", lambda name: "/usr/bin/cosign")

    def boom(*a, **k):
        raise mod.subprocess.TimeoutExpired(cmd="cosign", timeout=5)

    monkeypatch.setattr(mod.subprocess, "run", boom)
    with pytest.raises(ToolError) as exc_info:
        SubprocessToolRunner().run("cosign", ["version"], timeout=5)
    assert "cosign timed out" in str(exc_info.value)


def test_export_layout_delegates_to_regctl_copy(monkeypatch):
    captured = {}

    def fake_copy(src_ref, dest_dir, registry, username, password, platform, timeout):
        captured.update(
            src_ref=src_ref,
            dest_dir=dest_dir,
            registry=registry,
            username=username,
            password=password,
            platform=platform,
        )

    monkeypatch.setattr(mod, "run_regctl_copy", fake_copy)
    ok = SubprocessToolRunner("alice", "s3cret").export_layout(IMAGE, "/tmp/lay")
    assert ok is True
    assert captured == {
        "src_ref": "docker.io/library/nginx:1.27",
        "dest_dir": "/tmp/lay",
        "registry": "docker.io",
        "username": "alice",
        "password": "s3cret",
        "platform": "linux/amd64",
    }


def test_export_layout_defaults_to_local_platform_when_none(monkeypatch):
    # A multi-arch image with no explicit platform must export a SINGLE platform
    # ("local" -> host arch), else regctl writes an OCI index that syft/grype
    # cannot read from an oci-dir. Verified to match the no-platform remote scan.
    captured = {}

    def fake_copy(src_ref, dest_dir, registry, username, password, platform, timeout):
        captured["platform"] = platform

    monkeypatch.setattr(mod, "run_regctl_copy", fake_copy)
    no_platform = ImageReference(
        registry="docker.io", repository="library/debian", tag="12-slim"
    )
    SubprocessToolRunner().export_layout(no_platform, "/tmp/lay")
    assert captured["platform"] == "local"


@pytest.mark.parametrize("exc_cls", [RegistryError, ToolError])
def test_export_layout_returns_false_on_failure(monkeypatch, exc_cls):
    def boom(*a, **k):
        raise exc_cls("regctl exploded")

    monkeypatch.setattr(mod, "run_regctl_copy", boom)
    assert SubprocessToolRunner().export_layout(IMAGE, "/tmp/lay") is False


def test_generate_sbom_from_layout_runs_syft_on_oci_dir(monkeypatch):
    captured = {}

    def fake_run_syft(image, timeout):
        captured["image"] = image
        return {"bomFormat": "CycloneDX"}

    monkeypatch.setattr(mod, "run_syft", fake_run_syft)
    result = SubprocessToolRunner("u", "p").generate_sbom_from_layout("/tmp/lay")
    assert result == {"bomFormat": "CycloneDX"}
    assert captured["image"] == "oci-dir:/tmp/lay"


def test_scan_vulnerabilities_from_layout_runs_grype_on_oci_dir(monkeypatch):
    captured = {}

    def fake_run_grype(image, timeout):
        captured["image"] = image
        return {"matches": []}

    monkeypatch.setattr(mod, "run_grype", fake_run_grype)
    result = SubprocessToolRunner("u", "p").scan_vulnerabilities_from_layout("/tmp/lay")
    assert result == {"matches": []}
    assert captured["image"] == "oci-dir:/tmp/lay"


SIGNED = ImageReference(registry="ghcr.io", repository="o/r", tag="sha256:" + "b" * 64)


def _fake_cosign(monkeypatch, returncode: int, stderr: str = "") -> dict:
    captured: dict = {}

    def fake_run(args, **kwargs):
        captured["args"] = args
        captured["env"] = kwargs["env"]
        config = kwargs["env"].get("DOCKER_CONFIG")
        if config:
            with open(f"{config}/config.json", encoding="utf-8") as handle:
                captured["config"] = handle.read()
        return SimpleNamespace(returncode=returncode, stdout="", stderr=stderr)

    monkeypatch.setattr(mod, "ensure_tool", lambda name: f"/bin/{name}")
    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    return captured


def test_verify_signature_true_on_success(monkeypatch) -> None:
    captured = _fake_cosign(monkeypatch, 0)
    monkeypatch.delenv("REGIS_COSIGN_TRUSTED_ROOT", raising=False)
    assert SubprocessToolRunner().verify_signature(SIGNED, identity="i", issuer="s")
    assert captured["args"] == [
        "/bin/cosign",
        "verify",
        f"ghcr.io/o/r@sha256:{'b' * 64}",
        "--certificate-identity",
        "i",
        "--certificate-oidc-issuer",
        "s",
    ]
    assert "config" not in captured


@pytest.mark.parametrize(
    "stderr",
    [
        "Error: no matching attestations: no matching CertificateIdentity found",
        "Error: no signatures found",
    ],
)
def test_verify_signature_false_when_nothing_matches(monkeypatch, stderr) -> None:
    _fake_cosign(monkeypatch, 1, stderr)
    assert not SubprocessToolRunner().verify_signature(SIGNED, identity="i", issuer="s")


def test_verify_signature_other_failure_is_tool_error(monkeypatch) -> None:
    _fake_cosign(monkeypatch, 1, "Error: getting trusted root: dial tcp: timeout")
    with pytest.raises(ToolError, match="trusted root"):
        SubprocessToolRunner().verify_signature(SIGNED, identity="i", issuer="s")


def test_verify_signature_passes_credentials_and_trusted_root(monkeypatch) -> None:
    captured = _fake_cosign(monkeypatch, 0)
    monkeypatch.setenv("REGIS_COSIGN_TRUSTED_ROOT", "/etc/root.json")
    runner = SubprocessToolRunner(username="u", password="p")
    assert runner.verify_signature(SIGNED, identity="i", issuer="s")
    assert captured["args"][-2:] == ["--trusted-root", "/etc/root.json"]
    assert '"ghcr.io"' in captured["config"]


def _keys(monkeypatch, *paths: str, gaps: tuple[str, ...] = ()) -> None:
    keys = [PublicKey(p, f"sha256:{n:064x}") for n, p in enumerate(paths)]
    monkeypatch.setattr(mod, "trusted_public_keys", lambda: (keys, list(gaps)))


def _scripted_cosign(monkeypatch, outcomes: dict[str, tuple[int, str]]) -> list:
    """cosign whose exit code and stderr depend on the --key it is given."""
    calls: list[list[str]] = []

    def fake_run(args, **kwargs):
        calls.append(args)
        code, stderr = outcomes[args[args.index("--key") + 1]]
        return SimpleNamespace(returncode=code, stdout="", stderr=stderr)

    monkeypatch.setattr(mod, "ensure_tool", lambda name: f"/bin/{name}")
    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    return calls


def test_verify_key_signatures_checks_the_log_by_default(monkeypatch) -> None:
    monkeypatch.delenv("REGIS_COSIGN_KEY_IGNORE_TLOG", raising=False)
    monkeypatch.delenv("REGIS_COSIGN_TRUSTED_ROOT", raising=False)
    _keys(monkeypatch, "/k/a.pub")
    calls = _scripted_cosign(monkeypatch, {"/k/a.pub": (0, "")})
    runner = SubprocessToolRunner()
    assert runner.verify_key_signatures(SIGNED) == (["sha256:" + "0" * 64], [])
    assert calls == [
        ["/bin/cosign", "verify", f"ghcr.io/o/r@sha256:{'b' * 64}", "--key", "/k/a.pub"]
    ]
    assert runner.tool_invoked("cosign")


def test_verify_key_signatures_uses_the_private_trust_root(monkeypatch) -> None:
    monkeypatch.delenv("REGIS_COSIGN_KEY_IGNORE_TLOG", raising=False)
    monkeypatch.setenv("REGIS_COSIGN_TRUSTED_ROOT", "/etc/root.json")
    _keys(monkeypatch, "/k/a.pub")
    calls = _scripted_cosign(monkeypatch, {"/k/a.pub": (0, "")})
    SubprocessToolRunner().verify_key_signatures(SIGNED)
    assert calls[0][-2:] == ["--trusted-root", "/etc/root.json"]


def test_verify_key_signatures_can_waive_the_log(monkeypatch) -> None:
    monkeypatch.setenv("REGIS_COSIGN_KEY_IGNORE_TLOG", "true")
    monkeypatch.setenv("REGIS_COSIGN_TRUSTED_ROOT", "/etc/root.json")
    _keys(monkeypatch, "/k/a.pub")
    calls = _scripted_cosign(monkeypatch, {"/k/a.pub": (0, "")})
    SubprocessToolRunner().verify_key_signatures(SIGNED)
    assert calls[0][-1] == "--insecure-ignore-tlog=true"
    assert "--trusted-root" not in calls[0]


@pytest.mark.parametrize(
    "stderr",
    [
        "Error: no matching signatures: invalid signature when validating ASN.1",
        "Error: no valid bundles exist in registry",
    ],
)
def test_verify_key_signatures_rotation(monkeypatch, stderr) -> None:
    _keys(monkeypatch, "/k/old.pub", "/k/new.pub")
    _scripted_cosign(monkeypatch, {"/k/old.pub": (1, stderr), "/k/new.pub": (0, "")})
    assert SubprocessToolRunner().verify_key_signatures(SIGNED) == (
        ["sha256:" + "0" * 63 + "1"],
        [],
    )


def test_a_failing_key_is_a_gap_and_keeps_the_others(monkeypatch) -> None:
    _keys(monkeypatch, "/k/a.pub", "/k/b.pub", gaps=("public key /k/c.pub unusable",))
    _scripted_cosign(
        monkeypatch,
        {"/k/a.pub": (1, "Error: GET https://ghcr.io: 503"), "/k/b.pub": (0, "")},
    )
    verified, gaps = SubprocessToolRunner().verify_key_signatures(SIGNED)
    assert verified == ["sha256:" + "0" * 63 + "1"]
    assert gaps[0] == "public key /k/c.pub unusable"
    assert gaps[1].startswith("key sha256:" + "0" * 64)
    assert "503" in gaps[1]


def test_verify_key_signatures_without_keys_runs_nothing(monkeypatch) -> None:
    _keys(monkeypatch)
    monkeypatch.setattr(mod.subprocess, "run", lambda *a, **k: pytest.fail("ran"))
    runner = SubprocessToolRunner()
    assert runner.verify_key_signatures(SIGNED) == ([], [])
    assert not runner.tool_invoked("cosign")


def test_tool_timeout_reaches_every_scanner(monkeypatch) -> None:
    seen: list[tuple[str, int]] = []

    def record(name):
        def fake(*args, timeout, **kwargs):
            seen.append((name, timeout))
            return [] if name == "trufflehog" else {}

        return fake

    for name in ("grype", "syft", "trufflehog", "regctl_copy"):
        monkeypatch.setattr(mod, f"run_{name}", record(name))
    runner = SubprocessToolRunner(timeout=900)
    runner.scan_vulnerabilities(IMAGE)
    runner.generate_sbom(IMAGE)
    runner.scan_secrets(IMAGE)
    runner.export_layout(IMAGE, "/tmp/layout")
    runner.generate_sbom_from_layout("/tmp/layout")
    runner.scan_vulnerabilities_from_layout("/tmp/layout")
    assert seen == [
        ("grype", 900),
        ("syft", 900),
        ("trufflehog", 900),
        ("regctl_copy", 900),
        ("syft", 900),
        ("grype", 900),
    ]


def _envelope(statement: dict) -> str:
    payload = base64.b64encode(json.dumps(statement).encode()).decode()
    return json.dumps(
        {"payloadType": "application/vnd.in-toto+json", "payload": payload}
    )


_PTYPE = "https://regis.dev/predicate/declarations/v1"


def _declarations(sha: str = "b" * 64, ptype: str = _PTYPE) -> dict:
    return {
        "predicateType": ptype,
        "subject": [{"name": "o/r", "digest": {"sha256": sha}}],
        "predicate": {"analyzers": {"endoflife": {"product": "nodejs"}}},
    }


def _signer_env(monkeypatch, **extra: str) -> None:
    monkeypatch.setenv(mod.DECLARATIONS_ISSUER, "https://issuer")
    for var in (
        mod.DECLARATIONS_IDENTITY,
        mod.DECLARATIONS_IDENTITY_REGEXP,
        mod.DECLARATIONS_KEYS,
        "REGIS_COSIGN_TRUSTED_ROOT",
        "REGIS_COSIGN_KEY_IGNORE_TLOG",
    ):
        monkeypatch.delenv(var, raising=False)
    for key, value in extra.items():
        monkeypatch.setenv(key, value)


def test_verified_attestations_without_signer_runs_nothing(monkeypatch) -> None:
    _signer_env(monkeypatch)
    monkeypatch.delenv(mod.DECLARATIONS_ISSUER)
    monkeypatch.setattr(mod.subprocess, "run", lambda *a, **k: pytest.fail("ran"))
    runner = SubprocessToolRunner()
    assert runner.verified_attestations(SIGNED, _PTYPE) == ([], [])
    assert not runner.tool_invoked("cosign")


def test_verified_attestations_keeps_statements_for_the_digest(monkeypatch) -> None:
    _signer_env(
        monkeypatch,
        REGIS_DECLARATIONS_IDENTITY_REGEXP="^https://github.com/o/",
        REGIS_COSIGN_TRUSTED_ROOT="/root.json",
    )
    good = _declarations()
    stdout = "\n".join(
        [
            "Verification for ghcr.io/o/r --",
            _envelope(good),
            _envelope(_declarations(sha="c" * 64)),  # another digest
            _envelope(_declarations(ptype="https://other/v1")),
            '{"payload": "not base64!"}',
        ]
    )
    captured: dict = {}

    def fake_run(args, **kwargs):
        captured["args"] = args
        return SimpleNamespace(returncode=0, stdout=stdout, stderr="")

    monkeypatch.setattr(mod, "ensure_tool", lambda name: f"/bin/{name}")
    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    runner = SubprocessToolRunner()
    assert runner.verified_attestations(SIGNED, _PTYPE) == ([good], [])
    assert captured["args"] == [
        "/bin/cosign",
        "verify-attestation",
        f"ghcr.io/o/r@sha256:{'b' * 64}",
        "--type",
        _PTYPE,
        "--certificate-oidc-issuer",
        "https://issuer",
        "--certificate-identity-regexp",
        "^https://github.com/o/",
        "--trusted-root",
        "/root.json",
    ]
    assert runner.tool_invoked("cosign")


def test_verified_attestations_exact_identity_and_credentials(monkeypatch) -> None:
    _signer_env(monkeypatch, REGIS_DECLARATIONS_IDENTITY="ops@example.org")
    captured = _fake_cosign(monkeypatch, 0)
    runner = SubprocessToolRunner(username="u", password="p")
    assert runner.verified_attestations(SIGNED, _PTYPE) == ([], [])
    assert captured["args"][-2:] == ["--certificate-identity", "ops@example.org"]
    assert '"ghcr.io"' in captured["config"]


@pytest.mark.parametrize(
    "stderr",
    [
        "Error: no matching attestations: none verified",
        "Error: none of the attestations matched the predicate type",
        "Error: no valid bundles exist in registry",
    ],
)
def test_verified_attestations_none_found_is_empty(monkeypatch, stderr) -> None:
    _signer_env(monkeypatch, REGIS_DECLARATIONS_IDENTITY="ops@example.org")
    _fake_cosign(monkeypatch, 1, stderr)
    assert SubprocessToolRunner().verified_attestations(SIGNED, _PTYPE) == ([], [])


_REJECTED = (
    "Error: no matching attestations: failed to verify signature: could not verify "
    "envelope: accepted signatures do not match threshold, Found: 0, Expected 1"
)


@pytest.mark.parametrize(
    "stderr",
    [
        _REJECTED,
        # Seen on a real keyless run: another identity, no CT log, foreign trust root.
        "Error: no matching attestations: failed to verify certificate identity: no "
        'matching CertificateIdentity found, last error: expected SAN value "a", got "b"',
        "Error: no matching attestations: failed to verify signed certificate "
        "timestamp: only able to verify 0 SCT entries; unable to meet threshold of 1",
        "Error: no matching attestations: failed to verify log inclusion: not enough "
        "verified log entries from transparency log: 0 < 1",
    ],
)
def test_verified_attestations_says_when_no_signer_signed_it(
    monkeypatch, stderr
) -> None:
    # A wrong key must not look like no attestation at all (seen on a real run).
    _signer_env(monkeypatch, REGIS_DECLARATIONS_IDENTITY="ops@example.org")
    _fake_cosign(monkeypatch, 1, stderr)
    statements, gaps = SubprocessToolRunner().verified_attestations(SIGNED, _PTYPE)
    assert statements == []
    assert gaps == [
        "signer ops@example.org: attestation present but not verified: "
        + stderr.splitlines()[-1]
    ]


def test_verified_attestations_rejection_is_quiet_when_another_signer_verified(
    monkeypatch,
) -> None:
    _signer_env(monkeypatch, REGIS_DECLARATIONS_IDENTITY="ops@example.org")
    monkeypatch.setattr(
        mod,
        "trusted_public_keys",
        lambda env_var: ([PublicKey("/k/ops.pub", "sha256:" + "a" * 64)], []),
    )
    good = _declarations()

    def fake_run(args, **kwargs):
        if "/k/ops.pub" in args:
            return SimpleNamespace(returncode=0, stdout=_envelope(good), stderr="")
        return SimpleNamespace(returncode=1, stdout="", stderr=_REJECTED)

    monkeypatch.setattr(mod, "ensure_tool", lambda name: f"/bin/{name}")
    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    assert SubprocessToolRunner().verified_attestations(SIGNED, _PTYPE) == (
        [good],
        [],
    )


def test_verified_attestations_other_failure_is_a_gap(monkeypatch) -> None:
    _signer_env(monkeypatch, REGIS_DECLARATIONS_IDENTITY="ops@example.org")
    _fake_cosign(monkeypatch, 1, "Error: GET https://ghcr.io: 503")
    statements, gaps = SubprocessToolRunner().verified_attestations(SIGNED, _PTYPE)
    assert statements == []
    assert len(gaps) == 1 and gaps[0].startswith("signer ops@example.org:")
    assert "503" in gaps[0]


def test_verified_attestations_tries_each_declarations_key(monkeypatch) -> None:
    # Only the declarations keys: image-signing keys must not declare for the operator.
    _signer_env(
        monkeypatch,
        REGIS_COSIGN_PUBLIC_KEYS="/k/image.pub",
        REGIS_COSIGN_KEY_IGNORE_TLOG="true",
    )
    monkeypatch.delenv(mod.DECLARATIONS_ISSUER)
    keys = [
        PublicKey("/k/ops.pub", "sha256:" + "a" * 64),
        PublicKey("/k/broken.pub", "sha256:" + "c" * 64),
    ]
    seen: list[str] = []

    def fake_keys(env_var):
        seen.append(env_var)
        return list(keys), ["public key /k/gone.pub unusable: missing"]

    good = _declarations()
    calls: list[list[str]] = []

    def fake_run(args, **kwargs):
        calls.append(args)
        if "/k/ops.pub" in args:
            return SimpleNamespace(returncode=0, stdout=_envelope(good), stderr="")
        return SimpleNamespace(returncode=1, stdout="", stderr="Error: 503")

    monkeypatch.setattr(mod, "trusted_public_keys", fake_keys)
    monkeypatch.setattr(mod, "ensure_tool", lambda name: f"/bin/{name}")
    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    statements, gaps = SubprocessToolRunner().verified_attestations(SIGNED, _PTYPE)
    assert seen == [mod.DECLARATIONS_KEYS]
    assert statements == [good]
    assert calls[0][-3:] == ["--key", "/k/ops.pub", "--insecure-ignore-tlog=true"]
    assert gaps[0] == "public key /k/gone.pub unusable: missing"
    assert gaps[1].startswith(f"signer sha256:{'c' * 64}:")


def test_verified_attestations_keys_check_the_log_by_default(monkeypatch) -> None:
    _signer_env(monkeypatch, REGIS_COSIGN_TRUSTED_ROOT="/root.json")
    monkeypatch.delenv(mod.DECLARATIONS_ISSUER)
    monkeypatch.setattr(
        mod,
        "trusted_public_keys",
        lambda env_var: ([PublicKey("/k/ops.pub", "sha256:" + "a" * 64)], []),
    )
    captured = _fake_cosign(monkeypatch, 0)
    SubprocessToolRunner().verified_attestations(SIGNED, _PTYPE)
    assert captured["args"][-4:] == [
        "--key",
        "/k/ops.pub",
        "--trusted-root",
        "/root.json",
    ]


def test_statements_on_a_tag_keep_every_subject() -> None:
    line = _envelope(_declarations(sha="c" * 64))
    assert mod._statements(line, _PTYPE, None) == [_declarations(sha="c" * 64)]
    assert mod._statements(_envelope(["not", "a", "dict"]), _PTYPE, None) == []
