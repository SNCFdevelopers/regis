---
adr: ADR-0028
slug: writing
title: Writing
status: proposed
revision: 3
date:
authors: []
supersedes: []
check: npx --no-install ontrack-engineering-check ADR-0028
instructions:
  - "Write the term of the glossary at `writing.glossary`, never a form from the `avoid <language>` column of the language you are writing, in documentation, code comments, commit messages and pull requests."
  - "For a technical term the glossary lacks, follow `writing.loanwords`, and propose an entry in a pull request, which a person accepts."
  - "Keep each document within its `writing.reading_time` budget, at 200 words a minute; move what does not fit to the layer it belongs to instead of compressing it."
traits:
  writing:
    glossary:
    loanwords:
    reading_time:
      adr:
      change:
      docs:
      pull_request:
---

# Writing

## Status

Proposed

## Context

While these keys are empty, an agent **picks its own words**. In a
repository that writes in French it translates the terms the team says in
English: a merge request becomes a « requête de fusion », a fork a
« bifurcation », a webhook a « crochet Web ». These are the words of
GitLab's French interface, and agents reproduce them. The reader stops on
each one, and some are ambiguous: GitLab translates both *commit* and
*gate* as « validation ».

Nothing says **how long** a document may be either. An agent writes until
it has said everything, and a reader stops before the end: an ADR of 2,000
words takes ten minutes. Michael Nygard, whose format
[ADR-0001](ADR-0001-record-architecture-decisions.md) picks, asks for one
or two pages.

[ADR-0002](ADR-0002-localization.md) rules which language each medium is
written in, not which words. A word list is something a tool can check,
where a rule on style is not.

## Decision

**What ontrack-engineering fixes, whatever you rule:**

1. **An agent writes the glossary's term, never a form from the `avoid`
   column of the language it writes in**, in documentation, code comments,
   commit messages and pull requests.
2. **An agent that meets a term the glossary lacks may propose an entry**
   in a pull request. A person accepts it.
