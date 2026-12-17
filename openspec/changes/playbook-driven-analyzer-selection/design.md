# Design

## Context

See proposal.md for the problem. The constraints from the code:

- Selection happens in the driving adapter (`commands/analyze.py`), before the use case. The use case takes a `selected` mapping and does not know where it came from.
- A rule is JSON Logic over `results.<analyzer>.*` (local ADR 0016, rules in JSON Logic). A rule that reads a missing key is `incomplete`, never `passed`.
- Analyzers are discovered through entry points (local ADR 0015), so a playbook can name an analyzer that is not installed.
- A playbook can render Cookiecutter templates, possibly remote. regis cannot know which results they show.

## Decisions

### D1. Derive the selection only from an explicit `--playbook`

A bare `regis analyze <image>` is how a person explores an image: the HTML report shows every analyzer. Passing `--playbook` states what is judged, so that is where the selection applies.

*Alternative rejected:* following the built-in default playbook on a bare run. It would remove five sections from every report that people read today.

### D2. Three sources, read from the playbook alone

`provider` of enabled rules, `results.<name>` in any string, and `spec.analyzers`. The second covers badges, tiers, links, checklists and messages without a parser for each. The third is declarative and covers templates.

*Alternative rejected:* scanning the template files. Remote templates are not fetched before the run, and a scan of Jinja would guess.

### D3. A pure function in the domain

`analyzers_read_by(playbooks, criteria)` takes loaded playbooks and the criterion templates of the discovered analyzers, and returns names. It does no input or output. The adapter loads the playbooks and intersects the names with the discovered analyzers.

The playbooks are then loaded a second time by the evaluation. For a remote playbook this is a second download. Should the two copies differ, a rule reads an analyzer that did not run and is `incomplete`: the verdict cannot improve.

### D4. `metadata` always runs

It reads no image, costs nothing, and carries the exit 3 contract of a malformed call.

## Risks

- A caller that reads `results.<name>` outside regis loses it. Mitigation: `spec.analyzers`, `--analyzer`, the progress line, and a breaking-change note in the release.
