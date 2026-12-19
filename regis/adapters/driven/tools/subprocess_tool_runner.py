"""SubprocessToolRunner — ToolRunner backed by external scanner subprocesses."""

from __future__ import annotations

import base64
import binascii
import json
import os
import re
import shutil
import subprocess  # nosec B404
from collections.abc import Sequence
from typing import Any

from regis.adapters.driven.tools.public_keys import (
    DECLARATIONS_ENV_VAR as DECLARATIONS_KEYS,
)
from regis.adapters.driven.tools.public_keys import ignore_tlog, trusted_public_keys
from regis.core.domain.errors import RegistryError, ToolError
from regis.core.model.image_reference import ImageReference
from regis.core.ports.tool_runner import ToolResult, ToolRunner
from regis.adapters.driven.tools.grype import run_grype
from regis.adapters.driven.tools.resolver import ensure_tool, find_tool
from regis.adapters.driven.tools.regctl import _temp_docker_config, run_regctl_copy
from regis.adapters.driven.tools.syft import run_syft
from regis.adapters.driven.tools.trufflehog import run_trufflehog

#: Arguments that make a tool print its version; ``--version`` unless listed.
_VERSION_ARGS: dict[str, tuple[str, ...]] = {"cosign": ("version",)}
#: Seconds allowed to a version command: it only prints a line.
_VERSION_TIMEOUT = 10
_VERSION_RE = re.compile(r"\d+\.\d+\.\d+[0-9A-Za-z.+-]*")

#: cosign errors that mean "no acceptable signature", not "could not verify".
_COSIGN_NO_MATCH = ("no matching", "no signatures found", "no valid bundles exist")

# The signer whose attestations carry the operator's declarations (ADR local/0023):
# an operating setting, like REGIS_COSIGN_TRUSTED_ROOT. The identity is exact, or a
# regular expression when the signer is a workflow whose ref varies.
DECLARATIONS_IDENTITY = "REGIS_DECLARATIONS_IDENTITY"
DECLARATIONS_IDENTITY_REGEXP = "REGIS_DECLARATIONS_IDENTITY_REGEXP"
DECLARATIONS_ISSUER = "REGIS_DECLARATIONS_ISSUER"
# What cosign verify-attestation says when the image simply has no matching
# attestation: none at all (v2 and v3 layouts), or none of the requested type.
_ATTESTATION_NO_MATCH = (
    *_COSIGN_NO_MATCH,
    "none of the attestations matched",
    "no valid bundles",
)
# Among those, what cosign says when an attestation of the type IS there but does not
# verify for this signer: another key or identity, or a trust root that does not cover
# it (no SCT, log entry unknown to the trusted root). Worth a gap when no signer verifies.
_ATTESTATION_REJECTED = (
    "failed to verify",
    "none of the expected identities matched",
    "no matching CertificateIdentity",
)


def _statements(
    stdout: str, predicate_type: str, digest: str | None
) -> list[dict[str, Any]]:
    """Decode the in-toto statements of the DSSE envelopes ``cosign verify-attestation`` prints.

    Keeps a statement only for *predicate_type* and, when *digest* is known, only
    when it names that digest among its subjects.
    """
    statements: list[dict[str, Any]] = []
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            envelope = json.loads(line)
            statement = json.loads(base64.b64decode(envelope["payload"]))
        except (ValueError, KeyError, TypeError, binascii.Error):
            continue
        if not isinstance(statement, dict):
            continue
        if statement.get("predicateType") != predicate_type:
            continue
        if digest is not None:
            hexdigest = digest.removeprefix("sha256:")
            subjects = statement.get("subject") or []
            if not any(
                isinstance(s, dict)
                and (s.get("digest") or {}).get("sha256") == hexdigest
                for s in subjects
            ):
                continue
        statements.append(statement)
    return statements


