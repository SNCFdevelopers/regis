# Tasks

## 1. Pull and push (M)

- [x] 1.1 Pack and extract a bundle within bounds; verify with tests on traversal, links, sizes and reproducibility
- [x] 1.2 Resolve, verify, pull by digest and cache; verify with fakes of regctl and cosign, then against a local registry with a key-signed playbook
- [x] 1.3 `regis playbook push`; verify that it runs no cosign command

## 2. CLI and report (S)

- [x] 2.1 `--allow-unsigned-playbook`, exit 4, `source` in the playbook result; verify on `analyze --rerun` and `evaluate`
- [x] 2.2 Refuse HTTPS URLs; verify that no request is made

## 3. Documentation (S)

- [x] 3.1 Local ADR 0025, usage page, CLI and configuration reference, regenerated `docs/reference`
