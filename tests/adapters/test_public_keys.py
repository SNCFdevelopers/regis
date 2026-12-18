"""Trusted public keys for key-based cosign signatures (issue #993)."""

from __future__ import annotations

import hashlib
import os

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

from regis.adapters.driven.tools import public_keys as pk
from regis.core.domain.errors import ToolError


def _pem() -> tuple[bytes, str]:
    key = ec.generate_private_key(ec.SECP256R1()).public_key()
    der = key.public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    pem = key.public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    return pem, "sha256:" + hashlib.sha256(der).hexdigest()


def test_no_key_when_unset(monkeypatch) -> None:
    monkeypatch.delenv(pk.ENV_VAR, raising=False)
    assert pk.trusted_public_keys() == []


def test_keys_are_listed_like_path(monkeypatch, tmp_path) -> None:
    (pem_a, fp_a), (pem_b, fp_b) = _pem(), _pem()
    a, b = tmp_path / "a.pub", tmp_path / "b.pub"
    a.write_bytes(pem_a)
    b.write_bytes(pem_b)
    monkeypatch.setenv(pk.ENV_VAR, f"{a}{os.pathsep}{os.pathsep}{b}")
    assert pk.trusted_public_keys() == [
        pk.PublicKey(str(a), fp_a),
        pk.PublicKey(str(b), fp_b),
    ]


def test_missing_key_file_is_a_tool_error(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv(pk.ENV_VAR, str(tmp_path / "missing.pub"))
    with pytest.raises(ToolError, match="missing.pub"):
        pk.trusted_public_keys()


def test_file_without_a_public_key_is_a_tool_error(monkeypatch, tmp_path) -> None:
    bad = tmp_path / "bad.pub"
    bad.write_text("not a key")
    monkeypatch.setenv(pk.ENV_VAR, str(bad))
    with pytest.raises(ToolError, match="bad.pub"):
        pk.trusted_public_keys()