3. **[Vale](https://vale.sh/) checks the glossary in CI, and blocks.** Its
   rules are generated from the glossary, one style per language, never
   written by hand. For a language whose typography the generator knows,
   the style checks it too.

**The glossary** is one Markdown table: one column per language the
repository writes in, named as ADR-0002 names it (`english`, `french`);
for each language that has forms to avoid, an `avoid <language>` column
(`avoid french`) of comma-separated forms, each replaced by the row's value
in that language; and an optional `definition` column. A term kept in
English holds the same value in every language column. A row may hold a
phrase: a calque, avoided in one language, with its replacement. The
glossary is a reference page: a definition says in one sentence what the
term is, and why an entry was chosen goes in the pull request that adds it.

**With arc42** ([ADR-0010](ADR-0010-architecture-documentation.md)),
`12-glossary.md` holds a link to this glossary and no entry of its own:
the repository keeps one glossary.

**What ontrack-engineering recommends, and why.**

| Key | Recommended value | Reason |
| --- | --- | --- |
| `writing.glossary` | `docs/glossary.md` | beside the documentation ([ADR-0008](ADR-0008-documentation.md)), the same path with or without arc42 |
| `writing.loanwords` | `keep` | the team already says the English term; a translation the team never uses is a second name to learn. The cost: a reader who does not know the term finds no French one, so the `definition` column explains it |
| `writing.reading_time.adr` | `2` | each of your own ADRs (`docs/adr/local/`), read in two minutes. The imported ones are left out: you cannot edit them |
| `writing.reading_time.change` | `2` | each `proposal.md`, `design.md` and `tasks.md` of a change in progress (`openspec/changes/`). Spec deltas follow the behaviour they describe, and the archive is frozen |
| `writing.reading_time.docs` | `2` | each page under the documentation root ([ADR-0008](ADR-0008-documentation.md) `docs.root`), except the ADRs under `docs/adr/`. A how-to or explanation page that runs past two minutes holds two pages |
| `writing.reading_time.pull_request` | `1` | a pull request body. No file holds it, so only the instruction carries it |

**Reading time.** A minute is 200 words, a rate for a reader who reads
English as a second language. Fenced code does not count; tables do. A
document over budget is not shortened sentence by sentence: what does not
belong moves to its layer.

1. **`instructions:`**, copied into AGENTS.md and read in every session:
   the rules an agent breaks on any task. Three per ADR at most.
2. **The ADR body:** the decision.
3. **Everything else, outside the ADR:** what a check reads goes in the
   check's output, how to do a task in a skill or a how-to page,
   measurements in a page of the repository that measured them, and what
   changed in the Revisions list.

A rule is written once: when an instruction holds it, the body names it
and does not repeat it. In this revision the reading-time rules only warn;
blocking is left to a later one.

**A starting glossary.** Copy it to `writing.glossary`, then add and remove
rows. The forge terms' `avoid french` forms come from GitLab's French
interface; the calques are flagged by LanguageTool or Grammalecte (see
References), each with a French replacement. Single common
words (« porte », « contrôle », « validation ») are left out: they are right
in too many sentences for a blocking check. Add them if your texts allow.
Vale matches each form literally, so an inflected form is one more form.

| english | french | avoid french | definition |
| --- | --- | --- | --- |
| commit | commit | | a recorded change in the history |
| epic | epic | épopée, épopées | a group of issues that share a goal |
| fork | fork | bifurcation, bifurcations | a copy of a repository under another owner |
| gate | gate | contrôle d'approbation, contrôles d'approbation, contrôle de déploiement | a required check a change passes before it goes further |
| merge request | merge request | requête de fusion, requêtes de fusion, demande de fusion, demandes de fusion | GitLab's pull request |
| push | push | poussée, poussées | sending commits to a remote |
| snippet | snippet | extrait de code, extraits de code | a piece of code shared on its own |
| webhook | webhook | crochet Web, crochets Web | a call the forge makes when an event happens |
| address an issue | résoudre un problème | adresser un problème | |
| make sense | avoir du sens | faire du sens | |
| put the emphasis on | mettre l'accent sur | mettre l'emphase sur, mettre l’emphase sur | |
| focus on | se concentrer sur | mettre le focus sur | |
| assume that | présumer que | assumer que | |
| capitalize on | tirer parti de | capitaliser sur | |
| be in charge of | être chargé de | être en charge de, est en charge de, sont en charge de | |
| update | mettre à jour | mettre à date, mis à date | |
| to date | jusqu'à présent | jusqu'à date, jusqu’à date | |
| align with | aligner sur | aligner avec, aligné avec | |
| legacy code | code hérité | code legacy | |

For more entries, the [CNCF glossary](https://glossary.cncf.io/) and the
[Kubernetes glossary](https://kubernetes.io/docs/reference/glossary/) exist
in English and French: the English page gives the term, the French page's
title is a candidate for `avoid`.

**French typography** is the only one the generator knows: guillemets « »
rather than straight or English quotes, and a space before `;`, `:`, `!`
and `?`. Any space counts, no-break or not. `.vale.ini` names the style of
the documentation language ADR-0002 rules; a repository that writes in two
languages gives each its own section.

**Two optional hooks** give feedback before CI, with Vale pinned by mise
([ADR-0025](ADR-0025-tools.md)). `git commit --no-verify` skips a hook, so
CI stays the gate, and the check does not look for them. `pre-commit`
lints the staged Markdown files, as they are on disk:

```sh
files=$(git diff --cached --name-only --diff-filter=ACM -- '*.md')
[ -z "$files" ] || vale $files
```

`commit-msg` is the only place a commit message meets Vale. It drops git's
comment lines and the Conventional Commits prefix (`fix(adr): `), whose
colon French typography would flag, and uses the style of the commit
language ADR-0002 rules, named in `.vale/commit.ini`
(`StylesPath = styles`, then `[*]` and `BasedOnStyles = GlossaryFrench`):

```sh
grep -v '^#' "$1" | sed -E '1s/^[a-z]+(\([^)]*\))?!?: //' | vale --config=.vale/commit.ini --ext=.md
```

**Not checked:** pull request bodies, and the style of sentences beyond the
listed calques. For style, the suggested skills below help; no rule is
reliable enough to block a pull request.

Everything below disappears when you rule, from this sentence up to the
Consequences heading, which stays. To rule, follow the steps in
[ADR-0001](ADR-0001-record-architecture-decisions.md).

**Wire Vale**, in the same pull request:

1. Generate the styles, and again after every change to the glossary:
   `npx --no-install ontrack-engineering-glossary docs/glossary.md`. It
   writes `.vale/styles/Glossary<Language>/` for each language column that
   has something to check (`GlossaryFrench/Avoid.yml` and `Typography.yml`;
   `GlossaryEnglish/Avoid.yml` only with an `avoid english` column); commit
   them. A language with nothing to check needs no style in `.vale.ini`. It
   deletes nothing: remove a style yourself when its column goes.
2. Commit a `.vale.ini` naming the documentation language's style:

   ```ini
   StylesPath = .vale/styles
   # warning, not error: the reading-time rules warn.
   MinAlertLevel = warning

   [*.{md,mdx}]
   BasedOnStyles = GlossaryFrench

   # The glossary lists the forms to avoid: Avoid would flag every one.
   [docs/glossary.md]
   GlossaryFrench.Avoid = NO

   # One section per reading-time budget you rule as a number.
   [docs/adr/local/*.md]
   ReadingTime.Adr = YES

   # Vale's * crosses folders: name the files, then keep the archive out.
   [openspec/changes/*/{proposal,design,tasks}.md]
   ReadingTime.Change = YES

   [openspec/changes/archive/**/*.md]
   ReadingTime.Change = NO

   # With docs.root: docs. The ADRs stay out: adr covers your own.
   [docs/**/*.{md,mdx}]
   ReadingTime.Docs = YES

   [docs/adr/*/*.md]
   ReadingTime.Docs = NO
   ```

   Commit `.vale/styles/ReadingTime/Adr.yml`, `Change.yml` and `Docs.yml` for the
   budgets you rule as a number: `ontrack check` prints their content when
   they are missing or out of date. Each is a Vale `script` rule that reads
   the raw file, so table cells count: a `metric` rule never sees them.

   With `docs/en/` and `docs/fr/`, one section each:
   `[docs/en/**.md]` with `GlossaryEnglish`, `[docs/fr/**.md]` with
   `GlossaryFrench`. If the typography rule is too noisy for your texts,
   add `GlossaryFrench.Typography = NO` under the section.

3. Run Vale in a workflow. The action passes on errors unless told
   otherwise; pin it by commit SHA (ADR-0011) and pin Vale's `version`:

   ```yaml
   - uses: vale-cli/vale-action@<sha> # v3
     with:
       fail_on_error: true
       version: <x.y.z>
   ```

   A pipeline that runs `vale` itself pins it like any tool outside the
   package manager ([ADR-0025](ADR-0025-tools.md)).

**The `check:` line stays.** Once this ADR is `accepted`, `ontrack check`
runs it from your repository's root. With `writing.glossary` set to a path,
it fails when:

- the glossary is not tracked, holds no table, has no language column, has
  a plain `avoid` column or an `avoid <language>` column with no
  `<language>` column, lists a form twice under one `avoid <language>`,
  lists a form another row uses in that language, or lists forms on a row
  whose cell in that language is empty;
- a style the generator writes is not tracked or differs from what it
  writes, or a file under `.vale/styles/Glossary*/` is one it does not
  write;
- `.vale.ini` is not tracked or does not name the style of the
  documentation language ADR-0002 rules (`documentation`, else `default`),
  or the glossary has no column for that language; without that ruling,
  `.vale.ini` must name one of the generated styles;
- no workflow runs Vale so that it fails: the action with
  `fail_on_error: true`, or `vale` itself. On GitLab
  ([ADR-0011](ADR-0011-forge-and-ci.md) `forge.vendor: gitlab`), it looks
  for `vale` in `.gitlab-ci.yml`.

With `writing.reading_time`, for `adr`, `change` and `docs` ruled as a number, it
fails when the rule under `.vale/styles/ReadingTime/` is missing or does not
match the budget, when `.vale.ini` has no section enabling it, or when
`MinAlertLevel` is above `warning`, and prints what to write. `change` has
no files to check unless ADR-0016 rules `changes.framework: openspec`, and
`docs` none unless ADR-0008 rules a `docs.root`.

It does not run Vale on your prose, CI does. `writing.loanwords` is not
checked.

## Consequences

### Positive

- An agent knows which word to write, and a wrong one fails the pull
  request instead of reaching a reader.
- The team's vocabulary is written down once, and a newcomer reads it.
- A document over its budget is reported in the pull request that makes it.

### Negative

- The glossary is one more file to keep up, and the rule has to be
  generated again after each edit.
- An `avoid` form that is right in some sentence blocks it: rephrase, or
  narrow the form.
- A budget counts words, not clarity: a short document can still be
  unreadable.

### Neutral

- Pull request bodies, commit messages without the optional hook, and
  sentence style beyond the listed calques are left to the agent and the
  reviewer.

## Alternatives Considered

### The Vale rule as the glossary

No generator: the team edits the substitution file. It holds no
definition and no language column, and it is YAML a newcomer does not read
as a glossary.

### A check on sentence style

Readability scores and lists of banned phrases exist. None is reliable
enough to block a pull request without blocking good sentences too. Left
to skills.

### A budget per path

More flexible than one per type, and it lets a repository leave the
imported ADRs in scope, where nothing can be done about them.

### Translate every term (`loanwords: translate`)

One language throughout, which some organisations require of their
documentation. The translations are words the team does not say, and a
translated term can name two things (« validation »). A legitimate value
where a language policy applies.

### Keys added to ADR-0002

ADR-0002 rules languages, by medium. A new revision there would ask every
repository to rule again, for a list most English-only repositories do not
need.

## References

- Original to ontrack-engineering.
- [ADR-0001](ADR-0001-record-architecture-decisions.md): how ontrack-engineering ADRs are ruled on.
- [ADR-0002](ADR-0002-localization.md): the languages, which name the glossary's columns.
- [ADR-0008](ADR-0008-documentation.md): the documentation, and its prose style.
- [ADR-0010](ADR-0010-architecture-documentation.md): arc42's section 12.
- Vale: [substitution rules](https://docs.vale.sh/checks/substitution), [`.vale.ini`](https://docs.vale.sh/topics/.vale.ini), [vale-action](https://github.com/vale-cli/vale-action).
- [GitLab's French translation](https://gitlab.com/gitlab-org/gitlab/-/blob/master/locale/fr/gitlab.po), source of the starting forge terms' `avoid french` forms.
- [LanguageTool's French style rules](https://github.com/languagetool-org/languagetool/blob/master/languagetool-language-modules/fr/src/main/resources/org/languagetool/rules/fr/style.xml), category `CAT_CALQUES` (rules `ADRESSER_UN_PROBLEME`, `FAIRE_DU_SENS`, `METTRE_L_EMPHASE_SUR`, `METTRE_LE_FOCUS_SUR`, `ASSUMER_QUE`, `CAPITALISER_SUR`, `ETRE_EN_CHARGE`, `METTRE_A_DATE`, `JUSQUA_DATE`, `ALIGNER_AVEC`), and [Grammalecte](https://grammalecte.net/) (`code legacy`): sources of the starting calques. Cited, not copied.
- Read on 2026-12-02.
- Suggested skills: `write-for-humans` from `docs-hygiene@melodic-software`; `tighten-your-output` and `mind-your-maxims` from `discipline@melodic-software`, for sentence style.

**The keys.**

| Key | What it holds | Allowed values |
| --- | --- | --- |
| `writing.glossary` | where the glossary lives | a relative path, or `none` |
| `writing.loanwords` | what an agent does with an English term the glossary lacks | `keep` or `translate` |
| `writing.reading_time` | a reading budget in minutes, under `adr`, `change`, `docs` and `pull_request` | a positive whole number, or `none` |

**`rejected` means the repository keeps no glossary** and no reading
budget, and lets agents pick their words. Every key is required: an empty key is not a value. The value
is written in this file and nowhere else; whoever needs it links here. See
ADR-0001 for the check command.

**Revisions.** What changed in the convention at each revision, and what
a repository that already ruled must rule on again.

- Revision 2: a new key, `writing.reading_time` (`adr`, `change`, `docs`, `pull_request`; recommended 2, 2, 2 and 1 minutes), with a Vale rule that warns. Rule on `writing.reading_time`; nothing else to rule on again.
- Revision 3: the reading-time rule is a Vale `script` rule that counts the words of tables, as this ADR says it should; the `metric` rule of revision 2 counted none. The keys are unchanged: nothing to rule on again; replace `.vale/styles/ReadingTime/*.yml` with what the check prints. Pages heavy with tables may now warn.
