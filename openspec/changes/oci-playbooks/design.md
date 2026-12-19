# Design

## Context

See proposal.md and local ADR 0025 (playbooks as signed OCI artifacts). The core loads local paths only; a driven adapter pulls an `oci://` playbook into a local bundle before the CLI loads it, so every flow (analysis, `--rerun`, cache hit, `evaluate`) reads the same copy.

## Decisions

### D1. Media types

Artifact `application/vnd.regis.playbook.v1`, config `application/vnd.regis.playbook.config.v1+json` (`apiVersion`, name, version), layer `application/vnd.regis.playbook.content.v1.tar+gzip`. A manifest with another config type, or other than one layer of that type, is refused.

### D2. Limits

Manifest 64 KiB, layer 5 MiB, 20 MiB extracted, 1,000 entries. Paths: `playbook.yaml`, `playbook.json`, `meta.schema.json`, `templates/**`. Sizes are counted from the tar headers before anything is written, since gzip expands. Extraction happens in a staging directory renamed into the cache once complete.

### D3. Exit code 4

3 is the malformed call (`--meta`). An untrusted playbook stops the run before any analysis.

### D4. Signature at every load, layer cached

The cache saves the download; the signature is verified each time, so a pinned digest still needs the registry to load. Caching the verification would be one more thing to trust.

### D5. Signer name

A key is named by its fingerprint. A keyless signer is named by the certificate subject cosign prints, else by the configured identity.

## Risks

- cosign error wording decides "not signed by this signer" versus "could not check". Mitigation: an unrecognised failure is reported in the refusal, never taken as a pass.
