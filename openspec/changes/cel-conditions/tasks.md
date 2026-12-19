# Tasks

## 1. Engine (M)

- [x] 1.1 Compile and evaluate CEL with read tracking, `has()` and short-circuit; verify with tests on statuses, `has()`, comprehensions and missing roots
- [x] 1.2 Register the regis functions; verify each with a test

## 2. Rules and playbook (M)

- [x] 2.1 Rewrite every shipped criterion and playbook in CEL; verify that each compiles and passes the load-time check
- [x] 2.2 Add the `error` status to the evaluator, verdict, reports and schemas; verify that it breaches at every fail level
- [x] 2.3 Check condition paths when the playbook loads; verify that a misspelt field refuses the playbook

## 3. Packaging (S)

- [x] 3.1 Replace the dependency and build `google-re2` in the image; verify with the image smoke test

## 4. Documentation (S)

- [x] 4.1 Write local ADR 0024, an upgrade page, update concepts and regenerate `docs/reference`; verify with the lint task
