# Proposal

Issue served: SNCFdevelopers/regis#993

## Why

`provenance:signed-by` only knows keyless signers: an exact pair of certificate identity and OIDC issuer. A pipeline that signs with a key (`cosign sign --key`, or a KMS such as `hashivault://`) writes no certificate and no transparency-log entry, so regis cannot credit its signature to anyone and the rule fails on every image the pipeline signs. Many operators cannot use the public Sigstore instance, whose log would publish internal image names, and do not run a private one.

## What Changes

- The operator lists the public keys they trust, as PEM files in `REGIS_COSIGN_PUBLIC_KEYS`, separated like `PATH`. regis reads these files only and never calls the KMS.
- A discovered signature that claims no signer is checked against those keys with `cosign verify --key <pem>`, once per key and only when such a signature exists. The transparency log is checked, as `cosign sign --key` writes to it by default; `REGIS_COSIGN_KEY_IGNORE_TLOG=true` waives it for a signer that writes no entry.
- A verified key signer is reported as `{key: "sha256:<hex>"}`, the SHA-256 of the key's DER SubjectPublicKeyInfo, so a report names the key without carrying it. The signature entry lists the keys that verified it.
- `signed-by` lists key signers next to keyless pairs. Listing several keys covers a rotation.
- A key that cannot be read or checked is a verification gap, which never discards the keys that verified: the rule is `incomplete` only when no listed signer passes.
- The playbook schema validates `signed-by` signers, so a fingerprint in the wrong form is rejected instead of never matching.

Out of scope: verifying the declarations attestation of ADR local/0023 against the same signers, which lands with that attestation.

## Capabilities

### New Capabilities

### Modified Capabilities

- `image-signature`: signers can be public keys.

## Impact

```
regis/adapters/driven/tools/public_keys.py      trusted keys and their fingerprints
regis/core/ports/tool_runner.py                 new capability: verify_key_signatures
regis/adapters/driven/tools/                    cosign verify --key
regis/core/domain/signatures.py                 credits unclaimed signatures to keys
regis/schemas/analyzer/provenance.schema.json   key signers, signature keys
docs/concepts/rules.md, docs/reference          key signers, regenerated reference
```

The analyzer output is extended, not changed: an existing playbook and report keep their meaning. No new dependency.
