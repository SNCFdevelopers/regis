# Every verdict in `playbooks`: `schemaVersion` 8

**Breaking change.** The report no longer copies the first playbook to its top level.
`regis analyze` loses `--evaluate`. The SARIF file holds one run per playbook.

## What changed

### The report

| Read before | Read now |
| --- | --- |
| `playbook` | `playbooks[0]` |
| `rules`, `rules_summary` | `playbooks[0].rules`, `playbooks[0].rules_summary` |
| `tier`, `tier_id`, `badges` | `playbooks[0].tier`, `playbooks[0].tier_id`, `playbooks[0].badges` |

`playbooks` has one entry per `--playbook`, in the order of the command. A report judged
by several playbooks has several verdicts: read them all, or choose one by its
`playbook_name`. The top-level `links` stays: it gathers the links of every playbook.

`playbooks[].tier` and `playbooks[].badges` are absent when the playbook declares none, or
when no tier is reached.

### The command line

- `--evaluate` is removed. The playbooks judge every report without it.
- `--fail` now names the breached rules and their playbook.

### SARIF

| | Before | Now |
| --- | --- | --- |
| Runs | one, for the first playbook | one per playbook |
| `automationDetails.id` | `regis/<repository>` | `regis/<repository>/<playbook>/` |
| `ruleset_hash` | on the receipt of a clean run | in `runs[].properties`, breached or clean |

GitHub Code Scanning tracks alerts by category, which this id sets. The first upload after
the upgrade opens the alerts again under the new category. The alerts of the old category
stay until you delete its analyses.

## Action required

- **A script or an integration that reads the report**: read `playbooks`, and gate on
  `schemaVersion >= 8`. `playbooks` is present in earlier versions too, so the change works
  with both.
- **A pipeline that passes `--evaluate`**: remove it. The call fails with
  `No such option` otherwise.
- **A presentation template of your own**: replace `cookiecutter.regis.playbook` with
  `cookiecutter.regis.playbooks[0]`, or loop on `playbooks`.
- **knock**: use a version that reads `playbooks[0]`. An earlier one finds no playbook in
  the report.

Stored reports need nothing. `regis evaluate`, `--rerun` and `--cache` still read an
earlier report: they drop the verdict it carries and write a new one in this format.
