# Traces

regis can export an [OpenTelemetry](https://opentelemetry.io/) trace of each `regis analyze`, so an operator sees which analyzer fails or slows down without reading logs. It is off by default, and assumes no backend: regis sends OTLP to the endpoint you give it.

## Turn it on

The container images carry the exporter. With a Python install, add the extra: `pip install 'regis[otel]'`.

```bash
export OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4318
regis analyze nginx:latest
```

Only the standard variables apply:

| Variable | Effect |
| --- | --- |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | Turns the export on. OTLP over HTTP (`http/protobuf`, port 4318) only, not gRPC |
| `OTEL_RESOURCE_ATTRIBUTES` | Adds to, or replaces, `service.name=regis` and `service.version` |
| `OTEL_SDK_DISABLED=true`, `OTEL_TRACES_EXPORTER=none` | Turn it off |
| `TRACEPARENT`, `TRACESTATE` | Make the spans children of the caller's trace. A parent that is not sampled (flags `00`) exports nothing |

The export never changes the exit code or the report. When the collector does not answer, regis logs it and exits at most 5 seconds later.

## What is exported

| Span | Attributes |
| --- | --- |
| `regis analyze`, one per image | `regis.outcome`: `failed` when a rule failed, else `incomplete` when one could not be evaluated, else `passed` |
| `regis analyzer`, one per analyzer | `regis.analyzer.name` |

Both carry `container.image.name`, `oci.manifest.digest` when it could be read, and, on failure, `error.type`. No error message is exported, since one may quote a signed URL: read it in the report or the log.

## Read the status

The status says whether regis could work, never what it thinks of the image.

| Case | Status |
| --- | --- |
| The image is refused, even with `--fail` | `OK`, `regis.outcome=failed` |
| `--meta` breaks a required schema (exit 3) | `OK` |
| The registry has no such tag, such as `latest`, and the analyzer goes on | `OK` |
| An analyzer could not read or run what it needs, even if it returned a partial result | `ERROR` on its span and on `regis analyze` |
| A playbook cannot be loaded or trusted | `ERROR` on `regis analyze` |

`error.type` names the first failure:

| Value | First check |
| --- | --- |
| `registry` | Is the registry reachable, are the credentials valid, is the quota spent? |
| `tool` | Is the tool installed, is its database present? Try `regis doctor` |
| `service` | Is endoflife.date, Docker Hub or OpenSSF Scorecard reachable? Without internet access, [leave out](../concepts/analyzers.md) `endoflife`, `popularity` and `scorecarddev` |
| `playbook` | Does the playbook load, is its signer trusted? |
| `analysis`, `unexpected` | Read the analyzer's error in the report |

regis exports no metric: derive counts and durations from the spans, in the collector or the backend, before any sampling.
