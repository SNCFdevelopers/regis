# Advanced Configuration

For more complex projects, `regis` can be configured using a dedicated YAML file or environment variables. Configuration lets you customize which [analyzers](../concepts/analyzers.md) to run and which [playbook](../concepts/playbooks.md) to evaluate.

## Configuration File

By default, `regis` searches for a `.regis.yaml` file in the root of your project.

```yaml
# .regis.yaml example
output_dir: ./reports
template: ./custom-theme.html.j2
playbook: ./security-policies.yaml

analyzers:
  cve:
    enabled: true
    severity: CRITICAL,HIGH
  hadolint:
    enabled: false
```

## Environment Variables

The most frequently repeated `regis analyze` flags can be set via the environment. CLI flags always take precedence over environment variables.

| Variable               | Equivalent flag                                                                                                              |
| :--------------------- | :--------------------------------------------------------------------------------------------------------------------------- |
| `REGIS_PLAYBOOK`       | `-p, --playbook` — path or signed `oci://` reference to a custom playbook. See [Playbooks from a registry](./playbooks-from-a-registry.md). |
| `REGIS_ALLOW_UNSIGNED_PLAYBOOK` | `--allow-unsigned-playbook` — load an `oci://` playbook no trusted signer signed (development only). |
| `REGIS_PLAYBOOK_ISSUER`, `REGIS_PLAYBOOK_IDENTITY`, `REGIS_PLAYBOOK_IDENTITY_REGEXP`, `REGIS_PLAYBOOK_PUBLIC_KEYS` | Who may sign a playbook, apart from image signers. See [Playbooks from a registry](./playbooks-from-a-registry.md#trust). |
| `REGIS_PLATFORM`       | `--platform` — target platform for multi-arch images (e.g. `linux/amd64`).                                                   |
| `REGIS_OUTPUT`         | `-o, --output` — output filename template.                                                                                   |
| `REGIS_OUTPUT_DIR`     | `-D, --output-dir` — base directory template for output files.                                                               |
| `REGIS_MAX_WORKERS`    | `--max-workers` — maximum number of analyzers to run in parallel.                                                            |
| `REGIS_TOOL_TIMEOUT`   | `--tool-timeout` — seconds allowed to syft, grype, trufflehog and the image copy (default 300).                              |
| `REGIS_CACHE_DIR`      | Override the analyzer-tools cache root. See [Managing Analyzer Tools](./tools-management.md).                                |
| `REGIS_TOOLS_MIRROR`   | Base URL alternative to GitHub releases for fetching scanner binaries. See [Managing Analyzer Tools](./tools-management.md). |
| `REGIS_OFFLINE`        | `1` → never fetch tools over the network; cache-only. See [Managing Analyzer Tools](./tools-management.md).                  |
| `REGIS_REQUIRE_COSIGN` | `1` → fail when cosign verification cannot be performed. See [Managing Analyzer Tools](./tools-management.md).               |
| `REGIS_USERNAME`       | Registry username, sent only to the registries listed in `REGIS_REGISTRY`. See [Registry Authentication](./registries.md).  |
| `REGIS_PASSWORD`       | Registry password paired with `REGIS_USERNAME`. See [Registry Authentication](./registries.md).                             |
| `REGIS_REGISTRY`       | Comma-separated registry hostnames allowed to receive `REGIS_USERNAME` / `REGIS_PASSWORD`.                                  |

The standard `OTEL_*` variables switch on the export of traces. See [Traces](./telemetry.md).

## Managing the Cache

`regis` caches analyzer results to improve performance. You can control the cache behavior via:

```bash
regis analyze my-image --clear-cache
```

## Custom Output Paths

You can dynamically set the output filename using variables:

```bash
regis analyze my-image --output-path report-${DATE}.html
```

> [!TIP]
> Use `regis config --show` to see the currently active configuration, including all overrides.
