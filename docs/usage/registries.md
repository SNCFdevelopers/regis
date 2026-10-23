# Registry Authentication

To analyze private images, `regis` needs to authenticate with your container registry. It typically leverages the authentication mechanisms of its underlying [Analyzers](../concepts/analyzers.md), such as **regctl** and **grype**.

## Using Docker Credentials

The easiest way to authenticate is to run `docker login` before running an analysis. Most analyzers will automatically pick up the credentials from `~/.docker/config.json`.

```bash
docker login my-registry.com
regis analyze my-registry.com/private-repo:latest
```

## Environment Variables and `--auth`

For CI pipelines, pass credentials explicitly. `regis` looks them up in this order and stops at the first match:

1. `--auth REGISTRY=USER:PASS` (repeatable).
2. `REGIS_AUTH_<HOST>_USERNAME` / `REGIS_AUTH_<HOST>_PASSWORD`, where `<HOST>` is the registry hostname in upper case with `.` replaced by `_`, `-` by `__` and `:` by `___` (`REGIS_AUTH_REGISTRY_EXAMPLE_COM_USERNAME` for `registry.example.com`, `REGIS_AUTH_EUROPE__WEST1__DOCKER_PKG_DEV_USERNAME` for `europe-west1-docker.pkg.dev`, `REGIS_AUTH_LOCALHOST___5000_USERNAME` for `localhost:5000`). Each hostname gets its own variable: `harbor-corp.io`, which anyone can register, never reads the credentials of `harbor.corp.io`.
3. `DOCKER_AUTH_CONFIG`, a Docker `config.json` passed as a JSON string.
4. `DOCKER_HUB_USERNAME` / `DOCKER_HUB_PASSWORD` or `DOCKER_USERNAME` / `DOCKER_PASSWORD`, for Docker Hub only.
5. `REGIS_USERNAME` / `REGIS_PASSWORD`, for the registries listed in `REGIS_REGISTRY` only (see below).
6. `~/.docker/config.json`.

### Scoping `REGIS_USERNAME` and `REGIS_PASSWORD`

The registry `regis` talks to is taken from the image reference under analysis, which may come from a catalogue entry, a CI variable or a policy you did not write. A global credential pair would otherwise be offered to any such host. `regis` therefore sends `REGIS_USERNAME` / `REGIS_PASSWORD` only to the hostnames listed in `REGIS_REGISTRY` (comma-separated; `docker.io` also covers `index.docker.io` and `registry-1.docker.io`):

```bash
export REGIS_REGISTRY="harbor.example.com,docker.io"
export REGIS_USERNAME="ci-bot"
export REGIS_PASSWORD="$CI_TOKEN"
regis analyze harbor.example.com/team/app:1.0   # authenticated
regis analyze ghcr.io/other/image:latest        # anonymous
```

When `REGIS_REGISTRY` is unset, the pair is ignored and `regis` logs a warning naming the registry it refused. Sources 1 to 4 and 6 already name their registry, so they are not affected by `REGIS_REGISTRY`.

### Credentials only travel over https

A registry answers `401` with a `WWW-Authenticate: Bearer` header naming the token endpoint (the realm). `regis` sends the credentials to that endpoint as HTTP Basic auth only when the realm is an `https://` URL; a plaintext realm gets an anonymous token request and a warning, so private images on such a registry fail with `401`. The realm may legitimately live on another host (`auth.docker.io` for Docker Hub, `gitlab.example.com/jwt/auth` for a GitLab registry), so no host check is applied to it.

A registry that answers with a `Basic` challenge, or with no realm at all, is refused with an error: `regis` only supports token authentication and never falls back to Docker Hub's token endpoint for another registry. Docker Hub itself keeps its known endpoint when the realm is omitted.

Credentials handed to the bundled tools (`regctl`, `grype`, `syft`, `trufflehog`) go through environment variables or a per-call temporary `DOCKER_CONFIG` directory readable by the current user only, never through command-line arguments.

## Provider-Specific Authentication

### GitHub Packages (GHCR)

Pass your `GITHUB_TOKEN` or a PAT via standard Docker login.

### Amazon ECR

Ensure your environment is configured with AWS credentials. You can use the AWS CLI helper:

```bash
aws ecr get-login-password --region region | docker login --username AWS --password-stdin 1234567890.dkr.ecr.region.amazonaws.com
```

### Google Artifact Registry (GAR)

Use the `gcloud` helper:

```bash
gcloud auth configure-docker region-docker.pkg.dev
```

## Troubleshooting

If you encounter `401 Unauthorized` or `403 Forbidden` errors:

1. **Verify Credentials**: Ensure the credentials used by `docker login` have pull permissions.
2. **Analyzer-Specific Flags**: Some analyzers might require explicit credential flags.
3. **Network/Proxy**: Check if your environment requires a proxy to reach the registry.

> [!IMPORTANT]
> Never hardcode credentials in your Playbooks or configuration files. Always use environment variables or CI/CD secrets.
