---
adr: "0023"
slug: operator-declarations-from-signed-attestations
title: Operator declarations come from a signed attestation, not from manifest annotations
status: accepted
date: 2026-12-18
authors: [Tristan Rivoallan]
supersedes: []
instructions:
  - "Never treat a manifest annotation as the operator's word: an analyzer input counts as the operator's only when it comes from `--meta` or from a declarations attestation that cosign verified for the configured signer."
traits:
  operator_declarations:
    channel: signed-attestation
    unverified_annotations: producer
---

# Operator declarations come from a signed attestation, not from manifest annotations

## Status

Accepted

## Context

Some analyzers guess their inputs: `endoflife` the product, `scorecarddev`
the source repository. Pull request #973 (namespaced analyzer inputs) lets
two parties declare them. The producer builds the image; the
operator admits it, often through knock. A rule must be able to refuse
what the producer declares about itself, so regis must know who declared.

#973 tells them apart by position: a config label is the producer's, a
manifest annotation is the operator's. Nothing proves the second claim:

- a producer can write manifest annotations, and a copy by digest keeps them;
- knock deletes upstream annotations in the regis namespace, but an image
  pushed without knock keeps them;
- an annotation is fixed when knock places the image. Correcting it produces
  a new digest, so it waits for the next placement.

regis already verifies cosign signatures for an identity and issuer, and
knock already attaches signed in-toto attestations as OCI referrers.

## Decision

We will read the operator's declarations from an in-toto attestation attached
to the analyzed digest as an OCI referrer, and trust it only when cosign
verifies it for the signer identity and issuer the operator configures.

- regis owns the predicate type, `https://regis.dev/predicate/declarations/v1`:
  any admission tool can emit it.
- The predicate has the shape of the analyzer inputs of `--meta`. regis
  validates it against the analyzers' input schemas and reports a field that
  fails.
- When several verified attestations exist, the most recent one wins.
- Precedence: `--meta`, the verified attestation, the image's labels and
  annotations, the guess.

This rules out trusting an annotation because of where it sits, as #973 does.
It also rules out trusting an annotation because knock signed the image: the
signature covers it, but the value stays fixed until the next placement.

The signer identity is an operating setting, outside this decision.

## Consequences

### Positive

- Trust rests on a signature, not on the path the image took.
- The operator corrects a declaration with a new attestation, without a new
  digest.
- The analyzers' input schemas become the contract, checked on read.

### Negative

- Without a configured signer, only `--meta` declares for the operator.
- Each analysis runs cosign once more.
- knock must emit the new predicate, and attest again when a policy's
  declarations change.
- #973 changes before it merges: its annotation source becomes an
  attestation source.
