# Runtime View

## Analyse and evaluate an image

`regis analyze <image> --playbook <file> --evaluate`. Analyzers run in a thread pool (4 workers by default, `--max-workers` to change), each thread with its own registry client ([0017](../../adr/local/0017-parallel-analysis-one-client-per-thread.md)).

```mermaid
sequenceDiagram
    actor U as User or CI
    participant CLI as CLI (composition root)
    participant A as AnalyzeImage
    participant I as ImageInspector
    participant Z as Analyzer (×n, thread pool)
    participant T as ToolRunner
    participant E as Evaluate
    participant S as ReportSink / renderer
    U->>CLI: image, playbook, options
    CLI->>A: run(image, analyzers)
    A->>I: resolve digest, platforms, config
    par each analyzer
        A->>Z: analyze(ctx)
        Z->>T: grype, syft, dockle…
        T-->>Z: JSON output
        Z-->>A: result, validated against its schema
    end
    A-->>CLI: report (results.*)
    CLI->>E: evaluate(report, playbook)
    E-->>CLI: rules with status, observed value, threshold; tier
    CLI->>S: report.json, Markdown, HTML
    CLI-->>U: summary and exit code
```

An analyzer that fails is recorded under its name with an `error` (`tool`, `analysis`…); the others go on. A rule that reads missing data is `incomplete` and lists `missing_keys`.

## Re-evaluate a stored report

`regis evaluate <report.json> --playbook <file>` skips the analyzers and the registry: the stored `results.*` go straight to `Evaluate`. A playbook change can be tried on past runs, and a verdict reproduced from the report alone.

`regis analyze --rerun <analyzer> --report <dir>` runs one analyzer again, patches its result into the stored report and replays the evaluation.
