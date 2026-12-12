# Solution Strategy

How regis meets its [quality goals](01-introduction-and-goals.md#quality-goals), in five choices.

| Choice | Serves |
| --- | --- |
| A hexagonal core without I/O: analyzers and the playbook engine run on data passed in, and adapters own subprocesses, HTTP and files. | 1 Reproducibility, 4 Extensibility |
| Policy as data: rules are JSON Logic conditions in a YAML playbook, instantiated from criteria the analyzers ship. A new rule needs no code. | 2 Explainability, 4 Extensibility |
| Analyzers as plugins found through the `regis.analyzers` entry-point group. | 4 Extensibility |
| Scanners as pinned external binaries rather than reimplemented logic; their outputs are validated against regis's own schemas. | 1 Reproducibility |
| One JSON report, schema-versioned, from which every other output (Markdown, HTML, re-evaluation) is derived. | 2 Explainability, 3 CI integrability |
