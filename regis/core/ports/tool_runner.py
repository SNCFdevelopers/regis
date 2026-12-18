"""ToolRunner port — execution of external scanners (capability-oriented)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from regis.core.model.image_reference import ImageReference


@dataclass(frozen=True)
class ToolResult:
    """Generic result of running a tool via the escape hatch."""

    stdout: str
    stderr: str
    exit_code: int


class ToolRunner(ABC):
    """Port for running external scanners.

    Capability methods return parsed output; ``run`` is a generic escape hatch
    for plugin-supplied tools. Registry inspection (regctl) is NOT here — it is a
    second ImageInspector (see RegctlImageInspector, P2b-2).
    """

    @abstractmethod
    def scan_vulnerabilities(self, image: ImageReference) -> dict[str, Any]:
        """Scan *image* for vulnerabilities (e.g. grype)."""

    @abstractmethod
    def generate_sbom(self, image: ImageReference) -> dict[str, Any]:
        """Generate an SBOM for *image* (e.g. syft)."""

    @abstractmethod
    def scan_secrets(self, image: ImageReference) -> list[dict[str, Any]]:
        """Scan *image* for embedded secrets (e.g. trufflehog); one dict per finding."""

    @abstractmethod
    def lint_dockerfile(self, dockerfile: str) -> list[dict[str, Any]]:
        """Lint a Dockerfile *contents* string (e.g. hadolint); one dict per issue."""

    @abstractmethod
    def audit_image(self, image: ImageReference) -> dict[str, Any]:
        """Audit *image* for best practices (e.g. dockle)."""

    @abstractmethod
    def verify_signature(
        self, image: ImageReference, *, identity: str, issuer: str
    ) -> bool:
        """Return whether *image* carries a valid signature by *identity* from *issuer*.

        False when no signature matches; ToolError when verification cannot run.
        """

    def verify_key_signatures(
        self, image: ImageReference
    ) -> tuple[list[str], list[str]]:
        """Return the fingerprints of the trusted keys that signed *image*, and gaps.

        Which keys are trusted is the runner's configuration, never the core's.
        A key that could not be loaded or checked is a gap, and never hides the
        keys that verified. Not abstract: a runner that knows no key verifies
        none.
        """
        return [], []

    def verified_attestations(
        self, image: ImageReference, predicate_type: str
    ) -> tuple[list[dict[str, Any]], list[str]]:
        """Return the in-toto statements of *predicate_type* on *image* that cosign verified.

        Which signers are trusted (an identity, public keys) is the runner's
        configuration, never the core's. Also return one gap per signer that
        could not be checked: the others are still tried. Empty when no signer
        is configured or no attestation verifies. Not abstract: a runner that
        trusts no signer verifies nothing.
        """
        return [], []

    def tool_version(self, tool: str) -> str | None:
        """Return the version of the *tool* binary that runs, or None when unknown.

        Never raises and never fetches a tool: a report records the version when
        it can be read, and goes without it otherwise. Not abstract, so a runner
        that cannot tell keeps working.
        """
        return None

    def tool_invoked(self, tool: str) -> bool:
        """Say whether *tool* was called during this run, even if the call failed.

        An analyzer may skip its tool: no signature to check, no build history
        to lint. Not abstract: a runner that cannot tell answers True, so the
        tool an analyzer declares is named.
        """
        return True

    @abstractmethod
    def run(
        self, tool: str, args: Sequence[str], *, timeout: int | None = None
    ) -> ToolResult:
        """Escape hatch: run an arbitrary resolved tool with *args*."""
