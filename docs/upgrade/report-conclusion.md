# Conclusion in the report: `schemaVersion` 9

Starting with report `schemaVersion: 9`, a report says whether the image is accepted, when
the playbook says which of its tiers accept one.

## What changed

- A playbook tier takes an optional boolean, `accepts`. `apiVersion` stays `regis.io/v1alpha1`.
- Each entry of `playbooks` in the report gains `conclusion`: `accepted`, `refused` or
  `inconclusive`. It is absent when the playbook marks no tier.
- The terminal, Markdown and HTML outputs show the conclusion next to the tier.

[Conclusion](../concepts/playbooks.md#conclusion) says when each value applies.

```json
"playbooks": [
  {"playbook_name": "production", "tier": "Production", "conclusion": "accepted", "score": 95}
]
```

## Action required

- **An existing playbook**: none. To get a conclusion, add `accepts: true` to the tiers that
  accept an image. An earlier regis refuses a playbook that uses `accepts`: upgrade regis
  first.
- **A reader of the report**: act on `accepted` only. Treat an absent `conclusion` as "not
  known", never as accepted: the playbook marks no tier, or the report predates version 9. A
  report judged by several playbooks has one conclusion for each.
- **A stored report**: none. `regis evaluate` on it, with a playbook that marks its tiers,
  writes the conclusion of that playbook.
