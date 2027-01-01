# A playbook selects the analyzers that run

**Behaviour change.** With `--playbook` (or `REGIS_PLAYBOOK`), `regis analyze` now runs
only the analyzers your playbooks read. Until this release it ran every installed
analyzer, whatever the playbook judged.

## What changed

- The run is shorter, and `results` holds only what the verdict rests on.
- A playbook reads an analyzer when an enabled rule names it as `provider`, when a
  badge, tier, link, checklist or message refers to `results.<analyzer>`, or when the
  new `spec.analyzers` field lists it.
- `metadata` always runs, so a malformed `--meta` still exits 3.
- With `--cache`, a cached report is served only when it holds every analyzer read by
  the playbooks that judge it, the built-in one without `--playbook`. Otherwise the image
  is analyzed again.
- The progress output names the analyzers left out.

Nothing changes without `--playbook`, with `--analyzer`, or for `regis evaluate`.

## Who is affected

**You read a result that no rule reads.** A script, a dashboard or a Cookiecutter
template that reads `results.size` from a report produced with `--playbook` no longer
finds it. List the analyzer in the playbook:

```yaml
spec:
  analyzers: [size, popularity]
```

**You want every analyzer, whatever the playbook.** Analyze without a playbook, then
evaluate:

```bash
regis analyze myimage:latest -o report.json
regis evaluate report.json --playbook my-policy/
```

**You write a rule that reads `results` as a whole**, without naming an analyzer. regis
cannot tell which analyzers it needs: list them in `spec.analyzers`.

## What is not affected

A verdict cannot become more favourable. A rule whose analyzer did not run is
`incomplete`, never `passed`.
