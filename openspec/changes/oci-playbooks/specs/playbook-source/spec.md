# Spec Delta

## ADDED Requirements

### Requirement: A playbook loads from a local path or a signed OCI artifact
`--playbook` SHALL accept a local file, a local bundle directory, or `oci://<registry>/<repository>` with a tag or a sha256 digest. Any other URL SHALL be refused before any request.

#### Scenario: HTTPS URL
- **WHEN** `--playbook https://example.com/playbook.yaml` is given
- **THEN** regis refuses the playbook and makes no request

### Requirement: An OCI playbook is verified by digest before it is pulled
A tag SHALL be resolved to a digest, and the manifest and layer SHALL be read by that digest and checked against it. The signature SHALL be verified with cosign for a playbook signer before the layer is pulled, at every load. Playbook signers SHALL be read only from `REGIS_PLAYBOOK_ISSUER` with `REGIS_PLAYBOOK_IDENTITY` or `REGIS_PLAYBOOK_IDENTITY_REGEXP`, and from `REGIS_PLAYBOOK_PUBLIC_KEYS`.

#### Scenario: Signed by a trusted key
- **WHEN** the artifact is signed by a key listed in `REGIS_PLAYBOOK_PUBLIC_KEYS`
- **THEN** the playbook loads and its result carries `source: {uri, digest, signer: {key}}`

#### Scenario: Signed by an image signer only
- **WHEN** the artifact is signed by a key listed in `REGIS_COSIGN_PUBLIC_KEYS` and in no playbook setting
- **THEN** regis exits 4 without analyzing

#### Scenario: Unsigned, allowed for development
- **WHEN** no playbook signer signed it and `--allow-unsigned-playbook` is given
- **THEN** the playbook loads and its `source` has `signer: null` and `unsigned_allowed: true`

### Requirement: An OCI playbook layer is extracted within bounds
The layer SHALL be refused when it holds a link or device, a path outside `playbook.yaml`, `playbook.json`, `meta.schema.json` and `templates/**`, a path leaving the bundle, more than 1,000 entries, more than 5 MiB compressed or 20 MiB extracted.

#### Scenario: Path traversal
- **WHEN** the layer holds `../evil`
- **THEN** the playbook is refused and nothing is written

### Requirement: Publishing does not sign
`regis playbook push <dir> oci://…:<tag>` SHALL validate the bundle, push it as an OCI artifact with a reproducible layer, print its digest, and SHALL NOT sign it.

#### Scenario: Push
- **WHEN** a valid bundle is pushed
- **THEN** regis prints `oci://<registry>/<repository>@<digest>` and runs no cosign command
