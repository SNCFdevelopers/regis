# Tasks

## 1. Selection (S)

- [x] 1.1 Add `analyzers_read_by` in `regis/core/domain/playbook/selection.py`; verify with tests for providers, disabled rules, `results.<name>` in strings, criterion templates and `spec.analyzers`
- [x] 1.2 Add `spec.analyzers` to the playbook schema; verify that a playbook with the field loads and that a non-string entry is refused

## 2. Command (S)

- [x] 2.1 Wire the selection in `regis analyze` when `--playbook` is given without `--analyzer`, keep `metadata`, apply `--skip`, and name the analyzers left out; verify each scenario of the spec with CLI tests

- [x] 2.2 Serve a cached report only when it covers the selection, and say which analyzers are missing; verify with a cache hit under the same playbook and a miss under another

- [x] 2.4 Apply the cache check to the built-in playbook under `--evaluate`, and count rule entries the evaluator merges; verify with a partial cache and a duplicated slug
- [x] 2.3 Load each playbook once and hand it to the evaluation; verify with a call count

## 3. Documentation (S)

- [x] 3.1 Document the selection in `docs/usage/custom-playbook.md` and `docs/reference/cli.md`, regenerate `docs/reference`; verify with the lint task
- [x] 3.2 Add an upgrade page for the behaviour change, linked from `docs/README.md`
