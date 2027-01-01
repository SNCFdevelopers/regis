# regis

**Judge a container image against your own rules, and get a verdict you can replay.**

> **regis** says whether. **knock** does. **uske** beats time, and records.

Together they form an admission gate for container images. [knock](https://github.com/SNCFdevelopers/knock)
plans every import, update or rebuild; [regis](https://github.com/SNCFdevelopers/regis) judges each image
against a declarative playbook; knock admits only what was accepted; [uske](https://github.com/SNCFdevelopers/uske)
runs this screening on a schedule and records every decision.

```mermaid
flowchart LR
  subgraph uske["uske: on a schedule, records every decision"]
    direction LR
    plan["knock<br/>plans"] --> judge{"regis<br/>judges"}
    judge -->|accepted| place["knock<br/>places and attests"]
    judge -->|refused| log[("journal")]
    place --> log
  end
  place --> registry[("Your OCI registry")]
```

## Why

A pipeline refuses an image, and someone asks why. A scanner gives you four hundred CVEs and a red
badge. It cannot tell you which rule failed, against which threshold, or whether yesterday's run
would have said the same. So the person who wrote the pipeline gets the call, every time.

## What it does

```mermaid
flowchart LR
  image[("Container image<br/>in any registry")] --> regis
  playbook["Playbook<br/>your rules, in YAML"] --> regis
  regis <-->|runs, reads facts| scanners["grype · syft · trufflehog<br/>regctl · hadolint · dockle"]
  regis --> verdict{"Verdict"}
  regis --> reports["report.json · report.html<br/>SARIF · Markdown"]
  verdict --> caller["Your CI pipeline<br/>or admission gate"]
```

- **Gathers facts** about an image from tools you already trust (`grype`, `syft`, `trufflehog`,
  `regctl`, `hadolint`, `dockle`), run in parallel.
- **Judges them against a playbook** you write in YAML, with JSON Logic criteria.
- **Explains every refusal**: the rule, the fact from the image, and the threshold it crossed.
- **Writes two reports**: `report.json` for machines, an HTML report for people (plus SARIF and
  Markdown).
- **Replays**: `regis evaluate` applies a playbook to a report again, without a new scan, and the
  report says which playbook produced the verdict.

regis does not sign its reports. What a signed verdict proves, and who can forge one, is in the
[threat model](https://github.com/SNCFdevelopers/knock/blob/main/docs/explanation/threat-model.md).

## Quick start

Run it with Docker against a public image:

```bash
docker run --rm -v "$PWD:/out" ghcr.io/sncfdevelopers/regis analyze alpine:latest --html -D /out
```

Open `report.html`: the verdict, each rule that passed or failed, and the facts behind it. Next,
[write your own playbook](docs/usage/custom-playbook.md). In GitHub Actions, use the
[regis GitHub Action](https://github.com/trivoallan/regis-action).

## Is it for you?

**For you if** you must accept or refuse container images and be able to say why: in a CI
pipeline, or in front of a registry. regis needs neither knock nor uske.

**Not for you if** you only want a list of CVEs. Run `grype` or `trivy` directly: regis runs grype
too, but its job is the verdict, not the scan.

## Documentation

Everything lives in [`docs/`](docs/README.md):
[getting started](docs/usage/getting-started.md) ·
[concepts](docs/concepts/introduction.md) ·
[how-to guides](docs/usage/analyze-image.md) ·
[reference](docs/reference/cli.md) ·
[upgrade guides](docs/README.md#contents).

## Contributing

Issues and pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first.

## License

Apache License 2.0. See [LICENSE](LICENSE).
