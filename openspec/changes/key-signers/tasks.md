# Tasks

## 1. Trusted keys (S)

- [x] 1.1 Load the keys of `REGIS_COSIGN_PUBLIC_KEYS` with their fingerprints; verify with tests for an unset variable, two keys, a missing file and a file that holds no key

## 2. Port and adapter (S)

- [x] 2.1 Add `verify_key_signatures` to the `ToolRunner` port, run `cosign verify --key --insecure-ignore-tlog=true` once per key in the subprocess adapter, pass it through the caching runner; verify with adapter tests

## 3. Domain (S)

- [x] 3.1 Credit unclaimed signatures to the keys that verify, report key signers; verify with provenance and `signed-by` tests (pass, unlisted key, rotation, gap, keyless pair)

## 4. Schema and documentation (S)

- [x] 4.1 Declare key signers in the provenance schema, document them in `docs/concepts/rules.md`, regenerate `docs/reference`
