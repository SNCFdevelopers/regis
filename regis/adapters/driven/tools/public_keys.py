"""Public keys the operator trusts for key-based cosign signatures.

A key-based signature (``cosign sign --key``, ``kms://``, ``hashivault://``)
carries no certificate, so it names no signer: regis can only try the keys it
was given. The operator lists their PEM files in ``REGIS_COSIGN_PUBLIC_KEYS``,
separated like ``PATH``. Verification reads these files only; it never calls
the KMS that holds the private key.

``cosign sign --key`` uploads to the transparency log by default, and the log
entry proves when a signature was made: regis checks it, so a key that leaked
cannot sign anew unnoticed once the log is watched. A signer that writes no
entry (``--tlog-upload=false``, an air-gapped KMS signer) needs
``REGIS_COSIGN_KEY_IGNORE_TLOG=true``.

A key is named by its fingerprint, ``sha256:`` and the hex digest of its DER
SubjectPublicKeyInfo, so a report names the key without carrying it.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

from cryptography.hazmat.primitives import serialization

ENV_VAR = "REGIS_COSIGN_PUBLIC_KEYS"
#: The keys trusted to sign the operator's declarations attestation (ADR local/0023).
#: Kept apart from ENV_VAR: a key trusted to sign images, a producer's included,
#: must not be able to declare for the operator.
DECLARATIONS_ENV_VAR = "REGIS_DECLARATIONS_PUBLIC_KEYS"
#: Set to ``1`` or ``true`` only when the signer writes no transparency-log entry.
IGNORE_TLOG_ENV_VAR = "REGIS_COSIGN_KEY_IGNORE_TLOG"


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


def trusted_public_keys(
    env_var: str = ENV_VAR,
) -> tuple[list[PublicKey], list[str]]:
    """Load the keys listed in *env_var* (``REGIS_COSIGN_PUBLIC_KEYS``); none when unset.

    Return the usable keys and one gap per listed file that cannot be read or
    holds no public key: the operator asked for that key, so a check without it
    is incomplete, but the other keys are still tried.
    """
    keys: list[PublicKey] = []
    gaps: list[str] = []
    for path in filter(None, os.environ.get(env_var, "").split(os.pathsep)):
        try:
            keys.append(PublicKey(path, fingerprint(Path(path).read_bytes())))
        except (OSError, ValueError) as exc:
            gaps.append(f"public key {path} unusable: {exc}")
    return keys, gaps


def ignore_tlog() -> bool:
    """Say whether the operator waived the transparency-log check for key signatures."""
    return os.environ.get(IGNORE_TLOG_ENV_VAR, "").strip().lower() in ("1", "true")