class SubprocessToolRunner(ToolRunner):
    """Runs external scanners as subprocesses.

    Registry credentials live here (injected by the composition root in P3), so
    the core never sees a password. The ``ImageReference`` carries no creds; this
    adapter builds the full ``registry/repo:tag`` string and injects auth per tool.
    """

    def __init__(
        self,
        username: str | None = None,
        password: str | None = None,
        timeout: int = 300,
    ) -> None:
        self._username = username
        self._password = password
        # Seconds allowed to syft, grype, trufflehog and the regctl image copy:
        # an environment property (image size, link speed), set by --tool-timeout.
        self._timeout = timeout
        self._versions: dict[str, str | None] = {}
        self._invoked: set[str] = set()

    def tool_invoked(self, tool: str) -> bool:
        return tool in self._invoked

    def tool_version(self, tool: str) -> str | None:
        """Ask the *tool* binary that runs for its version, once per runner.

        The version comes from the binary, not from the manifest pin: a tool on
        the PATH wins over the pin, and the report must name what ran.
        """
        if tool not in self._versions:
            self._versions[tool] = self._probe_version(tool)
        return self._versions[tool]

    @staticmethod
    def _probe_version(tool: str) -> str | None:
        try:
            binary = find_tool(tool)
            if binary is None:
                return None
            proc = subprocess.run(  # nosec B603
                [binary, *_VERSION_ARGS.get(tool, ("--version",))],
                capture_output=True,
                text=True,
                check=False,
                timeout=_VERSION_TIMEOUT,
            )
        # A report goes without a version rather than fail on one.
        except Exception:  # noqa: BLE001
            return None
        match = _VERSION_RE.search(f"{proc.stdout}\n{proc.stderr}")
        return match.group(0) if match else None

    @staticmethod
    def _full_ref(image: ImageReference) -> str:
        # Digests join with ``@``, tags with ``:`` (mirrors regctl.image_ref).
        separator = "@" if image.tag.startswith("sha256:") else ":"
        return f"{image.registry}/{image.repository}{separator}{image.tag}"

    def scan_vulnerabilities(self, image: ImageReference) -> dict[str, Any]:
        self._invoked.add("grype")
        return run_grype(
            self._full_ref(image),
            self._username,
            self._password,
            image.platform,
            timeout=self._timeout,
        )

    def generate_sbom(self, image: ImageReference) -> dict[str, Any]:
        self._invoked.add("syft")
        return run_syft(
            self._full_ref(image),
            self._username,
            self._password,
            image.platform,
            timeout=self._timeout,
        )

    def export_layout(self, image: ImageReference, dest_dir: str) -> bool:
        """Copy *image* into a local OCI layout at *dest_dir*; return success.

        A failed export (network/auth) returns ``False`` so the caller falls
        back to a direct remote scan instead of aborting the run.

        Multi-arch images are always narrowed to a single platform: the
        explicitly requested one, or ``"local"`` (regctl resolves it to the
        host OS/arch). This is required because syft and grype cannot consume
        an OCI image *index* from an oci-dir; they need a single manifest.
        """
        try:
            run_regctl_copy(
                self._full_ref(image),
                dest_dir,
                image.registry,
                self._username,
                self._password,
                image.platform or "local",
                timeout=self._timeout,
            )
            return True
        except (RegistryError, ToolError):
            return False

    def generate_sbom_from_layout(self, dest_dir: str) -> dict[str, Any]:
        """Run syft against a local OCI layout (no pull, no creds, no platform)."""
        self._invoked.add("syft")
        return run_syft(f"oci-dir:{dest_dir}", timeout=self._timeout)

    def scan_vulnerabilities_from_layout(self, dest_dir: str) -> dict[str, Any]:
        """Run grype against a local OCI layout (no pull, no creds, no platform)."""
        self._invoked.add("grype")
        return run_grype(f"oci-dir:{dest_dir}", timeout=self._timeout)

    def scan_secrets(self, image: ImageReference) -> list[dict[str, Any]]:
        self._invoked.add("trufflehog")
        return run_trufflehog(
            self._full_ref(image), self._username, self._password, timeout=self._timeout
        )

    def lint_dockerfile(self, dockerfile: str) -> list[dict[str, Any]]:
        self._invoked.add("hadolint")
        binary = ensure_tool("hadolint")
        proc = subprocess.run(  # nosec B603
            [binary, "-f", "json", "-"],
            input=dockerfile,
            capture_output=True,
            text=True,
            check=False,
        )
        stdout = proc.stdout.strip()
        if not stdout:
            return []
        try:
            issues: list[dict[str, Any]] = json.loads(stdout)
        except json.JSONDecodeError as exc:
            raise ToolError(f"hadolint produced invalid JSON: {exc}") from exc
        return issues

    def audit_image(self, image: ImageReference) -> dict[str, Any]:
        self._invoked.add("dockle")
        binary = ensure_tool("dockle")
        env = os.environ.copy()
        if self._username and self._password:
            env["DOCKER_USER"] = self._username
            env["DOCKER_PASSWORD"] = self._password
        proc = subprocess.run(  # nosec B603
            [binary, "-f", "json", self._full_ref(image)],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
        if not proc.stdout.strip():
            raise ToolError(f"dockle produced no output. stderr: {proc.stderr}")
        # dockle may print log lines on stdout before its JSON document: start
        # at the first "{" and ignore whatever follows the document.
        start = proc.stdout.find("{")
        try:
            if start < 0:
                raise json.JSONDecodeError("no JSON object", proc.stdout, 0)
            report: dict[str, Any]
            report, _ = json.JSONDecoder().raw_decode(proc.stdout, start)
        except json.JSONDecodeError as exc:
            raise ToolError(
                f"dockle produced invalid JSON: {exc} (exit code {proc.returncode})."
                f" stdout: {proc.stdout[:500]!r} stderr: {proc.stderr[:500]!r}"
            ) from exc
        return report

    def verify_signature(
        self, image: ImageReference, *, identity: str, issuer: str
    ) -> bool:
        args = ["--certificate-identity", identity, "--certificate-oidc-issuer", issuer]
        trusted_root = os.environ.get("REGIS_COSIGN_TRUSTED_ROOT")
        if trusted_root:
            args += ["--trusted-root", trusted_root]
        return self._cosign_verify(image, args)

    def verify_key_signatures(
        self, image: ImageReference
    ) -> tuple[list[str], list[str]]:
        keys, gaps = trusted_public_keys()
        flags = ["--insecure-ignore-tlog=true"] if ignore_tlog() else []
        trusted_root = os.environ.get("REGIS_COSIGN_TRUSTED_ROOT")
        if trusted_root and not flags:
            flags = ["--trusted-root", trusted_root]
        verified: list[str] = []
        for key in keys:
            # One key failing to verify must not lose the keys that did.
            try:
                if self._cosign_verify(image, ["--key", key.path, *flags]):
                    verified.append(key.fingerprint)
            except ToolError as exc:
                gaps.append(f"key {key.fingerprint}: {exc}")
        return verified, gaps

    def _cosign_verify(self, image: ImageReference, args: list[str]) -> bool:
        """Run ``cosign verify`` on *image*; False when no signature matches."""
        self._invoked.add("cosign")
        binary = ensure_tool("cosign")
        env = os.environ.copy()
        config_dir = None
        if self._username and self._password:
            config_dir = _temp_docker_config(
                _Credentials(image.registry, self._username, self._password)
            )
            env["DOCKER_CONFIG"] = config_dir
        try:
            proc = subprocess.run(  # nosec B603
                [binary, "verify", self._full_ref(image), *args],
                capture_output=True,
                text=True,
                check=False,
                env=env,
            )
        finally:
            if config_dir:
                shutil.rmtree(config_dir, ignore_errors=True)
        if proc.returncode == 0:
            return True
        if any(marker in proc.stderr for marker in _COSIGN_NO_MATCH):
            return False
        raise ToolError(f"cosign verify failed: {proc.stderr.strip()[-500:]}")

    def verified_attestations(
        self, image: ImageReference, predicate_type: str
    ) -> tuple[list[dict[str, Any]], list[str]]:
        signers: list[tuple[str, list[str]]] = []
        issuer = os.environ.get(DECLARATIONS_ISSUER, "")
        identity = os.environ.get(DECLARATIONS_IDENTITY, "")
        identity_regexp = os.environ.get(DECLARATIONS_IDENTITY_REGEXP, "")
        trusted_root = os.environ.get("REGIS_COSIGN_TRUSTED_ROOT")
        root = ["--trusted-root", trusted_root] if trusted_root else []
        if issuer and (identity or identity_regexp):
            name = identity or identity_regexp
            flag = (
                "--certificate-identity"
                if identity
                else "--certificate-identity-regexp"
            )
            signers.append(
                (name, ["--certificate-oidc-issuer", issuer, flag, name, *root])
            )
        keys, gaps = trusted_public_keys(DECLARATIONS_KEYS)
        tlog = ["--insecure-ignore-tlog=true"] if ignore_tlog() else root
        signers += [(key.fingerprint, ["--key", key.path, *tlog]) for key in keys]
        statements: list[dict[str, Any]] = []
        rejected: list[str] = []
        for name, args in signers:
            # One signer failing to verify must not lose what the others signed.
            try:
                found, rejection = self._cosign_attestations(
                    image, predicate_type, args
                )
            except ToolError as exc:
                gaps.append(f"signer {name}: {exc}")
                continue
            statements += found
            if rejection:
                rejected.append(f"signer {name}: {rejection}")
        if not statements:
            # An attestation that no trusted signer signed is not one, but the
            # operator must see it was there: a wrong key looks like no attestation.
            gaps += rejected
        return statements, gaps

    def _cosign_attestations(
        self, image: ImageReference, predicate_type: str, args: list[str]
    ) -> tuple[list[dict[str, Any]], str | None]:
        """Run ``cosign verify-attestation`` on *image*; empty when none matches.

        Also return why cosign rejected an attestation of the type that is
        present but that this signer did not sign, else None.
        """
        self._invoked.add("cosign")
        binary = ensure_tool("cosign")
        argv = [
            binary,
            "verify-attestation",
            self._full_ref(image),
            "--type",
            predicate_type,
            *args,
        ]
        env = os.environ.copy()
        config_dir = None
        if self._username and self._password:
            config_dir = _temp_docker_config(
                _Credentials(image.registry, self._username, self._password)
            )
            env["DOCKER_CONFIG"] = config_dir
        try:
            proc = subprocess.run(  # nosec B603
                argv, capture_output=True, text=True, check=False, env=env
            )
        finally:
            if config_dir:
                shutil.rmtree(config_dir, ignore_errors=True)
        if proc.returncode != 0:
            if any(marker in proc.stderr for marker in _ATTESTATION_NO_MATCH):
                if any(marker in proc.stderr for marker in _ATTESTATION_REJECTED):
                    reason = proc.stderr.strip().splitlines()[-1][-300:]
                    return [], f"attestation present but not verified: {reason}"
                return [], None
            raise ToolError(
                f"cosign verify-attestation failed: {proc.stderr.strip()[-500:]}"
            )
        digest = image.tag if image.tag.startswith("sha256:") else None
        return _statements(proc.stdout, predicate_type, digest), None

    def run(
        self, tool: str, args: Sequence[str], *, timeout: int | None = None
    ) -> ToolResult:
        self._invoked.add(tool)
        binary = ensure_tool(tool)
        try:
            proc = subprocess.run(  # nosec B603
                [binary, *args],
                capture_output=True,
                text=True,
                check=False,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired as exc:
            raise ToolError(f"{tool} timed out after {timeout}s") from exc
        return ToolResult(
            stdout=proc.stdout, stderr=proc.stderr, exit_code=proc.returncode
        )


class _Credentials:
    """Registry credentials in the shape ``_temp_docker_config`` reads."""

    def __init__(self, registry: str, username: str, password: str) -> None:
        self.registry = registry
        self.username: str | None = username
        self.password: str | None = password
