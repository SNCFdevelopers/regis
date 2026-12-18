# Spec Delta

## ADDED Requirements

### Requirement: A signature without a certificate is checked against the operator's trusted keys
The operator SHALL be able to list trusted public keys as PEM files in `REGIS_COSIGN_PUBLIC_KEYS`, separated like `PATH`. When a discovered signature claims no signer, the analyzer SHALL ask cosign whether the subject carries a signature valid for each trusted key, and SHALL NOT contact the service that holds the private key. The transparency-log entry SHALL be checked unless the operator sets `REGIS_COSIGN_KEY_IGNORE_TLOG=true`. A key that cannot be loaded or checked SHALL be reported as a gap without discarding the keys that verified. When exactly one discovered signature claims no signer, it SHALL be reported as verified when at least one trusted key verifies, with the fingerprints of those keys; when several do, none SHALL be credited, since cosign verifies the subject against a key and not one signature. The analyzer SHALL report each such key in `verified_signers` as `{key: "sha256:<hex>"}`, the SHA-256 of the key's DER SubjectPublicKeyInfo. When every discovered signature claims a signer, the trusted keys SHALL NOT be tried.

#### Scenario: Image signed with a trusted key
- **WHEN** the subject carries a `.sig` layer with no certificate, and the trusted key with fingerprint `sha256:aaa…` verifies it
- **THEN** that signature is reported as verified with `keys: ["sha256:aaa…"]`, and `verified_signers` contains `{key: "sha256:aaa…"}`

#### Scenario: No trusted key verifies
- **WHEN** the subject carries a signature with no certificate and no trusted key verifies it
- **THEN** that signature is reported as not verified, with no keys

#### Scenario: Keyless signatures only
- **WHEN** every discovered signature carries a Fulcio certificate
- **THEN** no trusted key is tried

#### Scenario: Unreadable trusted key
- **WHEN** a file listed in `REGIS_COSIGN_PUBLIC_KEYS` cannot be read or holds no public key
- **THEN** the analyzer reports a verification gap naming the file, and still tries the other keys

#### Scenario: One key errors during a rotation
- **WHEN** the new key verifies the subject and checking the old key fails for a reason other than "no matching signature"
- **THEN** `verified_signers` contains the new key and the old key's failure is a gap

#### Scenario: Signer without a log entry
- **WHEN** the signer wrote no transparency-log entry and `REGIS_COSIGN_KEY_IGNORE_TLOG` is not set
- **THEN** no trusted key verifies

#### Scenario: Two key signatures
- **WHEN** the subject carries two signatures without a certificate and a trusted key verifies
- **THEN** neither signature is credited, and `verified_signers` contains the key

## MODIFIED Requirements

### Requirement: A playbook rule accepts only a verified signature from a listed signer
Regis SHALL provide the rule template `provenance:signed-by`, which takes `options.signers`, a list whose entries are either an exact `{identity, issuer}` pair or `{key}`, the lowercase `sha256:` fingerprint of a public key. The playbook schema SHALL reject any other entry. The rule SHALL be `passed` only when a verified signer equals one listed entry. It SHALL be `failed` when no signature is discovered, or when the discovered signatures fail verification or are signed by a signer that is not listed.

#### Scenario: Image signed with a listed key
- **WHEN** a key-signed image whose signature verifies with key `sha256:aaa…` is judged with `signers: [{key: "sha256:aaa…"}]`
- **THEN** the rule is `passed`

#### Scenario: Key rotation
- **WHEN** the image is signed with the old key and the rule lists the old and the new key
- **THEN** the rule is `passed`

#### Scenario: A key signer never matches a keyless pair
- **WHEN** a key-signed image is judged with only `{identity, issuer}` pairs listed
- **THEN** the rule is `failed`

#### Scenario: Unreadable trusted key
- **WHEN** a trusted key file cannot be read and no listed signer is verified
- **THEN** the rule is `incomplete`
