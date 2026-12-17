# Result producers: `schemaVersion` 7

Starting with report `schemaVersion: 7`, a report says what produced each
analyzer result, and what that result depends on. A reader can tell which
results still hold for the same image, and which ones age, from the report
alone.

## What changed

The report gains a top-level `producers` object, with one entry per key of
`results`:

| Field | Type | Content |
|---|---|---|
| `depends_on` | string | What the result depends on besides the image. `image`: nothing else, the result holds for the digest. `database`: a database that moves, such as the vulnerability database. `time`: the date or an online service. `call`: the inputs of the call, such as `--meta` values. |
| `tool` | string | The external tool the analyzer runs (`grype`, `syft`, `trufflehog`, `dockle`, `hadolint`, `cosign`). Absent when the analyzer runs none, or did not call it for this image (no signature to check, for example). |
| `tool_version` | string | The version the tool itself reported during the analysis. Absent when the tool could not be asked. |
| `database` | object | For `cve` only: `built_at`, `version` and `checksum` of the vulnerability database the result was matched against. |

```json
"producers": {
  "cve": {
    "depends_on": "database",
    "tool": "grype",
    "tool_version": "0.112.0",
    "database": {"built_at": "2026-12-16T01:32:11Z", "version": "6.1.0", "checksum": "sha256:…"}
  },
  "sbom": {"depends_on": "image", "tool": "syft", "tool_version": "1.44.0"},
  "freshness": {"depends_on": "time"}
}
```

An analyzer that failed keeps its entry: the entry says what was attempted.
`regis analyze --rerun NAME` refreshes the entry of `NAME` and leaves the
others as they were. A report written by an older regis has no `producers`
object, and a rerun does not add one.

An analyzer plugin that declares nothing gets `depends_on: time`, the cautious
value. A plugin declares its own with two class attributes, `tool` and
`depends_on`.

## Action required

None. The object is additive: `results` and every existing field are
unchanged. Consumers that want it should gate on `schemaVersion >= 7`; a
report written by an older regis has no `producers` object.
