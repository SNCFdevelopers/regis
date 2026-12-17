# Design

## Context

See proposal.md for the problem. The constraints from the code:

- An analyzer result is validated against its own schema, and most schemas refuse unknown fields. A field added to every result means fourteen schema changes, and a plugin could forget it.
- Tools run behind the `ToolRunner` port (local ADR 0018, external tools as subprocesses). A tool is taken from the path first, then from the pinned manifest.
- `secrets` asks its scanner for a version from the domain, with a subprocess of its own. The domain is not supposed to do that (ADR-0003, architecture).

## Decisions

### D1. One `producers` object in the envelope

The use case writes it after the analyzers have run, from what each analyzer class declares. An analyzer cannot forget it, and no analyzer schema changes.

*Alternative rejected:* a `producer` block inside each result. It spreads one concern over every analyzer and every schema.

### D2. Analyzers declare, the use case records

An analyzer class declares two attributes: the tool it runs, if any, and what its result depends on. The default dependency is `time`. A plugin that declares nothing is then never held to be reusable.

| Value | Meaning | Analyzers |
| --- | --- | --- |
| `image` | the image content alone | sbom, secrets, dockle, hadolint, size |
| `database` | the image and a database | cve |
| `time` | the date of the run, or a remote state | freshness, popularity, scorecarddev, endoflife, versioning, oci, provenance, document |
| `call` | what the caller passed | metadata |

`oci` and `versioning` list the tags of the repository, and `provenance` looks for signatures added after the push. They are `time`, not `image`.

### D3. The version comes from the binary

The port gains `tool_version(name)`. The adapter runs the version command of the resolved binary, once per run, with a short timeout, and returns nothing when it cannot. The manifest pin would be wrong whenever the path wins.

The probe runs after the analyzers, so it never downloads a tool that no analyzer used.

### D4. The database stays where the scanner reports it

`cve` already records its database in its result. The entry copies the build date, version and checksum, so that a reader finds the origin of every result in one place.

## Risks

- A version command adds one short subprocess per tool. Mitigation: once per run, bounded by a timeout.
- Two places now hold a scanner version. The older fields stay for compatibility; `producers` is the one to read.
