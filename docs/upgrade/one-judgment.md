# One judgment on every path

**Behaviour change.** A fresh analysis, `--cache` and `--rerun` now judge a report the
same way: same verdict, same exit code. Some calls that returned `0` now return `1` or
`3`.

## What changed

| Call | Before | Now |
| --- | --- | --- |
| `--fail` without `--evaluate`, a rule is breached | `0` | `1` |
| `--rerun` with `--fail`, a rule is breached | `0` | `1` |
| Several playbooks with `--fail`, only a later one is breached | `0` | `1` |
| `--cache` with `--meta` values that violate a schema in force | values ignored, `0` | `3` |
| `--cache` without `--playbook` | the earlier verdict, as it was | judged by the built-in playbook |

- `--fail` needs no other option, and counts the breached rules of every playbook.
- `--evaluate` is removed: the playbooks judge every report. See
  [the report format](./verdicts-in-playbooks.md).
- `--cache` reuses analyzer results only. The metadata is the one of the call. The image
  is analyzed again when the call passes `--vex`, `--source` or other `analyzers.*`
  metadata, or when an analyzer it needs is missing.
- A report judged again keeps nothing of its earlier verdict, such as a badge or a link.

## What to do

A pipeline that passes `--fail` may now stop on a breach it did not see before: this is
the verdict the report already carried. Remove `--fail` to keep reporting without
stopping, or raise `--fail-level`.
