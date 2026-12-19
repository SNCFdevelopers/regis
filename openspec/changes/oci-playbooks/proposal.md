# Proposal

Issue served: SNCFdevelopers/regis#1001

## Why

A playbook decides the verdict, yet regis cannot say who published the playbook it applied: it loads from a path or an HTTPS URL and names the ruleset only by `ruleset_hash`. Two deployments cannot tell they run the same playbook except by comparing regis-specific hashes.

## What Changes

- **BREAKING** `--playbook` accepts a local path or `oci://<registry>/<repository>:<tag>` (or `@sha256:<digest>`); HTTPS URLs are refused.
- An `oci://` playbook is resolved to a digest, its signature is verified for a playbook signer before its layer is pulled, and its layer is extracted within bounds into a cache keyed by digest.
- Playbook signers come from `REGIS_PLAYBOOK_ISSUER` with `REGIS_PLAYBOOK_IDENTITY` or `_IDENTITY_REGEXP`, and `REGIS_PLAYBOOK_PUBLIC_KEYS`, apart from image signers.
- An untrusted playbook exits 4; `--allow-unsigned-playbook` loads it and the report says so.
- Each playbook result carries `source: {uri, digest, signer}`.
- `regis playbook push` validates, packs and pushes a bundle; it does not sign.

## Capabilities

### New Capabilities

- `playbook-source`: playbooks published and loaded as signed OCI artifacts.

## Impact

```
regis/adapters/driven/playbook/   bundle packing and bounded extraction, OCI store
regis/adapters/driving/cli/       --allow-unsigned-playbook, exit 4, playbook push
regis/core/domain/playbook/       loader refuses URLs; result carries source
regis/schemas/playbook/result.schema.json   source
docs/usage/playbooks-from-a-registry.md, docs/adr/local/0025
```

No new dependency: regctl and cosign are already wrapped. The report gains an optional field; `schemaVersion` is unchanged.
