## Context

The criterion is a JSON Logic template in `OciAnalyzer.default_criteria`: `{"!=": [user, forbidden_user]}`. The analyzer writes `user = cfg.get("User", "") or ""`, and `"unknown"` when no config could be read. The evaluator already has `matches` (regex) and `is_set`. How a rule becomes `incomplete` is the evaluator's existing missing-data path (see `refus-auto-explicatifs`).

## Goals / Non-Goals

**Goals:** refuse every spelling of root the config can carry, keep `forbidden_user` meaningful, never pass on an unreadable config.

**Non-Goals:** resolving names through `/etc/passwd` (needs the filesystem, another analyzer); multi-platform checks (the rule reads `platforms.0`, like the other `oci` criteria).

## Decisions

- **Fix `user-blacklist` rather than add a criterion.** Its description already says "Image must not run as root"; a new `non-root-user` criterion would leave every existing `no-root` rule as weak as today. Alternative rejected: a new criterion plus deprecating the old one, which only helps if someone migrates.
- **Root is a fixed pattern in the condition, not a parameter.** `{"or": [{"!": {"is_set": user}}, {"matches": [user, "^(root|0)(:.*)?$"]}, {"==": [user, forbidden_user]}]}` negated. A parameter would let a playbook disable the point of the rule.
- **`unknown` → incomplete** by making the analyzer write `user: null` when the config is unreadable, so the evaluator's missing-key path marks the rule `incomplete`, instead of special-casing the string in the condition. No other criterion reads `user`, and the schema already allows `null`.
- **The missing-data tracker follows list indices.** It wrapped dicts only, so nothing under `platforms.0` was tracked: a `null` user, or an empty `platforms`, never made a rule `incomplete`. Lists are now wrapped too, and `platforms.0.*` access is tracked like a dict key. This also applies to the other `oci` criteria: on an image with no readable platform they become `incomplete` instead of failing on a missing value.
- **Messages interpolate the observed user**, with a fail message that reads correctly for an empty user ("Image runs as root (user '')").

## Risks / Trade-offs

- [Admitted images start failing `no-root` on the next screening] → release note; it is the bug being fixed. `uske` reopens nothing on its own, so only new or changed digests are refused.
- [`app` mapped to uid 0 still passes] → stated as out of scope in the docs page.
