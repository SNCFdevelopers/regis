# Context and Scope

`regis` judges one image against one playbook: it reads the image from the registry, runs the analysis tools, and writes a verdict and a report. It places nothing.

<!-- likec4:context -->
```mermaid
---
title: "Context"
---
graph TB
  Caller@{ shape: rectangle, label: "Caller (a person, a CI job, uske)" }
  Regis@{ shape: rectangle, label: "regis" }
  Playbooks@{ shape: disk, label: "Playbooks" }
  Registry@{ shape: disk, label: "OCI registry" }
  Tools@{ shape: rectangle, label: "Analysis tools (grype, syft, trufflehog, regctl, hadolint, dockle)" }
  Reports@{ shape: disk, label: "Report (JSON, HTML)" }
  Caller -. "`an image, a playbook /
a verdict, an exit code`" .-> Regis
  Regis -. "`reads`" .-> Playbooks
  Regis -. "`inspects the image`" .-> Registry
  Regis -. "`runs`" .-> Tools
  Regis -. "`writes`" .-> Reports
  classDef primary fill:#3b82f6,stroke:#2563eb,color:#eff6ff
  class Caller,Regis,Playbooks,Registry,Tools,Reports primary
  linkStyle 0,1,2,3,4 stroke:#8D8D8D,stroke-dasharray:8 4
```
<!-- /likec4:context -->
