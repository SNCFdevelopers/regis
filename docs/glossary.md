# Glossary

The terms regis documentation, code comments, commits and pull requests use (ADR-0028). regis writes in English only, so there is one language column and no form to avoid yet. When the code and this page disagree, the code is right: report the gap.

The word "rule" used to mean four things. It is split into four layers: **finding**, **metric**, **criterion** and **rule**.

| english | definition |
| --- | --- |
| advisory mode | a run with `--meta-advisory`: a metadata violation is reported but does not fail the run, and the report says so. It never changes the verdict; not a derogation, which in uske is a lighter track |
| analyzer | a plugin (`BaseAnalyzer`) that inspects an image and produces findings, metrics and default criteria; registered under the `regis.analyzers` entry-point group |
| check | the `regis check` command only; never a synonym for criterion |
| component | an item of an SBOM's inventory; not a finding |
| conclusion | what a verdict says of the image in one word: `accepted`, `refused` or `inconclusive`. Absent when the playbook marks no tier with `accepts`. Placing or deploying the image stays the decision of the consumer |
| criterion | a reusable, parameterised condition an analyzer ships, such as `cve-count`; its parameters are `criterion.params` in CEL conditions. Formerly "default rule" or "template" |
| finding | a problem an analyzer detects locally |
| integration | a project outside this repository that runs regis or reads its report, such as `regis-gitlab`, `regis-action` or `regis-backstage` |
| metric | a value an analyzer exposes under `results.*`, which criteria read |
| outcome | what the rules of a run say in one word, on its trace: `failed`, `incomplete` or `passed` (`regis.outcome`). Not the conclusion, which depends on the tiers, nor the status of a span, which says whether regis worked |
| playbook | a YAML document (`apiVersion`, `kind`, `metadata`, `spec`) that binds criteria into rules, sorts images into tiers and describes the presentation |
| presentation | the `spec.presentation` section of a playbook, which drives how the report is rendered |
| report | the serialised output of a run, versioned by `schemaVersion`; the contract integrations read |
| rule | a policy decision in a playbook: a criterion with its options, a level and a slug |
| tier | the level a playbook places an image at, chosen by a condition over the rules' results |
| verdict | what regis says of one image, by digest, against one playbook: the tier reached, the result of each rule and, when the playbook marks the tiers that accept, the conclusion. What a consumer decides from it, such as placing the image, is not the verdict |
