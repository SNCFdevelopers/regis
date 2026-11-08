# Tasks

## 1. Criterion

- [x] 1.1 Write failing tests first: for `user-blacklist` with the default params, `""`, `root`, `0`, `0:0`, `root:root` fail and `101:101`, `999`, `app` pass; with `forbidden_user: "1000:1000"`, `1000:1000` and `""` fail. Verify they fail on `main`.
- [x] 1.2 Rewrite the condition and messages in `regis/core/domain/analyzers/oci.py`; verify 1.1 passes.
- [x] 1.3 Make an unreadable config leave `user` missing so the rule is `incomplete`; verify a test with no config gives `incomplete` and that no other criterion or schema relies on `"unknown"` (`analyzer/oci.schema.json`).

## 2. Docs and release

- [x] 2.1 Run `make reference`; verify `docs/reference/rules/oci/user-blacklist.md` shows the new condition and the out-of-scope note on names.
- [x] 2.2 Run `uv run pytest` (coverage gates), `ruff`, and the analyzer on `nginx:1.25` (fails) and a `setUser 101:101` rebuild (passes); record the result in `activeContext.md`. Done 2026-11-08: 1082 passed, 95.21 %; `nginx:1.25` fails (`user ''; no user means root`), `nginxinc/nginx-unprivileged:1.25` passes (`101`).
- [x] 2.3 Check `docs/playbooks/` and the `uske` fixtures still validate, and note the verdict change in the PR body for the release notes. Done: `reference/playbooks/` (three use `user-blacklist`) and `uske/tests/fixtures/repo/playbooks/` all validate.
