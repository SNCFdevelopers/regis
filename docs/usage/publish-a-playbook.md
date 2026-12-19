# Publish a playbook

This page builds a playbook artifact, pushes it, signs it, and checks it the way regis will load it. What regis does at load time is in [Playbooks from a registry](./playbooks-from-a-registry.md).

You need `regis`, `cosign` and push rights on a registry repository, for example `registry.example.com/playbooks/my-playbook`.

## 1. Write the bundle

A bundle is a directory:

```text
my-playbook/
├── playbook.yaml        # or playbook.json
├── meta.schema.json     # optional: --meta requirements
└── templates/           # optional: presentation templates
```

`regis bootstrap playbook` scaffolds one. Any other file, such as a `README.md`, stays out of the artifact.

## 2. Push it

```bash
regis playbook push ./my-playbook oci://registry.example.com/playbooks/my-playbook:1.2.0
```

`push` validates the playbook and its `meta.schema.json`, packs the bundle into one tar+gzip layer, and pushes an OCI 1.1 artifact. It prints the pushed reference, pinned by digest, on stdout:

```text
oci://registry.example.com/playbooks/my-playbook@sha256:a618…
```

Packing is reproducible: the same bundle always gets the same digest. Registry credentials are read as for an analysis (`REGIS_AUTH_<HOST>_USERNAME` and `_PASSWORD`, or the Docker config): see [Registry Authentication](./registries.md).

## 3. Sign the digest

`push` does not sign. Sign the printed **digest**, never the tag, with the identity regis will trust.

Keyless, from a CI job with an OIDC token (`permissions: id-token: write` on GitHub Actions, an `id_tokens` entry with `aud: sigstore` on GitLab CI):

```bash
cosign sign --yes registry.example.com/playbooks/my-playbook@sha256:a618…
```

With a key or a KMS, here without a transparency log:

```bash
cosign sign --yes --key hashivault://playbooks \
  --use-signing-config=false --tlog-upload=false \
  registry.example.com/playbooks/my-playbook@sha256:a618…
```

The signature is pushed next to the artifact, in the same repository.

## 4. Check it

Configure the signer as the consumers will, then evaluate a report with it:

```bash
export REGIS_PLAYBOOK_PUBLIC_KEYS=playbooks.pub REGIS_COSIGN_KEY_IGNORE_TLOG=true
regis evaluate report.json -p oci://registry.example.com/playbooks/my-playbook:1.2.0
```

For a keyless signer, set `REGIS_PLAYBOOK_ISSUER` and `REGIS_PLAYBOOK_IDENTITY` instead. On GitHub Actions, the issuer is `https://token.actions.githubusercontent.com` and the identity reads `https://github.com/<owner>/<repo>/.github/workflows/<file>@refs/tags/<tag>`. On GitLab CI, the issuer is the instance URL and the identity reads `https://<instance>/<group>/<project>//.gitlab-ci.yml@refs/tags/<tag>`. Use `REGIS_PLAYBOOK_IDENTITY_REGEXP` to accept every tag.

The report names the playbook in `playbook.source`, with its digest and signer.

## Publishing from CI

[Publish a playbook from CI](./publish-a-playbook-from-ci.md) gives a complete GitHub Actions workflow and GitLab CI job: on a tag, they push the bundle, sign its digest and check it.
