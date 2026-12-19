# Playbooks from a registry

A playbook decides the verdict, so regis must know which playbook it applied and who published it. A playbook is published as a signed OCI artifact: its digest is its identity, and a cosign signature names its publisher. The registry already serves, mirrors and keeps it.

## Publish

```bash
regis playbook push ./my-playbook oci://registry.example.com/playbooks/my-playbook:1.2.0
cosign sign registry.example.com/playbooks/my-playbook@sha256:<digest>
```

`regis playbook push` validates the bundle, packs it, pushes it, and prints its digest. It does not sign: the publisher signs the digest with cosign. [Publish a playbook](./publish-a-playbook.md) walks through building, signing and checking it, from a workstation or from CI.

The artifact is an OCI 1.1 manifest:

| Part          | Media type                                            | Holds                                                       |
| :------------ | :---------------------------------------------------- | :---------------------------------------------------------- |
| artifact type | `application/vnd.regis.playbook.v1`                   |                                                             |
| config        | `application/vnd.regis.playbook.config.v1+json`       | `apiVersion`, name, version                                 |
| one layer     | `application/vnd.regis.playbook.content.v1.tar+gzip` | `playbook.yaml` or `playbook.json`, `meta.schema.json`, `templates/` |

## Load

```bash
regis analyze myimage:1.0 --playbook oci://registry.example.com/playbooks/my-playbook:1.2.0
```

regis resolves a tag to its digest, then reads everything by digest. It verifies the signature **before** it pulls the layer, at every load. It extracts the layer within bounds: only the paths above, no links, at most 5 MiB compressed and 20 MiB extracted. The bundle is cached by digest under `$REGIS_CACHE_DIR/playbooks` (else `~/.cache/regis/playbooks`), so a cached playbook is not pulled again; its signature is still checked.

A playbook is loaded from a local path or from `oci://`. An `https://` URL is refused: it brings neither integrity nor a publisher.

## Trust

Playbook signers are configured apart from image signers. Whoever may sign an image must not be able to rewrite the rule that judges it.

| Variable                                                        | Trusts                                                  |
| :-------------------------------------------------------------- | :------------------------------------------------------ |
| `REGIS_PLAYBOOK_ISSUER` + `REGIS_PLAYBOOK_IDENTITY`              | a keyless signer, exact identity                        |
| `REGIS_PLAYBOOK_ISSUER` + `REGIS_PLAYBOOK_IDENTITY_REGEXP`       | a keyless signer, identity as a regular expression      |
| `REGIS_PLAYBOOK_PUBLIC_KEYS`                                     | public keys (PEM files, separated like `PATH`)           |

`REGIS_COSIGN_TRUSTED_ROOT` and `REGIS_COSIGN_KEY_IGNORE_TLOG` apply as for images. A playbook that no trusted signer signed is refused with exit code `4`. `--allow-unsigned-playbook` (`REGIS_ALLOW_UNSIGNED_PLAYBOOK`) loads it anyway, for development.

## In the report

Each playbook result pulled from a registry carries `source`, next to `ruleset_hash`:

```json
"source": {
  "uri": "oci://registry.example.com/playbooks/my-playbook:1.2.0",
  "digest": "sha256:…",
  "signer": {"key": "sha256:…"}
}
```

`signer` is `{identity, issuer}` or `{key}`. It is `null` only with `--allow-unsigned-playbook`, and `unsigned_allowed: true` then says so.
