# Tasks

## 1. Domain (S)

- [x] 1.1 Parse an upstream reference, resolve it from `--meta upstream` then the verified transform attestation, share it per run; verify with tests for both sources, gaps and a malformed value

## 2. Wiring (S)

- [x] 2.1 Give the context `upstream()` and `upstream_inspector()`, build one lookup per run, wire an anonymous upstream inspector in the composition root; verify with use-case and composition tests

## 3. Analyzers (S)

- [x] 3.1 Read the upstream in `popularity`, `freshness` and `versioning`; verify that without an upstream nothing changes

## 4. Schema and documentation (S)

- [x] 4.1 Declare the upstream fields and `--meta upstream`, document mirrored images in `docs/concepts/playbooks.md`, regenerate `docs/reference`

## 5. Real registry (S)

- [x] 5.1 Run knock `reconcile` (copy, key signer) into a local zot, then `regis analyze` on the copy, anonymous and authenticated; fix what broke: a wrong key read as no attestation, a silent Docker Hub `429` in `freshness`, no credentials for the upstream's own host
- [x] 5.2 Same on knock's rebuild path (BuildKit, `setLabels`) and keyless (local Fulcio, Rekor v2, TesseraCT, TSA, `REGIS_COSIGN_TRUSTED_ROOT`); a keyless attestation that does not verify is a gap too

## 5. Pull-through cache (S)

- [x] 5.1 Read the upstream through `REGIS_UPSTREAM_MIRRORS` with the cache's credentials; verify with parsing, rewrite and composition tests
