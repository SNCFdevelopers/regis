# Cross-cutting Concepts

## Vocabulary

"Rule" used to mean four things; it is now four layers: **finding**, **metric**, **criterion**, **rule**. Their definitions are in the [glossary](../../glossary.md). The legacy `rule:` key and `rule.*` namespace still resolve, with a deprecation warning, until the next major; `regis playbook migrate` rewrites old playbooks.

## Validation at every boundary

Each analyzer output, the playbook (`apiVersion: regis.io/v1alpha1`, `kind: Playbook`, Kubernetes-style envelope) and the report have a JSON Schema under `regis/schemas/`. `mise run reference` renders them into `docs/reference/`, and `mise run lint` fails when that copy is stale.

## Missing data

A rule whose condition reads a key the report lacks is `incomplete`, with `missing_keys`. A criterion must fail closed on missing data: a missing scan is a failure, never zero findings. `cve-count` and `cve-matching` do so.

The conclusion of a playbook fails closed too: with an `incomplete` critical rule, a rule in `error` or a tier condition that could not be computed, it is `inconclusive`, never `accepted`. A `critical` rule that did fail, on a tier that does not accept, still makes it `refused`.

## External tools

Every tool is pinned with a sha256 per architecture in `regis/adapters/driven/tools/manifest.yaml`, read by both the lazy fetcher and the `Dockerfile`. Outputs are parsed from JSON and checked against regis's schemas; an unreadable output becomes a `tool` error carrying the exit code and the start of stdout and stderr.

## Telemetry

One span per analysis and one per analyzer, exported only when the standard OpenTelemetry variables ask for it ([Traces](../../usage/telemetry.md)). The core calls the OpenTelemetry API alone (`regis/core/domain/telemetry.py`); `regis/adapters/driven/telemetry.py` installs the SDK, an optional extra.

A span's status is the health of the tool, never the verdict. An analyzer that swallows a failure and returns a report without the key must call `report_error()` or `report_failure()`, or its span reads as healthy. Registry reads are already covered, in `CachingImageInspector`. An exception message is never exported, because it may quote a signed URL. Work sent to a thread pool runs in `contextvars.copy_context()`, or it loses its span.

## Credentials and templates

Registry credentials (`REGIS_USERNAME`/`REGIS_PASSWORD`, or `REGIS_AUTH_<HOST>_*`) are sent only to the registry they name, and never on a command line. Report templates are Cookiecutter templates whose hooks never run; remote templates are refused unless `REGIS_ALLOW_REMOTE_TEMPLATES` is set.

## Report formats

A new output format is a `_render_<fmt>()` helper, a branch in `render_and_save_reports()` (`regis/adapters/driven/report/file_report_sink.py`), and a CLI flag in `analyze.py` added to its `formats` list. The fresh, cache-hit and `--rerun` flows all emit through the `ReportSink`. `-m` is taken by `--meta`.

## Development

- Coverage is gated twice, globally and per file, by `tests/_per_file_coverage.py`; `--no-cov` disables both.
- Entry points are frozen at install time: after a change to `[project.entry-points."regis.analyzers"]`, run `uv sync`, or new analyzers are silently absent.
