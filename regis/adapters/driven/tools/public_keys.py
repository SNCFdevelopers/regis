"""Public keys the operator trusts for key-based cosign signatures.

A key-based signature (``cosign sign --key``, ``kms://``, ``hashivault://``)
carries no certificate, so it names no signer: regis can only try the keys it
was given. The operator lists their PEM files in ``REGIS_COSIGN_PUBLIC_KEYS``,
separated like ``PATH``. Verification reads these files only; it never calls
the KMS that holds the private key.

A key is named by its fingerprint, ``sha256:`` and the hex digest of its DER
SubjectPublicKeyInfo, so a report names the key without carrying it.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

from cryptography.hazmat.primitives import serialization

from regis.core.domain.errors import ToolError

ENV_VAR = "REGIS_COSIGN_PUBLIC_KEYS"


@dataclass(frozen=True)
class PublicKey:
    """A trusted public key: where cosign reads it, and the name a report uses."""

    path: str
    fingerprint: str


def fingerprint(pem: bytes) -> str:
    """Return ``sha256:<hex>`` of the DER SubjectPublicKeyInfo of a PEM public key.

    Raises ValueError when *pem* is not a PEM public key.
    """
    key = serialization.load_pem_public_key(pem)
    der = key.public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return "sha256:" + hashlib.sha256(der).hexdigest()


def trusted_public_keys() -> list[PublicKey]:
    """Load the keys listed in ``REGIS_COSIGN_PUBLIC_KEYS``; none when unset.

    Raises ToolError when a listed file cannot be read or holds no public key:
    the operator asked for that key, so a check without it is incomplete.
    """
    keys: list[PublicKey] = []
    for path in filter(None, os.environ.get(ENV_VAR, "").split(os.pathsep)):
        try:
            keys.append(PublicKey(path, fingerprint(Path(path).read_bytes())))
        except (OSError, ValueError) as exc:
            raise ToolError(f"public key {path} unusable: {exc}") from exc
    return keys
