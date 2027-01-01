# Runtime View

## Analyse and evaluate an image

`regis analyze <image> --playbook <file>`. Analyzers run in a thread pool (4 workers by default, `--max-workers` to change), each thread with its own registry client ([0017](../../adr/local/0017-parallel-analysis-one-client-per-thread.md)).

```mermaid
sequenceDiagram
    actor U as User or CI
    participant CLI as CLI (composition root)
    participant A as AnalyzeImage
    participant I as ImageInspector
    participant Z as Analyzer (×n, thread pool)
    participant T as ToolRunner
    participant J as JudgeReport
    participant S as ReportSink / renderer
    U->>CLI: image, playbook, options
    CLI->>A: analyze(image, analyzers)
    A->>I: resolve digest, platforms, config
    par each analyzer
        A->>Z: analyze(ctx)
        Z->>T: grype, syft, dockle…
        T-->>Z: JSON output
        Z-->>A: result, validated against its schema
    end
    A-->>CLI: report (results.*)
    CLI->>J: run(report, playbooks)
    J->>J: judge against each playbook, validate against the schema
    J->>S: report.json, Markdown, HTML
    J-->>CLI: judged report, breaches
    CLI-->>U: summary and exit code
```

An analyzer that fails is recorded under its name with an `error` (`tool`, `analysis`…); the others go on. A rule that reads missing data is `incomplete` and lists `missing_keys`.

## Judge a stored report

A fresh analysis, `--cache`, `--rerun` and `regis evaluate` differ only in where the results come from. Each hands a report to `JudgeReport`, which drops any verdict the report already carries. The same results and playbooks therefore give the same verdict, and `analyze` the same exit code, on every path.

`regis evaluate <report.json> --playbook <file>` skips the analyzers and the registry: the stored `results.*` go straight to `JudgeReport`. A playbook change can be tried on past runs, and a verdict reproduced from the report alone.

`regis analyze --rerun <analyzer> --report <dir>` runs one analyzer again, patches its result into the stored report and judges it again.

`regis analyze --cache` reuses the analyzer results of a stored report, and nothing else: the metadata is the one of the call, validated again, and the verdict is computed again. The image is analyzed again when those results do not answer the call: an analyzer is missing, or the `--vex`, `--source` or `analyzers.*` metadata inputs differ.
