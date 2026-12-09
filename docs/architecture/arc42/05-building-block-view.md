# Building Block View

The hexagonal layers. A layer may import only the layers below it, a rule `import-linter` enforces in `make lint` (contract *Hexagonal layering* in `pyproject.toml`). What each layer holds, and the extension patterns, are in [`docs/memory-bank/systemPatterns.md`](../../memory-bank/systemPatterns.md).

<!-- likec4:layers -->
```mermaid
---
title: "Hexagonal layers"
---
graph TB
  RegisCli@{ shape: rectangle, label: "Driving adapter (adapters/driving/cli: cli.py, commands/, composition.py)" }
  RegisApplication@{ shape: rectangle, label: "Application (core.application: AnalyzeImage, Evaluate, playbook_runner)" }
  RegisDriven@{ shape: rectangle, label: "Driven adapters (adapters/driven: registry/, tools/, report/, analyzers/)" }
  RegisDomain@{ shape: rectangle, label: "Domain (core.domain: analyzers/, playbook/, rules/, manifest, context, errors)" }
  RegisPorts@{ shape: rectangle, label: "Ports (core.ports: ImageInspector, ToolRunner, ReportSink, PresentationRenderer, AnalyzerProvider)" }
  RegisModel@{ shape: rectangle, label: "Model (core.model: ImageReference, Report)" }
  RegisCli -. "`may import`" .-> RegisApplication
  RegisCli -. "`composition root wires`" .-> RegisDriven
  RegisApplication -. "`may import`" .-> RegisDomain
  RegisDomain -. "`may import`" .-> RegisPorts
  RegisPorts -. "`may import`" .-> RegisModel
  RegisDriven -. "`implement`" .-> RegisPorts
  classDef primary fill:#3b82f6,stroke:#2563eb,color:#eff6ff
  class RegisCli,RegisApplication,RegisDriven,RegisDomain,RegisPorts,RegisModel primary
  linkStyle 0,1,2,3,4,5 stroke:#8D8D8D,stroke-dasharray:8 4
```
<!-- /likec4:layers -->
