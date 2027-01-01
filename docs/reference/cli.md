# Commands

This page provides a reference for all commands available in the `regis` tool.

## Global Options

| Option          | Description                                                                                                                                                 |
| :-------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `-v, --verbose` | Enable verbose (DEBUG) logging for troubleshooting. Also surfaces per-analyzer timing (`analyzer X finished in 1.42s`).                                     |
| `-q, --quiet`   | Suppress non-essential output (progress banners, per-analyzer ticks, report-written confirmations). Errors and analyzer failures still print. Useful in CI. |
| `--help`        | Show the help message and exit.                                                                                                                             |

`--verbose` and `--quiet` are mutually exclusive in effect: `--quiet` clamps the log level to `ERROR` regardless of `--verbose`.

## Core Commands

### `analyze`

Analyze a Docker image and evaluate playbooks.

```bash
regis analyze [OPTIONS] URL
```

_Selection options:_

- `-a, --analyzer NAME`: Run only the specified analyzer(s). Repeatable. Default: the analyzers the `--playbook` files read (see [Playbook customisation](../usage/custom-playbook.md#only-the-analyzers-your-playbook-reads-are-run)), or all without `--playbook`.
- `--skip NAME`: Exclude the specified analyzer(s) from the run. Repeatable. Run `regis list` to see available names.
- `-p, --playbook PATH`: Local playbook YAML/JSON file or bundle directory, or a signed `oci://<registry>/<repository>:<tag>` (or `@sha256:<digest>`) artifact. Repeatable. Falls back to the built-in default playbook when omitted. See [Playbooks from a registry](../usage/playbooks-from-a-registry.md).
- `--allow-unsigned-playbook`: Load an `oci://` playbook that no trusted playbook signer signed (development only; the report says so). Without it, such a playbook exits `4`.
- `--auth REGISTRY=USER:PASS`: Provide registry credentials. Repeatable.
- `--platform PLATFORM`: Target platform for multi-arch images (e.g. `linux/amd64`).

_Output options:_

- `-o, --output TEMPLATE`: Output filename template (e.g. `report.{format}`).
- `-D, --output-dir TEMPLATE`: Base directory template for output files (default: `reports/{registry}/{repository}/{digest}`).
- `--html`: Generate a self-contained single-file `report.html`.
- `--sections all|summary|<slugs>`: Sections to include in the HTML report. Only applies to `--html`.
- `--markdown`: Also emit a Markdown summary report (`report.md`).
- `--sarif`: Also emit a SARIF report of playbook verdicts (`report.sarif`) for upload to GitHub Code Scanning (or any SARIF consumer). The file holds one run per playbook, each in its own category, `regis/<repository>/<playbook>`. Each breached rule becomes a SARIF result anchored at the `Dockerfile`, with a `security-severity` mapped from the rule level and a `helpUri` to the criterion's docs. A clean run (rules evaluated, no breach) instead emits a single `kind: "pass"` receipt carrying the image digest, so "evaluated and clean" stays distinguishable from "never analyzed" — an empty run means the image was not governed. Each run carries a `ruleset_hash` in its `properties`, breached or clean — a tamper-evident `sha256` fingerprint of the resolved, enforced ruleset (thresholds included) — so a consumer can pin the expected playbook and reject a verdict reached under a loosened or swapped one.
- `--pretty/--no-pretty`: Pretty-print the JSON output (default: on).

_Evaluation options:_

- `--fail`: Exit `1` if any rule of any playbook is breached, and name those rules. Applies to a fresh analysis, `--cache` and `--rerun` alike.
- `--fail-level [info|warning|critical]`: Minimum rule level that triggers a command failure (default: critical).

_Performance / caching:_

- `--cache`: Reuse the analyzer results of an existing `report.json`, if they answer this call. The metadata is validated and the playbooks judge again on every call. The image is analyzed again when an analyzer is missing, or when the call passes `--vex`, `--source` or other `analyzers.*` metadata.
- `--max-workers INTEGER`: Maximum number of analyzers to run in parallel (default: 4).
- `--tool-timeout INTEGER`: Seconds allowed to syft, grype, trufflehog and the image copy (default: 300).

_Metadata:_

- `-m, --meta KEY=VALUE`: Arbitrary metadata. Supports dot notation (`ci.job_id=123`). Repeatable.
- `--meta-schema PATH`: Path to a JSON Schema constraining `--meta` values. Repeatable, local paths only. Stacks by `allOf` with the well-known schema and each `--playbook` bundle's `meta.schema.json`; a source can only add constraints. A violation exits `3`. See [Metadata](../concepts/playbooks.md#metadata).
- `--vex PATH` (`REGIS_VEX`): OpenVEX document whose `not_affected` and `fixed` statements set `cve` findings aside. Repeatable. See [cve: OpenVEX statements](analyzers/cve.md#openvex-statements).
- `--source PATH` (`REGIS_SOURCES`): YAML file declaring external JSON documents for the `document` analyzer. Repeatable. Without it, the analyzer does not run. See [Reading facts from an external document](../usage/external-documents.md).
- `--meta-advisory`: Report metadata violations without failing — keeps the findings in the report, returns `0`, and records `results.metadata.enforcement: "advisory"` so a downstream consumer sees the advisory mode and can refuse it. Env: `REGIS_META_ADVISORY`. Never masks a rule breach. See [Advisory mode](../concepts/playbooks.md#advisory-mode---meta-advisory).
- `--merge-meta`: Merge `--meta` into existing metadata instead of replacing (only with `--rerun`).

_Re-running a single analyzer:_

- `--rerun NAME`: Re-run a single analyzer against an existing report (requires `--report`).
- `--report DIR`: Existing report directory to update (requires `--rerun`).

_Output style:_

While running, `analyze` prints one line per analyzer with elapsed time:

```text
  Running 8 analyzer(s) with 4 worker(s)...
  ✓ oci           (0.8s)
  ✓ metadata      (0.9s)
  ✓ cve           (18.3s)
```

At the end of every run, a **verdict block** summarizes the playbook evaluation — the achieved tier and score, a counts line, the resolved badges, and any failed or incomplete rules:

```text
  🥈 Silver · 78/100
  17/20 rules · 2 failed · 1 incomplete · worst: 🟧 warning
  🟥 CVE: Critical   🟧 CVE: High
  ✗ [cve-critical]    1 critical CVE (max 0)
  ✗ [cve-high]        12 high CVEs (max 10)
  ⚠ [scorecard-min]   OpenSSF Scorecard data unavailable
```

The tier headline (`🥈 Silver`) is data-driven: each tier in a playbook may declare an optional `icon`; tiers without one render with a neutral `🏷️` marker, and a run that meets no tier shows `⚪ Unrated`. Severity uses colored squares (`🟥` critical/error, `🟧` warning, `🟩`/`🟦` success/info) so they never read as tier medals. When all rules pass, the counts line collapses to `N/N rules · all pass ✓`.

The verdict block is written to stderr and shown by default. The same verdict header is prepended to the `--markdown` report and rendered as a panel at the top of the `--html` report. All of this is silenced under `-q`/`--quiet`.

_Exit codes:_

| Code | Meaning                                                                                                                                         |
| :--- | :---------------------------------------------------------------------------------------------------------------------------------------------- |
| `0`  | Analysis completed; no breach at or above `--fail-level` (or `--fail` not requested).                                                           |
| `1`  | Rules breached with `--fail`, or regis could not complete the run (unreadable playbook or metadata schema, no analyzer succeeded).              |
| `2`  | Usage error (unknown option, missing argument, a `--meta-schema` path that does not exist).                                                     |
| `3`  | **Malformed call**: the `--meta` values violate a schema the caller opted into. Independent of `--fail`; the report is written before the exit. |
| `4`  | **Untrusted playbook**: an `oci://` playbook is not signed by a trusted playbook signer. Nothing is analyzed or written. `evaluate` exits `4` too. |

Code `3` separates "the call was wrong" from "the image was refused" (`1`), so an
orchestrator can react to each without parsing the report. It is raised only when a schema
beyond the well-known one is in force — see [Metadata](../concepts/playbooks.md#consequences-of-an-invalid-field).
`--meta-advisory` suspends code `3` while keeping the finding in the report; it does not
affect code `1`.

_Environment variables:_

The most frequently repeated `analyze` flags can be set via the environment. CLI flags always take precedence.

| Variable              | Equivalent flag    |
| :-------------------- | :----------------- |
| `REGIS_PLAYBOOK`      | `-p, --playbook`   |
| `REGIS_PLATFORM`      | `--platform`       |
| `REGIS_OUTPUT`        | `-o, --output`     |
| `REGIS_OUTPUT_DIR`    | `-D, --output-dir` |
| `REGIS_MAX_WORKERS`   | `--max-workers`    |
| `REGIS_TOOL_TIMEOUT`  | `--tool-timeout`   |
| `REGIS_META_ADVISORY` | `--meta-advisory`  |

### `evaluate`

Evaluate playbooks against an existing analysis report (dry-run).

```bash
regis evaluate [OPTIONS] INPUT_PATH
```

_Options:_

- `-p, --playbook PATH`: Local playbook file or bundle directory, or a signed `oci://` artifact. Repeatable.
- `--allow-unsigned-playbook`: As for `analyze`.
- `--html`: Generate a self-contained single-file `report.html`.
- `--sarif`: Also emit a SARIF report of playbook verdicts (`report.sarif`).
- `--max-age DURATION`: Warn about each replayed result that depends on the date, or on a database, older than this (default: `24h`; units `s`, `m`, `h`, `d`). A date-dependent result ages from the analysis date, a `cve` result from the build date of its vulnerability database. The replay goes on and the exit code is unchanged. See [Result producers](../upgrade/result-producers.md).

### `check`

Check if an image manifest is accessible on the registry.

```bash
regis check [OPTIONS] URL
```

## Rules Commands

Manage and evaluate rules against reports.

### `rules list`

List the available criteria catalogue (the reusable criterion templates you can bind from a playbook), and optionally merge with overrides.

```bash
regis rules list [OPTIONS]
```

_Options:_

- `-r, --rules PATH`: A playbook (validated like any other) whose rules replace the catalogue.
- `-f, --format [text|markdown]`: Output format (default: `text`).
- `-o, --output FILE`: Write the rules list to a file instead of stdout.
- `-D, --output-dir DIR`: Write one Markdown file per rule into this directory (markdown format only).
- `--index / --no-index`: Generate an `index.md` in the output directory (default: off).
- `--filter-level [info|warning|critical]`: Keep only rules at this level.
- `--filter-provider NAME`: Keep only rules whose provider matches (e.g. `cve`, `hadolint`). Combine with `--filter-level` to AND the filters.

### `rules show`

Show the full definition of a specific rule.

```bash
regis rules show <slug> [OPTIONS]
```

_Options:_

- `-r, --rules PATH`: A playbook (validated like any other) whose rules replace the catalogue.
- `-f, --format [json|yaml]`: Output format (default: `json`). YAML is rendered via `yaml.safe_dump` and is significantly easier to read for long CEL conditions.

### `rules evaluate`

Evaluate a regis JSON report against rules.

```bash
regis rules evaluate <report.json> [--rules playbook.yaml] [--fail] [--fail-level critical] [-o output.json]
```

The report is validated against the report schema, and `--rules` is a playbook validated like any other. Without `--rules`, the rules of the built-in playbook are evaluated.

## Playbook Commands

### `playbook validate`

Validate a playbook YAML/JSON file (or bundle directory) against the playbook JSON Schema without running a full image analysis. Closes the feedback loop when authoring playbooks.

```bash
regis playbook validate <PATH>
```

Exit code `0` on success, `1` on validation failure. Each violation is rendered as `<location>: <message>` on stderr (no raw `jsonschema` tracebacks). The location is the dot-joined `absolute_path` reported by `jsonschema` (e.g. `rules.2.level`), or `<root>` when the error is at the document root.

```text
$ regis playbook validate my-playbook.yaml
  ✓ my-playbook.yaml is valid.

$ regis playbook validate broken-playbook.yaml
  ✗ broken-playbook.yaml is invalid:
    - rules.2.level: 'high' is not one of ['info', 'warning', 'critical']
```

### `playbook push`

Validate a bundle directory and push it to a registry as a playbook artifact. It prints the pushed reference, pinned by digest, on stdout, and its progress on stderr. It does not sign: sign that digest with cosign. See [Publish a playbook](../usage/publish-a-playbook.md).

```bash
regis playbook push <DIRECTORY> oci://<registry>/<repository>:<tag>
```

<a id="bootstrap"></a>

## Project Bootstrapping

### `bootstrap playbook`

Bootstrap a new custom RegiS playbook from a template.

```bash
regis bootstrap playbook [OUTPUT_DIR] [--no-input]
```

### `bootstrap tools`

Pre-warm the local analyzer-tools cache by fetching the scanner binaries pinned in the manifest (`grype`, `syft`, `trufflehog`, `regctl`, `dockle`, `hadolint`). Each download is verified against its pinned sha256 (and cosign signature when available) before being moved into the cache.

```bash
regis bootstrap tools [--check]
```

Use `--check` to print the cache state without fetching anything — handy in CI to decide whether to restore a cache key.

```text
$ regis bootstrap tools --check
  ⏩ grype        0.112.0    not cached (will fetch on first use)
  ⏩ syft         1.44.0     not cached (will fetch on first use)
  ⏩ trufflehog   3.95.3     not cached (will fetch on first use)
  ⏩ regctl       0.11.5     not cached (will fetch on first use)
  ⏩ dockle       0.4.15     not cached (will fetch on first use)
  ⏩ hadolint     2.12.0     not cached (will fetch on first use)

$ regis bootstrap tools
  ✓ grype        -> /home/regis/.cache/regis/tools/grype/0.112.0/linux-amd64/grype
  ✓ syft         -> /home/regis/.cache/regis/tools/syft/1.44.0/linux-amd64/syft
  ...
```

See [Managing Analyzer Tools](../usage/tools-management.md) for cache location, mirror configuration, air-gapped workflows, and signature verification.

> [!NOTE]
> After a successful bootstrap, all `bootstrap` commands display **Post-install notes** from the template (and then remove the temporary `.regis-post-install.md` file). These notes contain setup instructions and next steps.

## Utility Commands

### `list`

List all available analyzers (e.g., `oci`, `cve`, `hadolint`).

### `doctor`

Check whether all required external binaries (`grype`, `syft`, `trufflehog`, `regctl`, `hadolint`, `dockle`) are available on `PATH` and print their versions. Useful when onboarding or diagnosing CI failures.

For each tool, the command prints the first line of `tool --version` verbatim — exact prefix/format depends on the tool. Missing tools are reported as `not found in PATH`.

```text
$ regis doctor
  ✓ grype        grype 0.74.0
  ✓ syft         syft 1.0.0
  ✓ trufflehog   trufflehog 3.63.0
  ✓ regctl       regctl version v0.7.1
  ✓ hadolint     Haskell Dockerfile Linter 2.12.0
  ✗ dockle       not found in PATH
```

Exit code `0` if every tool is found, `1` if any is missing.

A second **Tools (manifest)** section then reports the state of each scanner in the local cache populated by `regis bootstrap tools`:

```text
  Tools (manifest)
  ✓ grype        0.112.0    cached
  ⏩ syft         1.44.0     not cached (will fetch on first use)
  ✗ trufflehog   3.95.3     sha mismatch — re-run `regis bootstrap tools`
```

See [Managing Analyzer Tools](../usage/tools-management.md) for details on the cache layout and how to pre-warm it.

### `version`

Display the current version of `regis`.
