# Publish a playbook from CI

These jobs run the steps of [Publish a playbook](./publish-a-playbook.md) when a tag is pushed: push the bundle, sign its digest without a key, then load it the way consumers will. Tag `v1.2.0` publishes `…/my-playbook:1.2.0`.

Both use the `full` image of regis, which carries `cosign` and `regctl`. `regis playbook push` prints the pushed reference, pinned by digest, on stdout: the job signs that digest, never the tag.

The last step evaluates a reference report kept next to the bundle (`tests/report.json`, written once by `regis analyze`). A playbook signed by the wrong identity then fails this job, not the consumers' analyses.

## GitHub Actions

```yaml
# .github/workflows/publish-playbook.yml
name: publish-playbook
on:
  push:
    tags: ["v*"]

permissions: {}

jobs:
  publish:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    permissions:
      contents: read
      packages: write # push to ghcr.io
      id-token: write # keyless signature
    container:
      image: ghcr.io/sncfdevelopers/regis:0.46-full # 0.46 or later
      options: --user root # checkout writes to the runner's workspace
    env:
      REPOSITORY: ghcr.io/my-org/playbooks/my-playbook # lower case
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803 # v6.1.0
        with:
          persist-credentials: false
      - name: Log in to the registry
        env:
          TOKEN: ${{ secrets.GITHUB_TOKEN }}
          ACTOR: ${{ github.actor }}
        run: echo "$TOKEN" | cosign login ghcr.io -u "$ACTOR" --password-stdin
      - name: Push, sign, check
        env:
          REGIS_PLAYBOOK_ISSUER: https://token.actions.githubusercontent.com
          REGIS_PLAYBOOK_IDENTITY: https://github.com/${{ github.workflow_ref }}
        run: |
          REF=$(regis playbook push ./my-playbook "oci://$REPOSITORY:${GITHUB_REF_NAME#v}")
          cosign sign --yes "${REF#oci://}"
          regis evaluate tests/report.json -p "$REF"
```

`cosign login` writes the Docker config that `regis` and `cosign` both read. The identity is the workflow file at the tag, for example `https://github.com/my-org/playbooks/.github/workflows/publish-playbook.yml@refs/tags/v1.2.0`. Consumers trust every tag with `REGIS_PLAYBOOK_IDENTITY_REGEXP='^https://github\.com/my-org/playbooks/\.github/workflows/publish-playbook\.yml@refs/tags/v'`.

## GitLab CI

```yaml
# .gitlab-ci.yml
publish-playbook:
  image:
    name: ghcr.io/sncfdevelopers/regis:0.46-full # 0.46 or later
    entrypoint: [""]
  rules:
    - if: $CI_COMMIT_TAG =~ /^v/
  timeout: 10m
  id_tokens:
    SIGSTORE_ID_TOKEN: # keyless signature
      aud: sigstore
  variables:
    REPOSITORY: $CI_REGISTRY_IMAGE/playbooks/my-playbook
    REGIS_PLAYBOOK_ISSUER: $CI_SERVER_URL
    REGIS_PLAYBOOK_IDENTITY: $CI_PROJECT_URL//.gitlab-ci.yml@refs/tags/$CI_COMMIT_TAG
  script:
    - echo "$CI_REGISTRY_PASSWORD" | cosign login "$CI_REGISTRY" -u "$CI_REGISTRY_USER" --password-stdin
    - REF=$(regis playbook push ./my-playbook "oci://$REPOSITORY:${CI_COMMIT_TAG#v}")
    - cosign sign --yes "${REF#oci://}"
    - regis evaluate tests/report.json -p "$REF"
```

The public Sigstore instance accepts tokens from gitlab.com only. On a self-managed GitLab, sign with a key held by a KMS (`cosign sign --key hashivault://playbooks --use-signing-config=false --tlog-upload=false`), and check with `REGIS_PLAYBOOK_PUBLIC_KEYS` and `REGIS_COSIGN_KEY_IGNORE_TLOG=true` instead of the issuer and identity.
