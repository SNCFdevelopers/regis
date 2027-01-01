# Building Block View

The building blocks are the [`regis`](../model/views/regis.mmd) and [`layers`](../model/views/layers.mmd) views of the [LikeC4 model](../model/regis.c4). This page explains them; it does not redraw them.

## Level 1: layers

A layer may import only the layers below it. import-linter enforces it (`[tool.importlinter]` in `pyproject.toml`, contract "Hexagonal layering", run by `mise run lint`).

| Layer | Package | Holds |
| --- | --- | --- |
| Driving adapter | `regis/adapters/driving/cli/` | `cli.py`, `commands/`, and `composition.py`, the composition root that wires use cases to driven adapters |
| Application | `regis/core/application/` | the use cases `AnalyzeImage`, which owns the analyzer loop, and `JudgeReport`, which judges a report against the playbooks, validates it and emits it, and `playbook_runner` |
| Domain | `regis/core/domain/` | `analyzers/` (`BaseAnalyzer`, discovery, 14 analyzers), `playbook/` (loader, evaluator, verdict), `rules/` (CEL engine, load-time checks, regis functions), `context.py` (`AnalysisContext`), `manifest.py`, `telemetry.py` (spans), `errors.py` |
| Ports | `regis/core/ports/` | `ImageInspector`, `ToolRunner`, `ReportSink`, `PresentationRenderer`, `AnalyzerProvider` |
| Model | `regis/core/model/` | value objects `ImageReference`, `Report`, `REPORT_SCHEMA_VERSION` |
| Driven adapters | `regis/adapters/driven/` | `registry/` (HTTP and regctl inspectors, auth, URL parser), `tools/` (subprocess runner, tool fetching, `manifest.yaml`), `report/` (file sink, Cookiecutter renderer, HTML), `analyzers/` (`EntryPointAnalyzerProvider`), `telemetry.py` (OTLP export) |

The core does not import Click. Support packages outside the layers: `utils/`, `schemas/`, `templates/`, `playbooks/`, `cookiecutters/`, `data/`.

## Level 2: an analyzer

An analyzer subclasses `BaseAnalyzer` and implements `analyze(ctx)`, which reaches the outside only through `ctx.tools` (`ToolRunner`) and `ctx.inspector` (`ImageInspector`); `validate()`, which checks its output against `regis/schemas/analyzer/<name>.schema.json`; and `default_criteria()`, the criteria a playbook can bind into rules. It is registered in `pyproject.toml` under `[project.entry-points."regis.analyzers"]`. The 14 today: `cve`, `dockle`, `endoflife`, `freshness`, `hadolint`, `metadata`, `oci`, `popularity`, `provenance`, `sbom`, `scorecarddev`, `secrets`, `size`, `versioning`.
