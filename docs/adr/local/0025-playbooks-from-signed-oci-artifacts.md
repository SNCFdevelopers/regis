---
adr: "0025"
slug: playbooks-from-signed-oci-artifacts
title: Playbooks are published as signed OCI artifacts
status: accepted
date: 2026-12-19
authors: [Tristan Rivoallan]
supersedes: []
instructions:
  - "Load a playbook from a local path or from a signed `oci://` artifact, never from an HTTP(S) URL; trust a playbook signer only through the `REGIS_PLAYBOOK_*` settings, never through the image or declarations signers."
traits:
  playbook_distribution:
    channel: oci-artifact
    signature: required
    signers: playbook-specific
    publish_signs: false
---

# Playbooks are published as signed OCI artifacts

## Status

Accepted

## Context

A playbook decides the verdict. regis loaded one from a local path or an
HTTPS URL, and named the ruleset it applied only by `ruleset_hash`, a hash
regis computes. Nothing said who published the playbook. Policy engines ship
policies as OCI artifacts (Kyverno and OPA bundles, Helm charts): the digest
is the identity, a signature names the publisher, and the registry serves,
mirrors and keeps them. Issue #1001 (load signed playbooks from OCI
artifacts) describes the design.

## Decision

We will publish a playbook as an OCI 1.1 artifact holding its bundle in one
tar+gzip layer, and load it only once cosign verified its signature for a
playbook signer.

- A tag is resolved to a digest, and everything is read by digest.
- The signature is checked before the layer is pulled, at every load.
- The layer is extracted within bounds: allowlisted paths, regular files only,
  size and entry limits.
- Playbook signers have their own settings, apart from image and declarations
  signers: whoever signs an image must not rewrite the rule that judges it.
- An unsigned playbook is refused (exit code 4), unless
  `--allow-unsigned-playbook` is given; the report then says so.
- `regis playbook push` packs and pushes, and never signs.
- The report names the playbook's `source`: URI, digest, signer.
- HTTPS URLs are no longer read: they bring neither integrity nor a publisher.

## Consequences

### Positive

- A verdict names the playbook that made it, by digest and publisher: a
  verification summary can cite it as its policy.
- knock can admit and mirror playbooks like other artifacts, air-gapped
  sites included.
- A push to the registry is the "playbook published" event.

### Negative

- Loading from a registry needs regctl, cosign, and the registry to verify the
  signature, even when the bundle is cached.
- Operators configure one more signer.
- A playbook served over HTTPS must be republished to a registry.
