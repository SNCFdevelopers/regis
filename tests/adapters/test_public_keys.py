"""Trusted public keys for key-based cosign signatures (issue #993)."""

from __future__ import annotations

import hashlib
import os

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

from regis.adapters.driven.tools import public_keys as pk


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
    assert pk.trusted_public_keys() == ([], [])


def test_keys_are_listed_like_path(monkeypatch, tmp_path) -> None:
    (pem_a, fp_a), (pem_b, fp_b) = _pem(), _pem()
    a, b = tmp_path / "a.pub", tmp_path / "b.pub"
    a.write_bytes(pem_a)
    b.write_bytes(pem_b)
    monkeypatch.setenv(pk.ENV_VAR, f"{a}{os.pathsep}{os.pathsep}{b}")
    assert pk.trusted_public_keys() == (
        [pk.PublicKey(str(a), fp_a), pk.PublicKey(str(b), fp_b)],
        [],
    )


def test_unusable_files_are_gaps_and_the_rest_still_load(monkeypatch, tmp_path) -> None:
    pem, fp = _pem()
    good, bad = tmp_path / "good.pub", tmp_path / "bad.pub"
    good.write_bytes(pem)
    bad.write_text("not a key")
    missing = tmp_path / "missing.pub"
    monkeypatch.setenv(pk.ENV_VAR, os.pathsep.join(map(str, (missing, bad, good))))
    keys, gaps = pk.trusted_public_keys()
    assert keys == [pk.PublicKey(str(good), fp)]
    assert len(gaps) == 2
    assert "missing.pub" in gaps[0]
    assert "bad.pub" in gaps[1]


@pytest.mark.parametrize(
    ("value", "expected"),
    [("", False), ("0", False), ("1", True), ("true", True), (" TRUE ", True)],
)
def test_ignore_tlog(monkeypatch, value, expected) -> None:
    monkeypatch.setenv(pk.IGNORE_TLOG_ENV_VAR, value)
    assert pk.ignore_tlog() is expected


def test_declarations_keys_are_read_apart(monkeypatch, tmp_path) -> None:
    pem, fp = _pem()
    path = tmp_path / "ops.pub"
    path.write_bytes(pem)
    monkeypatch.setenv(pk.ENV_VAR, "")
    monkeypatch.setenv(pk.DECLARATIONS_ENV_VAR, str(path))
    assert pk.trusted_public_keys() == ([], [])
    assert pk.trusted_public_keys(pk.DECLARATIONS_ENV_VAR) == (
        [pk.PublicKey(str(path), fp)],
        [],
    )
