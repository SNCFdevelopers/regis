# playbook.v1alpha1.Playbook

**Title:** playbook.v1alpha1.Playbook

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

**Description:** Schema for regis Playbook resources (Kubernetes-style envelope).

| Property                     | Pattern | Type   | Deprecated | Definition | Title/Description                                                    |
| ---------------------------- | ------- | ------ | ---------- | ---------- | -------------------------------------------------------------------- |
| + [apiVersion](#apiVersion ) | No      | const  | No         | -          | API group and version. Must equal 'regis.io/v1alpha1'.               |
| + [kind](#kind )             | No      | const  | No         | -          | Resource kind. Must equal 'Playbook'.                                |
| + [metadata](#metadata )     | No      | object | No         | -          | -                                                                    |
| + [spec](#spec )             | No      | object | No         | -          | Playbook body: rules, tiers, badges, presentation, links, analyzers. |

## <a name="apiVersion"></a>1. ![Required](https://img.shields.io/badge/Required-blue) Property `apiVersion`

|          |         |
| -------- | ------- |
| **Type** | `const` |

**Description:** API group and version. Must equal 'regis.io/v1alpha1'.

Specific value: `"regis.io/v1alpha1"`

## <a name="kind"></a>2. ![Required](https://img.shields.io/badge/Required-blue) Property `kind`

|          |         |
| -------- | ------- |
| **Type** | `const` |

**Description:** Resource kind. Must equal 'Playbook'.

Specific value: `"Playbook"`

## <a name="metadata"></a>3. ![Required](https://img.shields.io/badge/Required-blue) Property `metadata`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                | Pattern | Type   | Deprecated | Definition | Title/Description                                                         |
| --------------------------------------- | ------- | ------ | ---------- | ---------- | ------------------------------------------------------------------------- |
| + [name](#metadata_name )               | No      | string | No         | -          | Machine identifier (RFC 1123 DNS label): lowercase alphanumerics and '-'. |
| - [title](#metadata_title )             | No      | string | No         | -          | Human-readable display name.                                              |
| - [description](#metadata_description ) | No      | string | No         | -          | Human-readable description of what this playbook evaluates.               |
| + [labels](#metadata_labels )           | No      | object | No         | -          | -                                                                         |
| - [annotations](#metadata_annotations ) | No      | object | No         | -          | Free-form non-identifying metadata.                                       |

### <a name="metadata_name"></a>3.1. ![Required](https://img.shields.io/badge/Required-blue) Property `name`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Machine identifier (RFC 1123 DNS label): lowercase alphanumerics and '-'.

| Restrictions                      |                                                                                                                                   |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| **Max length**                    | 63                                                                                                                                |
| **Must match regular expression** | ```^[a-z0-9]([-a-z0-9]*[a-z0-9])?$``` [Test](https://regex101.com/?regex=%5E%5Ba-z0-9%5D%28%5B-a-z0-9%5D%2A%5Ba-z0-9%5D%29%3F%24) |

### <a name="metadata_title"></a>3.2. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `title`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Human-readable display name.

### <a name="metadata_description"></a>3.3. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `description`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Human-readable description of what this playbook evaluates.

### <a name="metadata_labels"></a>3.4. ![Required](https://img.shields.io/badge/Required-blue) Property `labels`

|                           |                                                                                                              |
| ------------------------- | ------------------------------------------------------------------------------------------------------------ |
| **Type**                  | `object`                                                                                                     |
| **Additional properties** | [![Should-conform](https://img.shields.io/badge/Should-conform-blue)](#metadata_labels_additionalProperties) |

| Property                                                                 | Pattern | Type   | Deprecated | Definition | Title/Description                             |
| ------------------------------------------------------------------------ | ------- | ------ | ---------- | ---------- | --------------------------------------------- |
| + [app.kubernetes.io/version](#metadata_labels_appkubernetesio/version ) | No      | string | No         | -          | SemVer of the playbook bundle (e.g. "1.2.3"). |
| - [](#metadata_labels_additionalProperties )                             | No      | string | No         | -          | -                                             |

#### <a name="metadata_labels_appkubernetesio/version"></a>3.4.1. ![Required](https://img.shields.io/badge/Required-blue) Property `app.kubernetes.io/version`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** SemVer of the playbook bundle (e.g. "1.2.3").

| Restrictions                      |                                                                                                                                                                                      |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Must match regular expression** | ```^(0\|[1-9]\d*)\.(0\|[1-9]\d*)\.(0\|[1-9]\d*)$``` [Test](https://regex101.com/?regex=%5E%280%7C%5B1-9%5D%5Cd%2A%29%5C.%280%7C%5B1-9%5D%5Cd%2A%29%5C.%280%7C%5B1-9%5D%5Cd%2A%29%24) |

#### <a name="metadata_labels_additionalProperties"></a>3.4.2. Property `additionalProperties`

|          |          |
| -------- | -------- |
| **Type** | `string` |

### <a name="metadata_annotations"></a>3.5. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `annotations`

|                           |                                                                                                                   |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                                                          |
| **Additional properties** | [![Should-conform](https://img.shields.io/badge/Should-conform-blue)](#metadata_annotations_additionalProperties) |

**Description:** Free-form non-identifying metadata.

| Property                                          | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#metadata_annotations_additionalProperties ) | No      | string | No         | -          | -                 |

#### <a name="metadata_annotations_additionalProperties"></a>3.5.1. Property `additionalProperties`

|          |          |
| -------- | -------- |
| **Type** | `string` |

## <a name="spec"></a>4. ![Required](https://img.shields.io/badge/Required-blue) Property `spec`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

**Description:** Playbook body: rules, tiers, badges, presentation, links, analyzers.

| Property                              | Pattern | Type            | Deprecated | Definition | Title/Description                                                                                                                                                                 |
| ------------------------------------- | ------- | --------------- | ---------- | ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| - [analyzers](#spec_analyzers )       | No      | array of string | No         | -          | Analyzers to run although no rule reads them, for results that only a template shows. \`regis analyze --playbook\` runs the analyzers its rules and expressions read, plus these. |
| - [links](#spec_links )               | No      | array of object | No         | -          | Optional custom links to display as actions for this playbook.                                                                                                                    |
| - [presentation](#spec_presentation ) | No      | object          | No         | -          | Platform-neutral presentation directives surfaced to downstream integrations (labels, checklists, templates).                                                                     |
| - [rules](#spec_rules )               | No      | array of object | No         | -          | Custom rule overrides or template instantiations.                                                                                                                                 |
| - [tiers](#spec_tiers )               | No      | array of object | No         | -          | Compliance tier thresholds. Each tier is awarded when its CEL condition is true, evaluated in order.                                                                              |
| - [badges](#spec_badges )             | No      | array of object | No         | -          | Dynamic status badges displayed in the report header. Each badge is shown when its CEL condition is true.                                                                         |

### <a name="spec_analyzers"></a>4.1. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `analyzers`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Analyzers to run although no rule reads them, for results that only a template shows. `regis analyze --playbook` runs the analyzers its rules and expressions read, plus these.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | True               |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be          | Description                                             |
| ---------------------------------------- | ------------------------------------------------------- |
| [analyzers items](#spec_analyzers_items) | Analyzer name, as 'regis list' prints it (e.g. 'size'). |

#### <a name="spec_analyzers_items"></a>4.1.1. analyzers items

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Analyzer name, as `regis list` prints it (e.g. 'size').

### <a name="spec_links"></a>4.2. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `links`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

**Description:** Optional custom links to display as actions for this playbook.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be  | Description |
| -------------------------------- | ----------- |
| [links items](#spec_links_items) | -           |

#### <a name="spec_links_items"></a>4.2.1. links items

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                    | Pattern | Type   | Deprecated | Definition           | Title/Description                                                                                                                                                                                                                                                                                                                                                                                               |
| ------------------------------------------- | ------- | ------ | ---------- | -------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| + [label](#spec_links_items_label )         | No      | string | No         | -                    | Display label for the link.                                                                                                                                                                                                                                                                                                                                                                                     |
| + [url](#spec_links_items_url )             | No      | string | No         | -                    | URL template which can use {metadata[key]} placeholders or Jinja2 syntax.                                                                                                                                                                                                                                                                                                                                       |
| - [condition](#spec_links_items_condition ) | No      | string | No         | In #/$defs/condition | A CEL expression (https://cel.dev) that returns a bool. It reads \`request\`, \`results\`, \`metadata\`, and in a rule \`criterion\`; tiers, badges, links and presentation also read \`rules\` (by slug) and \`rules_summary\`. It is compiled, and its \`results.<analyzer>\` fields checked, when the playbook loads. A condition that reads a missing field is \`incomplete\`; \`has(x.y)\` tests presence. |

##### <a name="spec_links_items_label"></a>4.2.1.1. Property `label`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Display label for the link.

##### <a name="spec_links_items_url"></a>4.2.1.2. Property `url`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** URL template which can use {metadata[key]} placeholders or Jinja2 syntax.

##### <a name="spec_links_items_condition"></a>4.2.1.3. Property `condition`

|                |                   |
| -------------- | ----------------- |
| **Type**       | `string`          |
| **Defined in** | #/$defs/condition |

**Description:** A CEL expression (https://cel.dev) that returns a bool. It reads `request`, `results`, `metadata`, and in a rule `criterion`; tiers, badges, links and presentation also read `rules` (by slug) and `rules_summary`. It is compiled, and its `results.<analyzer>` fields checked, when the playbook loads. A condition that reads a missing field is `incomplete`; `has(x.y)` tests presence.

| Restrictions   |   |
| -------------- | - |
| **Min length** | 1 |

### <a name="spec_presentation"></a>4.3. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `presentation`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

**Description:** Platform-neutral presentation directives surfaced to downstream integrations (labels, checklists, templates).

| Property                                       | Pattern | Type            | Deprecated | Definition | Title/Description                                                               |
| ---------------------------------------------- | ------- | --------------- | ---------- | ---------- | ------------------------------------------------------------------------------- |
| - [badges](#spec_presentation_badges )         | No      | array of string | No         | -          | Badge slugs to surface as labels for consuming integrations.                    |
| - [checklists](#spec_presentation_checklists ) | No      | array of object | No         | -          | Conditional checklists surfaced by integrations (e.g. in an MR/PR description). |
| - [templates](#spec_presentation_templates )   | No      | array of object | No         | -          | Conditional Cookiecutter templates surfaced to integrations.                    |

#### <a name="spec_presentation_badges"></a>4.3.1. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `badges`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Badge slugs to surface as labels for consuming integrations.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                 | Description |
| ----------------------------------------------- | ----------- |
| [badges items](#spec_presentation_badges_items) | -           |

##### <a name="spec_presentation_badges_items"></a>4.3.1.1. badges items

|          |          |
| -------- | -------- |
| **Type** | `string` |

#### <a name="spec_presentation_checklists"></a>4.3.2. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `checklists`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

**Description:** Conditional checklists surfaced by integrations (e.g. in an MR/PR description).

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                         | Description |
| ------------------------------------------------------- | ----------- |
| [checklists items](#spec_presentation_checklists_items) | -           |

##### <a name="spec_presentation_checklists_items"></a>4.3.2.1. checklists items

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                              | Pattern | Type   | Deprecated | Definition | Title/Description                |
| ----------------------------------------------------- | ------- | ------ | ---------- | ---------- | -------------------------------- |
| - [title](#spec_presentation_checklists_items_title ) | No      | string | No         | -          | Display title for the checklist. |
| + [items](#spec_presentation_checklists_items_items ) | No      | array  | No         | -          | Items in this checklist.         |

###### <a name="spec_presentation_checklists_items_title"></a>4.3.2.1.1. Property `title`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Display title for the checklist.

###### <a name="spec_presentation_checklists_items_items"></a>4.3.2.1.2. Property `items`

|          |         |
| -------- | ------- |
| **Type** | `array` |

**Description:** Items in this checklist.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                   | Description |
| ----------------------------------------------------------------- | ----------- |
| [checklist_item](#spec_presentation_checklists_items_items_items) | -           |

###### <a name="spec_presentation_checklists_items_items_items"></a>4.3.2.1.2.1. checklist_item

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |
| **Defined in**            | #/$defs/checklist_item                                         |

| Property                                                                | Pattern | Type   | Deprecated | Definition                                        | Title/Description                                                                                           |
| ----------------------------------------------------------------------- | ------- | ------ | ---------- | ------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| + [label](#spec_presentation_checklists_items_items_items_label )       | No      | string | No         | -                                                 | Text of the checkbox item.                                                                                  |
| - [show_if](#spec_presentation_checklists_items_items_items_show_if )   | No      | string | No         | Same as [condition](#spec_links_items_condition ) | Optional CEL condition. The item is included only when it is true.                                          |
| - [check_if](#spec_presentation_checklists_items_items_items_check_if ) | No      | string | No         | Same as [condition](#spec_links_items_condition ) | Optional CEL condition. When it is true, the checkbox renders checked (- [x]); otherwise unchecked (- [ ]). |

###### <a name="spec_presentation_checklists_items_items_items_label"></a>4.3.2.1.2.1.1. Property `label`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Text of the checkbox item.

###### <a name="spec_presentation_checklists_items_items_items_show_if"></a>4.3.2.1.2.1.2. Property `show_if`

|                        |                                          |
| ---------------------- | ---------------------------------------- |
| **Type**               | `string`                                 |
| **Same definition as** | [condition](#spec_links_items_condition) |

**Description:** Optional CEL condition. The item is included only when it is true.

###### <a name="spec_presentation_checklists_items_items_items_check_if"></a>4.3.2.1.2.1.3. Property `check_if`

|                        |                                          |
| ---------------------- | ---------------------------------------- |
| **Type**               | `string`                                 |
| **Same definition as** | [condition](#spec_links_items_condition) |

**Description:** Optional CEL condition. When it is true, the checkbox renders checked (- [x]); otherwise unchecked (- [ ]).

#### <a name="spec_presentation_templates"></a>4.3.3. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `templates`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

**Description:** Conditional Cookiecutter templates surfaced to integrations.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                       | Description |
| ----------------------------------------------------- | ----------- |
| [templates items](#spec_presentation_templates_items) | -           |

##### <a name="spec_presentation_templates_items"></a>4.3.3.1. templates items

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `combining`                                                    |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                     | Pattern | Type   | Deprecated | Definition                                        | Title/Description                                                                                                                                                                                                                                                                                                                                                                                               |
| ------------------------------------------------------------ | ------- | ------ | ---------- | ------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| - [url](#spec_presentation_templates_items_url )             | No      | string | No         | -                                                 | Cookiecutter template URL or local path (a git URL is cloned).                                                                                                                                                                                                                                                                                                                                                  |
| - [package](#spec_presentation_templates_items_package )     | No      | string | No         | -                                                 | Installed Python package shipping the template (e.g. 'regis'); resolved to a local path with 'directory', so no clone is performed.                                                                                                                                                                                                                                                                             |
| - [directory](#spec_presentation_templates_items_directory ) | No      | string | No         | -                                                 | Subdirectory containing the template (relative to the repo for 'url', or to the package root for 'package').                                                                                                                                                                                                                                                                                                    |
| - [condition](#spec_presentation_templates_items_condition ) | No      | string | No         | Same as [condition](#spec_links_items_condition ) | A CEL expression (https://cel.dev) that returns a bool. It reads \`request\`, \`results\`, \`metadata\`, and in a rule \`criterion\`; tiers, badges, links and presentation also read \`rules\` (by slug) and \`rules_summary\`. It is compiled, and its \`results.<analyzer>\` fields checked, when the playbook loads. A condition that reads a missing field is \`incomplete\`; \`has(x.y)\` tests presence. |

| Any of(Option)                                        |
| ----------------------------------------------------- |
| [item 0](#spec_presentation_templates_items_anyOf_i0) |
| [item 1](#spec_presentation_templates_items_anyOf_i1) |

###### <a name="spec_presentation_templates_items_anyOf_i0"></a>4.3.3.1.1. Property `item 0`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_2"></a>4.3.3.1.1.1. The following properties are required
* url

###### <a name="spec_presentation_templates_items_anyOf_i1"></a>4.3.3.1.2. Property `item 1`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_3"></a>4.3.3.1.2.1. The following properties are required
* package

###### <a name="spec_presentation_templates_items_url"></a>4.3.3.1.3. Property `url`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Cookiecutter template URL or local path (a git URL is cloned).

###### <a name="spec_presentation_templates_items_package"></a>4.3.3.1.4. Property `package`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Installed Python package shipping the template (e.g. 'regis'); resolved to a local path with 'directory', so no clone is performed.

###### <a name="spec_presentation_templates_items_directory"></a>4.3.3.1.5. Property `directory`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Subdirectory containing the template (relative to the repo for 'url', or to the package root for 'package').

###### <a name="spec_presentation_templates_items_condition"></a>4.3.3.1.6. Property `condition`

|                        |                                          |
| ---------------------- | ---------------------------------------- |
| **Type**               | `string`                                 |
| **Same definition as** | [condition](#spec_links_items_condition) |

**Description:** A CEL expression (https://cel.dev) that returns a bool. It reads `request`, `results`, `metadata`, and in a rule `criterion`; tiers, badges, links and presentation also read `rules` (by slug) and `rules_summary`. It is compiled, and its `results.<analyzer>` fields checked, when the playbook loads. A condition that reads a missing field is `incomplete`; `has(x.y)` tests presence.

### <a name="spec_rules"></a>4.4. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `rules`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

**Description:** Custom rule overrides or template instantiations.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be  | Description |
| -------------------------------- | ----------- |
| [rules items](#spec_rules_items) | -           |

#### <a name="spec_rules_items"></a>4.4.1. rules items

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `combining`                                                    |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                    | Pattern | Type             | Deprecated | Definition | Title/Description                                                                      |
| ------------------------------------------- | ------- | ---------------- | ---------- | ---------- | -------------------------------------------------------------------------------------- |
| - [slug](#spec_rules_items_slug )           | No      | string           | No         | -          | Unique identifier for the rule instance.                                               |
| - [provider](#spec_rules_items_provider )   | No      | string           | No         | -          | Analyzer name (e.g. 'cve').                                                            |
| - [criterion](#spec_rules_items_criterion ) | No      | string           | No         | -          | Criterion template name within the provider (e.g. 'cve-max').                          |
| - [rule](#spec_rules_items_rule )           | No      | string           | No         | -          | (Deprecated) Alias of 'criterion'. Template name within the provider (e.g. 'cve-max'). |
| - [options](#spec_rules_items_options )     | No      | object           | No         | -          | Configuration parameters for the rule template.                                        |
| - [enable](#spec_rules_items_enable )       | No      | boolean          | No         | -          | Whether to enable this rule.                                                           |
| - [level](#spec_rules_items_level )         | No      | enum (of string) | No         | -          | Severity level of the rule.                                                            |
| - [tags](#spec_rules_items_tags )           | No      | array of string  | No         | -          | Arbitrary tags.                                                                        |
| - [messages](#spec_rules_items_messages )   | No      | object           | No         | -          | -                                                                                      |

| All of(Requirement)                    |
| -------------------------------------- |
| [item 0](#spec_rules_items_allOf_i0)   |
| [item 1](#spec_rules_items_allOf_i1)   |
| [item 2](#spec_rules_items_allOf_i2)   |
| [item 3](#spec_rules_items_allOf_i3)   |
| [item 4](#spec_rules_items_allOf_i4)   |
| [item 5](#spec_rules_items_allOf_i5)   |
| [item 6](#spec_rules_items_allOf_i6)   |
| [item 7](#spec_rules_items_allOf_i7)   |
| [item 8](#spec_rules_items_allOf_i8)   |
| [item 9](#spec_rules_items_allOf_i9)   |
| [item 10](#spec_rules_items_allOf_i10) |
| [item 11](#spec_rules_items_allOf_i11) |
| [item 12](#spec_rules_items_allOf_i12) |
| [item 13](#spec_rules_items_allOf_i13) |
| [item 14](#spec_rules_items_allOf_i14) |
| [item 15](#spec_rules_items_allOf_i15) |
| [item 16](#spec_rules_items_allOf_i16) |
| [item 17](#spec_rules_items_allOf_i17) |
| [item 18](#spec_rules_items_allOf_i18) |
| [item 19](#spec_rules_items_allOf_i19) |
| [item 20](#spec_rules_items_allOf_i20) |
| [item 21](#spec_rules_items_allOf_i21) |
| [item 22](#spec_rules_items_allOf_i22) |
| [item 23](#spec_rules_items_allOf_i23) |

##### <a name="spec_rules_items_allOf_i0"></a>4.4.1.1. Property `item 0`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_4"></a>4.4.1.1.1. If (provider = "provenance")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i0_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i0_then_options"></a>4.4.1.1.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                      | Pattern | Type  | Deprecated | Definition | Title/Description                                                                                      |
| ------------------------------------------------------------- | ------- | ----- | ---------- | ---------- | ------------------------------------------------------------------------------------------------------ |
| - [signers](#spec_rules_items_allOf_i0_then_options_signers ) | No      | array | No         | -          | Accepted signers: a keyless identity and OIDC issuer pair, or the fingerprint of a trusted public key. |

###### <a name="spec_rules_items_allOf_i0_then_options_signers"></a>4.4.1.1.1.1.1. Property `signers`

|          |         |
| -------- | ------- |
| **Type** | `array` |

**Description:** Accepted signers: a keyless identity and OIDC issuer pair, or the fingerprint of a trusted public key.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                        | Description |
| ---------------------------------------------------------------------- | ----------- |
| [signers items](#spec_rules_items_allOf_i0_then_options_signers_items) | -           |

###### <a name="spec_rules_items_allOf_i0_then_options_signers_items"></a>4.4.1.1.1.1.1.1. signers items

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `combining`                                                                 |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| One of(Option)                                                           |
| ------------------------------------------------------------------------ |
| [item 0](#spec_rules_items_allOf_i0_then_options_signers_items_oneOf_i0) |
| [item 1](#spec_rules_items_allOf_i0_then_options_signers_items_oneOf_i1) |

###### <a name="spec_rules_items_allOf_i0_then_options_signers_items_oneOf_i0"></a>4.4.1.1.1.1.1.1.1. Property `item 0`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| -------------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [identity](#spec_rules_items_allOf_i0_then_options_signers_items_oneOf_i0_identity ) | No      | string | No         | -          | -                 |
| + [issuer](#spec_rules_items_allOf_i0_then_options_signers_items_oneOf_i0_issuer )     | No      | string | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i0_then_options_signers_items_oneOf_i0_identity"></a>4.4.1.1.1.1.1.1.1.1. Property `identity`

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="spec_rules_items_allOf_i0_then_options_signers_items_oneOf_i0_issuer"></a>4.4.1.1.1.1.1.1.1.2. Property `issuer`

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="spec_rules_items_allOf_i0_then_options_signers_items_oneOf_i1"></a>4.4.1.1.1.1.1.1.2. Property `item 1`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                                     | Pattern | Type   | Deprecated | Definition | Title/Description                                                                       |
| ---------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | --------------------------------------------------------------------------------------- |
| + [key](#spec_rules_items_allOf_i0_then_options_signers_items_oneOf_i1_key ) | No      | string | No         | -          | \`sha256:\` and the lowercase hex SHA-256 of the public key's DER SubjectPublicKeyInfo. |

###### <a name="spec_rules_items_allOf_i0_then_options_signers_items_oneOf_i1_key"></a>4.4.1.1.1.1.1.1.2.1. Property `key`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** `sha256:` and the lowercase hex SHA-256 of the public key's DER SubjectPublicKeyInfo.

| Restrictions                      |                                                                                                     |
| --------------------------------- | --------------------------------------------------------------------------------------------------- |
| **Must match regular expression** | ```^sha256:[0-9a-f]{64}$``` [Test](https://regex101.com/?regex=%5Esha256%3A%5B0-9a-f%5D%7B64%7D%24) |

##### <a name="spec_rules_items_allOf_i1"></a>4.4.1.2. Property `item 1`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_5"></a>4.4.1.2.1. If (provider = "core")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i1_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i1_then_options"></a>4.4.1.2.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                      | Pattern | Type            | Deprecated | Definition | Title/Description                        |
| ------------------------------------------------------------- | ------- | --------------- | ---------- | ---------- | ---------------------------------------- |
| - [domains](#spec_rules_items_allOf_i1_then_options_domains ) | No      | array of string | No         | -          | Registry domains an image may come from. |

###### <a name="spec_rules_items_allOf_i1_then_options_domains"></a>4.4.1.2.1.1.1. Property `domains`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Registry domains an image may come from.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                        | Description |
| ---------------------------------------------------------------------- | ----------- |
| [domains items](#spec_rules_items_allOf_i1_then_options_domains_items) | -           |

###### <a name="spec_rules_items_allOf_i1_then_options_domains_items"></a>4.4.1.2.1.1.1.1. domains items

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="spec_rules_items_allOf_i2"></a>4.4.1.3. Property `item 2`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_6"></a>4.4.1.3.1. If (provider = "cve")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i2_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i2_then_options"></a>4.4.1.3.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                          | Pattern | Type    | Deprecated | Definition | Title/Description                        |
| ----------------------------------------------------------------- | ------- | ------- | ---------- | ---------- | ---------------------------------------- |
| - [max_count](#spec_rules_items_allOf_i2_then_options_max_count ) | No      | integer | No         | -          | Most vulnerabilities with a fix allowed. |

###### <a name="spec_rules_items_allOf_i2_then_options_max_count"></a>4.4.1.3.1.1.1. Property `max_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

**Description:** Most vulnerabilities with a fix allowed.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

##### <a name="spec_rules_items_allOf_i3"></a>4.4.1.4. Property `item 3`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_7"></a>4.4.1.4.1. If (provider = "cve")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i3_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i3_then_options"></a>4.4.1.4.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                          | Pattern | Type             | Deprecated | Definition | Title/Description                              |
| ----------------------------------------------------------------- | ------- | ---------------- | ---------- | ---------- | ---------------------------------------------- |
| - [level](#spec_rules_items_allOf_i3_then_options_level )         | No      | enum (of string) | No         | -          | Severity to count.                             |
| - [max_count](#spec_rules_items_allOf_i3_then_options_max_count ) | No      | integer          | No         | -          | Most vulnerabilities of that severity allowed. |

###### <a name="spec_rules_items_allOf_i3_then_options_level"></a>4.4.1.4.1.1.1. Property `level`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** Severity to count.

Must be one of:
* "critical"
* "high"
* "medium"
* "low"
* "negligible"
* "unknown"

###### <a name="spec_rules_items_allOf_i3_then_options_max_count"></a>4.4.1.4.1.1.2. Property `max_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

**Description:** Most vulnerabilities of that severity allowed.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

##### <a name="spec_rules_items_allOf_i4"></a>4.4.1.5. Property `item 4`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_8"></a>4.4.1.5.1. If (provider = "cve")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i4_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i4_then_options"></a>4.4.1.5.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                                                  | Pattern | Type             | Deprecated | Definition | Title/Description                                                                                       |
| ----------------------------------------------------------------------------------------- | ------- | ---------------- | ---------- | ---------- | ------------------------------------------------------------------------------------------------------- |
| - [level](#spec_rules_items_allOf_i4_then_options_level )                                 | No      | string           | No         | -          | Severity to count, case-insensitive (critical, high, medium, low, negligible, unknown), or any.         |
| - [max_count](#spec_rules_items_allOf_i4_then_options_max_count )                         | No      | integer          | No         | -          | Most matching vulnerabilities allowed.                                                                  |
| - [package_types](#spec_rules_items_allOf_i4_then_options_package_types )                 | No      | array of string  | No         | -          | Grype artifact types (deb, apk, rpm, go-module, binary, java-archive, python, npm, ...); empty for all. |
| - [exclude_package_types](#spec_rules_items_allOf_i4_then_options_exclude_package_types ) | No      | boolean          | No         | -          | Count every type except package_types.                                                                  |
| - [fix](#spec_rules_items_allOf_i4_then_options_fix )                                     | No      | enum (of string) | No         | -          | Count only vulnerabilities with a fix, or without one.                                                  |
| - [fix_states](#spec_rules_items_allOf_i4_then_options_fix_states )                       | No      | array of string  | No         | -          | Grype fix states to count; empty for any.                                                               |
| - [known_exploited](#spec_rules_items_allOf_i4_then_options_known_exploited )             | No      | enum (of string) | No         | -          | Count only vulnerabilities in CISA KEV, or only those outside it.                                       |
| - [min_epss](#spec_rules_items_allOf_i4_then_options_min_epss )                           | No      | number           | No         | -          | Lowest EPSS score counted; an entry without a score counts as 0.                                        |

###### <a name="spec_rules_items_allOf_i4_then_options_level"></a>4.4.1.5.1.1.1. Property `level`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Severity to count, case-insensitive (critical, high, medium, low, negligible, unknown), or any.

###### <a name="spec_rules_items_allOf_i4_then_options_max_count"></a>4.4.1.5.1.1.2. Property `max_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

**Description:** Most matching vulnerabilities allowed.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

###### <a name="spec_rules_items_allOf_i4_then_options_package_types"></a>4.4.1.5.1.1.3. Property `package_types`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Grype artifact types (deb, apk, rpm, go-module, binary, java-archive, python, npm, ...); empty for all.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                                    | Description |
| ---------------------------------------------------------------------------------- | ----------- |
| [package_types items](#spec_rules_items_allOf_i4_then_options_package_types_items) | -           |

###### <a name="spec_rules_items_allOf_i4_then_options_package_types_items"></a>4.4.1.5.1.1.3.1. package_types items

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="spec_rules_items_allOf_i4_then_options_exclude_package_types"></a>4.4.1.5.1.1.4. Property `exclude_package_types`

|          |           |
| -------- | --------- |
| **Type** | `boolean` |

**Description:** Count every type except package_types.

###### <a name="spec_rules_items_allOf_i4_then_options_fix"></a>4.4.1.5.1.1.5. Property `fix`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** Count only vulnerabilities with a fix, or without one.

Must be one of:
* "any"
* "available"
* "unavailable"

###### <a name="spec_rules_items_allOf_i4_then_options_fix_states"></a>4.4.1.5.1.1.6. Property `fix_states`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Grype fix states to count; empty for any.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                              | Description |
| ---------------------------------------------------------------------------- | ----------- |
| [fix_states items](#spec_rules_items_allOf_i4_then_options_fix_states_items) | -           |

###### <a name="spec_rules_items_allOf_i4_then_options_fix_states_items"></a>4.4.1.5.1.1.6.1. fix_states items

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="spec_rules_items_allOf_i4_then_options_known_exploited"></a>4.4.1.5.1.1.7. Property `known_exploited`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** Count only vulnerabilities in CISA KEV, or only those outside it.

Must be one of:
* "any"
* "yes"
* "no"

###### <a name="spec_rules_items_allOf_i4_then_options_min_epss"></a>4.4.1.5.1.1.8. Property `min_epss`

|          |          |
| -------- | -------- |
| **Type** | `number` |

**Description:** Lowest EPSS score counted; an entry without a score counts as 0.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |
| **Maximum**  | &le; 1 |

##### <a name="spec_rules_items_allOf_i5"></a>4.4.1.6. Property `item 5`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_9"></a>4.4.1.6.1. If (provider = "cve")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i5_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i5_then_options"></a>4.4.1.6.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                                                  | Pattern | Type             | Deprecated | Definition | Title/Description                                                                                       |
| ----------------------------------------------------------------------------------------- | ------- | ---------------- | ---------- | ---------- | ------------------------------------------------------------------------------------------------------- |
| - [level](#spec_rules_items_allOf_i5_then_options_level )                                 | No      | string           | No         | -          | Severity to count, case-insensitive (critical, high, medium, low, negligible, unknown), or any.         |
| - [max_count](#spec_rules_items_allOf_i5_then_options_max_count )                         | No      | integer          | No         | -          | Most matching vulnerabilities allowed.                                                                  |
| - [package_types](#spec_rules_items_allOf_i5_then_options_package_types )                 | No      | array of string  | No         | -          | Grype artifact types (deb, apk, rpm, go-module, binary, java-archive, python, npm, ...); empty for all. |
| - [exclude_package_types](#spec_rules_items_allOf_i5_then_options_exclude_package_types ) | No      | boolean          | No         | -          | Count every type except package_types.                                                                  |
| - [fix](#spec_rules_items_allOf_i5_then_options_fix )                                     | No      | enum (of string) | No         | -          | Count only vulnerabilities with a fix, or without one.                                                  |
| - [fix_states](#spec_rules_items_allOf_i5_then_options_fix_states )                       | No      | array of string  | No         | -          | Grype fix states to count; empty for any.                                                               |
| - [known_exploited](#spec_rules_items_allOf_i5_then_options_known_exploited )             | No      | enum (of string) | No         | -          | Count only vulnerabilities in CISA KEV, or only those outside it.                                       |
| - [min_epss](#spec_rules_items_allOf_i5_then_options_min_epss )                           | No      | number           | No         | -          | Lowest EPSS score counted; an entry without a score counts as 0.                                        |

###### <a name="spec_rules_items_allOf_i5_then_options_level"></a>4.4.1.6.1.1.1. Property `level`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Severity to count, case-insensitive (critical, high, medium, low, negligible, unknown), or any.

###### <a name="spec_rules_items_allOf_i5_then_options_max_count"></a>4.4.1.6.1.1.2. Property `max_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

**Description:** Most matching vulnerabilities allowed.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

###### <a name="spec_rules_items_allOf_i5_then_options_package_types"></a>4.4.1.6.1.1.3. Property `package_types`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Grype artifact types (deb, apk, rpm, go-module, binary, java-archive, python, npm, ...); empty for all.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                                    | Description |
| ---------------------------------------------------------------------------------- | ----------- |
| [package_types items](#spec_rules_items_allOf_i5_then_options_package_types_items) | -           |

###### <a name="spec_rules_items_allOf_i5_then_options_package_types_items"></a>4.4.1.6.1.1.3.1. package_types items

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="spec_rules_items_allOf_i5_then_options_exclude_package_types"></a>4.4.1.6.1.1.4. Property `exclude_package_types`

|          |           |
| -------- | --------- |
| **Type** | `boolean` |

**Description:** Count every type except package_types.

###### <a name="spec_rules_items_allOf_i5_then_options_fix"></a>4.4.1.6.1.1.5. Property `fix`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** Count only vulnerabilities with a fix, or without one.

Must be one of:
* "any"
* "available"
* "unavailable"

###### <a name="spec_rules_items_allOf_i5_then_options_fix_states"></a>4.4.1.6.1.1.6. Property `fix_states`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Grype fix states to count; empty for any.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                              | Description |
| ---------------------------------------------------------------------------- | ----------- |
| [fix_states items](#spec_rules_items_allOf_i5_then_options_fix_states_items) | -           |

###### <a name="spec_rules_items_allOf_i5_then_options_fix_states_items"></a>4.4.1.6.1.1.6.1. fix_states items

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="spec_rules_items_allOf_i5_then_options_known_exploited"></a>4.4.1.6.1.1.7. Property `known_exploited`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** Count only vulnerabilities in CISA KEV, or only those outside it.

Must be one of:
* "any"
* "yes"
* "no"

###### <a name="spec_rules_items_allOf_i5_then_options_min_epss"></a>4.4.1.6.1.1.8. Property `min_epss`

|          |          |
| -------- | -------- |
| **Type** | `number` |

**Description:** Lowest EPSS score counted; an entry without a score counts as 0.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |
| **Maximum**  | &le; 1 |

##### <a name="spec_rules_items_allOf_i6"></a>4.4.1.7. Property `item 6`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_10"></a>4.4.1.7.1. If (provider = "dockle")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i6_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i6_then_options"></a>4.4.1.7.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                          | Pattern | Type             | Deprecated | Definition | Title/Description                  |
| ----------------------------------------------------------------- | ------- | ---------------- | ---------- | ---------- | ---------------------------------- |
| - [level](#spec_rules_items_allOf_i6_then_options_level )         | No      | enum (of string) | No         | -          | Dockle level to count.             |
| - [max_count](#spec_rules_items_allOf_i6_then_options_max_count ) | No      | integer          | No         | -          | Most issues of that level allowed. |

###### <a name="spec_rules_items_allOf_i6_then_options_level"></a>4.4.1.7.1.1.1. Property `level`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** Dockle level to count.

Must be one of:
* "FATAL"
* "WARN"
* "INFO"
* "SKIP"
* "PASS"

###### <a name="spec_rules_items_allOf_i6_then_options_max_count"></a>4.4.1.7.1.1.2. Property `max_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

**Description:** Most issues of that level allowed.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

##### <a name="spec_rules_items_allOf_i7"></a>4.4.1.8. Property `item 7`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_11"></a>4.4.1.8.1. If (provider = "document")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i7_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i7_then_options"></a>4.4.1.8.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                    | Pattern | Type   | Deprecated | Definition | Title/Description   |
| ----------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ------------------- |
| - [source](#spec_rules_items_allOf_i7_then_options_source ) | No      | string | No         | -          | Name of a --source. |

###### <a name="spec_rules_items_allOf_i7_then_options_source"></a>4.4.1.8.1.1.1. Property `source`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Name of a --source.

##### <a name="spec_rules_items_allOf_i8"></a>4.4.1.9. Property `item 8`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_12"></a>4.4.1.9.1. If (provider = "document")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i8_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i8_then_options"></a>4.4.1.9.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                    | Pattern | Type   | Deprecated | Definition | Title/Description          |
| ----------------------------------------------------------- | ------- | ------ | ---------- | ---------- | -------------------------- |
| - [source](#spec_rules_items_allOf_i8_then_options_source ) | No      | string | No         | -          | Name of a --source.        |
| - [fact](#spec_rules_items_allOf_i8_then_options_fact )     | No      | string | No         | -          | Fact read from the source. |
| - [values](#spec_rules_items_allOf_i8_then_options_values ) | No      | array  | No         | -          | Values the fact may take.  |

###### <a name="spec_rules_items_allOf_i8_then_options_source"></a>4.4.1.9.1.1.1. Property `source`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Name of a --source.

###### <a name="spec_rules_items_allOf_i8_then_options_fact"></a>4.4.1.9.1.1.2. Property `fact`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Fact read from the source.

###### <a name="spec_rules_items_allOf_i8_then_options_values"></a>4.4.1.9.1.1.3. Property `values`

|          |         |
| -------- | ------- |
| **Type** | `array` |

**Description:** Values the fact may take.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | N/A                |

##### <a name="spec_rules_items_allOf_i9"></a>4.4.1.10. Property `item 9`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_13"></a>4.4.1.10.1. If (provider = "document")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i9_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i9_then_options"></a>4.4.1.10.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                              | Pattern | Type    | Deprecated | Definition | Title/Description                      |
| --------------------------------------------------------------------- | ------- | ------- | ---------- | ---------- | -------------------------------------- |
| - [source](#spec_rules_items_allOf_i9_then_options_source )           | No      | string  | No         | -          | Name of a --source.                    |
| - [fact](#spec_rules_items_allOf_i9_then_options_fact )               | No      | string  | No         | -          | Fact read from the source: a date.     |
| - [margin_days](#spec_rules_items_allOf_i9_then_options_margin_days ) | No      | integer | No         | -          | Days the date must lie ahead of today. |

###### <a name="spec_rules_items_allOf_i9_then_options_source"></a>4.4.1.10.1.1.1. Property `source`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Name of a --source.

###### <a name="spec_rules_items_allOf_i9_then_options_fact"></a>4.4.1.10.1.1.2. Property `fact`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Fact read from the source: a date.

###### <a name="spec_rules_items_allOf_i9_then_options_margin_days"></a>4.4.1.10.1.1.3. Property `margin_days`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

**Description:** Days the date must lie ahead of today.

##### <a name="spec_rules_items_allOf_i10"></a>4.4.1.11. Property `item 10`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_14"></a>4.4.1.11.1. If (provider = "freshness")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i10_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i10_then_options"></a>4.4.1.11.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                         | Pattern | Type   | Deprecated | Definition | Title/Description              |
| ---------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ------------------------------ |
| - [max_days](#spec_rules_items_allOf_i10_then_options_max_days ) | No      | number | No         | -          | Oldest image allowed, in days. |

###### <a name="spec_rules_items_allOf_i10_then_options_max_days"></a>4.4.1.11.1.1.1. Property `max_days`

|          |          |
| -------- | -------- |
| **Type** | `number` |

**Description:** Oldest image allowed, in days.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

##### <a name="spec_rules_items_allOf_i11"></a>4.4.1.12. Property `item 11`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_15"></a>4.4.1.12.1. If (provider = "hadolint")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i11_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i11_then_options"></a>4.4.1.12.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                           | Pattern | Type             | Deprecated | Definition | Title/Description                  |
| ------------------------------------------------------------------ | ------- | ---------------- | ---------- | ---------- | ---------------------------------- |
| - [level](#spec_rules_items_allOf_i11_then_options_level )         | No      | enum (of string) | No         | -          | Hadolint level to count.           |
| - [max_count](#spec_rules_items_allOf_i11_then_options_max_count ) | No      | integer          | No         | -          | Most issues of that level allowed. |

###### <a name="spec_rules_items_allOf_i11_then_options_level"></a>4.4.1.12.1.1.1. Property `level`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** Hadolint level to count.

Must be one of:
* "error"
* "warning"
* "info"
* "style"

###### <a name="spec_rules_items_allOf_i11_then_options_max_count"></a>4.4.1.12.1.1.2. Property `max_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

**Description:** Most issues of that level allowed.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

##### <a name="spec_rules_items_allOf_i12"></a>4.4.1.13. Property `item 12`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_16"></a>4.4.1.13.1. If (provider = "oci")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i12_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i12_then_options"></a>4.4.1.13.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                                     | Pattern | Type   | Deprecated | Definition | Title/Description               |
| ---------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ------------------------------- |
| - [forbidden_user](#spec_rules_items_allOf_i12_then_options_forbidden_user ) | No      | string | No         | -          | User the image must not run as. |

###### <a name="spec_rules_items_allOf_i12_then_options_forbidden_user"></a>4.4.1.13.1.1.1. Property `forbidden_user`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** User the image must not run as.

##### <a name="spec_rules_items_allOf_i13"></a>4.4.1.14. Property `item 13`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_17"></a>4.4.1.14.1. If (provider = "oci")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i13_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i13_then_options"></a>4.4.1.14.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                     | Pattern | Type   | Deprecated | Definition | Title/Description             |
| ------------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------------------- |
| - [max_mb](#spec_rules_items_allOf_i13_then_options_max_mb ) | No      | number | No         | -          | Largest image allowed, in MB. |

###### <a name="spec_rules_items_allOf_i13_then_options_max_mb"></a>4.4.1.14.1.1.1. Property `max_mb`

|          |          |
| -------- | -------- |
| **Type** | `number` |

**Description:** Largest image allowed, in MB.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

##### <a name="spec_rules_items_allOf_i14"></a>4.4.1.15. Property `item 14`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_18"></a>4.4.1.15.1. If (provider = "oci")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i14_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i14_then_options"></a>4.4.1.15.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                             | Pattern | Type    | Deprecated | Definition | Title/Description    |
| -------------------------------------------------------------------- | ------- | ------- | ---------- | ---------- | -------------------- |
| - [max_layers](#spec_rules_items_allOf_i14_then_options_max_layers ) | No      | integer | No         | -          | Most layers allowed. |

###### <a name="spec_rules_items_allOf_i14_then_options_max_layers"></a>4.4.1.15.1.1.1. Property `max_layers`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

**Description:** Most layers allowed.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

##### <a name="spec_rules_items_allOf_i15"></a>4.4.1.16. Property `item 15`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_19"></a>4.4.1.16.1. If (provider = "oci")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i15_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i15_then_options"></a>4.4.1.16.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                                   | Pattern | Type    | Deprecated | Definition | Title/Description         |
| -------------------------------------------------------------------------- | ------- | ------- | ---------- | ---------- | ------------------------- |
| - [min_platforms](#spec_rules_items_allOf_i15_then_options_min_platforms ) | No      | integer | No         | -          | Fewest platforms allowed. |

###### <a name="spec_rules_items_allOf_i15_then_options_min_platforms"></a>4.4.1.16.1.1.1. Property `min_platforms`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

**Description:** Fewest platforms allowed.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

##### <a name="spec_rules_items_allOf_i16"></a>4.4.1.17. Property `item 16`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_20"></a>4.4.1.17.1. If (provider = "oci")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i16_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i16_then_options"></a>4.4.1.17.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                           | Pattern | Type            | Deprecated | Definition | Title/Description                          |
| ------------------------------------------------------------------ | ------- | --------------- | ---------- | ---------- | ------------------------------------------ |
| - [platforms](#spec_rules_items_allOf_i16_then_options_platforms ) | No      | array of string | No         | -          | Platforms the image must provide, os/arch. |

###### <a name="spec_rules_items_allOf_i16_then_options_platforms"></a>4.4.1.17.1.1.1. Property `platforms`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Platforms the image must provide, os/arch.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                             | Description |
| --------------------------------------------------------------------------- | ----------- |
| [platforms items](#spec_rules_items_allOf_i16_then_options_platforms_items) | -           |

###### <a name="spec_rules_items_allOf_i16_then_options_platforms_items"></a>4.4.1.17.1.1.1.1. platforms items

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="spec_rules_items_allOf_i17"></a>4.4.1.18. Property `item 17`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_21"></a>4.4.1.18.1. If (provider = "oci")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i17_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i17_then_options"></a>4.4.1.18.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                           | Pattern | Type            | Deprecated | Definition | Title/Description                         |
| ------------------------------------------------------------------ | ------- | --------------- | ---------- | ---------- | ----------------------------------------- |
| - [platforms](#spec_rules_items_allOf_i17_then_options_platforms ) | No      | array of string | No         | -          | Platforms the image may provide, os/arch. |

###### <a name="spec_rules_items_allOf_i17_then_options_platforms"></a>4.4.1.18.1.1.1. Property `platforms`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Platforms the image may provide, os/arch.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                             | Description |
| --------------------------------------------------------------------------- | ----------- |
| [platforms items](#spec_rules_items_allOf_i17_then_options_platforms_items) | -           |

###### <a name="spec_rules_items_allOf_i17_then_options_platforms_items"></a>4.4.1.18.1.1.1.1. platforms items

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="spec_rules_items_allOf_i18"></a>4.4.1.19. Property `item 18`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_22"></a>4.4.1.19.1. If (provider = "oci")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i18_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i18_then_options"></a>4.4.1.19.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                           | Pattern | Type            | Deprecated | Definition | Title/Description                              |
| ------------------------------------------------------------------ | ------- | --------------- | ---------- | ---------- | ---------------------------------------------- |
| - [platforms](#spec_rules_items_allOf_i18_then_options_platforms ) | No      | array of string | No         | -          | Platforms the image must not provide, os/arch. |

###### <a name="spec_rules_items_allOf_i18_then_options_platforms"></a>4.4.1.19.1.1.1. Property `platforms`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Platforms the image must not provide, os/arch.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                             | Description |
| --------------------------------------------------------------------------- | ----------- |
| [platforms items](#spec_rules_items_allOf_i18_then_options_platforms_items) | -           |

###### <a name="spec_rules_items_allOf_i18_then_options_platforms_items"></a>4.4.1.19.1.1.1.1. platforms items

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="spec_rules_items_allOf_i19"></a>4.4.1.20. Property `item 19`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_23"></a>4.4.1.20.1. If (provider = "oci")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i19_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i19_then_options"></a>4.4.1.20.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                                   | Pattern | Type            | Deprecated | Definition | Title/Description           |
| -------------------------------------------------------------------------- | ------- | --------------- | ---------- | ---------- | --------------------------- |
| - [allowed_ports](#spec_rules_items_allOf_i19_then_options_allowed_ports ) | No      | array of string | No         | -          | Ports the image may expose. |

###### <a name="spec_rules_items_allOf_i19_then_options_allowed_ports"></a>4.4.1.20.1.1.1. Property `allowed_ports`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Ports the image may expose.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                                     | Description |
| ----------------------------------------------------------------------------------- | ----------- |
| [allowed_ports items](#spec_rules_items_allOf_i19_then_options_allowed_ports_items) | -           |

###### <a name="spec_rules_items_allOf_i19_then_options_allowed_ports_items"></a>4.4.1.20.1.1.1.1. allowed_ports items

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="spec_rules_items_allOf_i20"></a>4.4.1.21. Property `item 20`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_24"></a>4.4.1.21.1. If (provider = "oci")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i20_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i20_then_options"></a>4.4.1.21.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                     | Pattern | Type            | Deprecated | Definition | Title/Description            |
| ------------------------------------------------------------ | ------- | --------------- | ---------- | ---------- | ---------------------------- |
| - [labels](#spec_rules_items_allOf_i20_then_options_labels ) | No      | array of string | No         | -          | Labels the image must carry. |

###### <a name="spec_rules_items_allOf_i20_then_options_labels"></a>4.4.1.21.1.1.1. Property `labels`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Labels the image must carry.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                       | Description |
| --------------------------------------------------------------------- | ----------- |
| [labels items](#spec_rules_items_allOf_i20_then_options_labels_items) | -           |

###### <a name="spec_rules_items_allOf_i20_then_options_labels_items"></a>4.4.1.21.1.1.1.1. labels items

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="spec_rules_items_allOf_i21"></a>4.4.1.22. Property `item 21`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_25"></a>4.4.1.22.1. If (provider = "oci")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i21_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i21_then_options"></a>4.4.1.22.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                 | Pattern | Type            | Deprecated | Definition | Title/Description                             |
| -------------------------------------------------------- | ------- | --------------- | ---------- | ---------- | --------------------------------------------- |
| - [keys](#spec_rules_items_allOf_i21_then_options_keys ) | No      | array of string | No         | -          | Environment variables the image must not set. |

###### <a name="spec_rules_items_allOf_i21_then_options_keys"></a>4.4.1.22.1.1.1. Property `keys`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Environment variables the image must not set.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                   | Description |
| ----------------------------------------------------------------- | ----------- |
| [keys items](#spec_rules_items_allOf_i21_then_options_keys_items) | -           |

###### <a name="spec_rules_items_allOf_i21_then_options_keys_items"></a>4.4.1.22.1.1.1.1. keys items

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="spec_rules_items_allOf_i22"></a>4.4.1.23. Property `item 22`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_26"></a>4.4.1.23.1. If (provider = "sbom")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i22_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i22_then_options"></a>4.4.1.23.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                           | Pattern | Type            | Deprecated | Definition | Title/Description                 |
| ------------------------------------------------------------------ | ------- | --------------- | ---------- | ---------- | --------------------------------- |
| - [blocklist](#spec_rules_items_allOf_i22_then_options_blocklist ) | No      | array of string | No         | -          | SPDX license identifiers refused. |

###### <a name="spec_rules_items_allOf_i22_then_options_blocklist"></a>4.4.1.23.1.1.1. Property `blocklist`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** SPDX license identifiers refused.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                             | Description |
| --------------------------------------------------------------------------- | ----------- |
| [blocklist items](#spec_rules_items_allOf_i22_then_options_blocklist_items) | -           |

###### <a name="spec_rules_items_allOf_i22_then_options_blocklist_items"></a>4.4.1.23.1.1.1.1. blocklist items

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="spec_rules_items_allOf_i23"></a>4.4.1.24. Property `item 23`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_27"></a>4.4.1.24.1. If (provider = "scorecarddev")

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [options](#spec_rules_items_allOf_i23_then_options ) | No      | object | No         | -          | -                 |

###### <a name="spec_rules_items_allOf_i23_then_options"></a>4.4.1.24.1.1. Property `options`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                           | Pattern | Type   | Deprecated | Definition | Title/Description                       |
| ------------------------------------------------------------------ | ------- | ------ | ---------- | ---------- | --------------------------------------- |
| - [min_score](#spec_rules_items_allOf_i23_then_options_min_score ) | No      | number | No         | -          | Lowest OpenSSF Scorecard score allowed. |

###### <a name="spec_rules_items_allOf_i23_then_options_min_score"></a>4.4.1.24.1.1.1. Property `min_score`

|          |          |
| -------- | -------- |
| **Type** | `number` |

**Description:** Lowest OpenSSF Scorecard score allowed.

| Restrictions |         |
| ------------ | ------- |
| **Minimum**  | &ge; 0  |
| **Maximum**  | &le; 10 |

##### <a name="spec_rules_items_slug"></a>4.4.1.25. Property `slug`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Unique identifier for the rule instance.

##### <a name="spec_rules_items_provider"></a>4.4.1.26. Property `provider`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Analyzer name (e.g. 'cve').

##### <a name="spec_rules_items_criterion"></a>4.4.1.27. Property `criterion`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Criterion template name within the provider (e.g. 'cve-max').

##### <a name="spec_rules_items_rule"></a>4.4.1.28. Property `rule`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** (Deprecated) Alias of 'criterion'. Template name within the provider (e.g. 'cve-max').

##### <a name="spec_rules_items_options"></a>4.4.1.29. Property `options`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

**Description:** Configuration parameters for the rule template.

| Property                                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#spec_rules_items_options_additionalProperties ) | No      | object | No         | -          | -                 |

##### <a name="spec_rules_items_enable"></a>4.4.1.30. Property `enable`

|             |           |
| ----------- | --------- |
| **Type**    | `boolean` |
| **Default** | `true`    |

**Description:** Whether to enable this rule.

##### <a name="spec_rules_items_level"></a>4.4.1.31. Property `level`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** Severity level of the rule.

Must be one of:
* "info"
* "warning"
* "critical"
* "none"

##### <a name="spec_rules_items_tags"></a>4.4.1.32. Property `tags`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Arbitrary tags.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be            | Description |
| ------------------------------------------ | ----------- |
| [tags items](#spec_rules_items_tags_items) | -           |

###### <a name="spec_rules_items_tags_items"></a>4.4.1.32.1. tags items

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="spec_rules_items_messages"></a>4.4.1.33. Property `messages`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                   | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [pass](#spec_rules_items_messages_pass ) | No      | string | No         | -          | -                 |
| - [fail](#spec_rules_items_messages_fail ) | No      | string | No         | -          | -                 |

###### <a name="spec_rules_items_messages_pass"></a>4.4.1.33.1. Property `pass`

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="spec_rules_items_messages_fail"></a>4.4.1.33.2. Property `fail`

|          |          |
| -------- | -------- |
| **Type** | `string` |

### <a name="spec_tiers"></a>4.5. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `tiers`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

**Description:** Compliance tier thresholds. Each tier is awarded when its CEL condition is true, evaluated in order.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be  | Description |
| -------------------------------- | ----------- |
| [tiers items](#spec_tiers_items) | -           |

#### <a name="spec_tiers_items"></a>4.5.1. tiers items

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                    | Pattern | Type   | Deprecated | Definition                                        | Title/Description                                                                                                                                                                                                                                                                                                                                                                                               |
| ------------------------------------------- | ------- | ------ | ---------- | ------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| + [name](#spec_tiers_items_name )           | No      | string | No         | -                                                 | Tier name (e.g. Gold, Silver, Bronze).                                                                                                                                                                                                                                                                                                                                                                          |
| - [id](#spec_tiers_items_id )               | No      | string | No         | -                                                 | Optional stable identifier, for machines reading the report. Unique within the playbook; the name stays the displayed label.                                                                                                                                                                                                                                                                                    |
| - [icon](#spec_tiers_items_icon )           | No      | string | No         | -                                                 | Optional display icon (emoji) for the tier.                                                                                                                                                                                                                                                                                                                                                                     |
| + [condition](#spec_tiers_items_condition ) | No      | string | No         | Same as [condition](#spec_links_items_condition ) | A CEL expression (https://cel.dev) that returns a bool. It reads \`request\`, \`results\`, \`metadata\`, and in a rule \`criterion\`; tiers, badges, links and presentation also read \`rules\` (by slug) and \`rules_summary\`. It is compiled, and its \`results.<analyzer>\` fields checked, when the playbook loads. A condition that reads a missing field is \`incomplete\`; \`has(x.y)\` tests presence. |

##### <a name="spec_tiers_items_name"></a>4.5.1.1. Property `name`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Tier name (e.g. Gold, Silver, Bronze).

##### <a name="spec_tiers_items_id"></a>4.5.1.2. Property `id`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Optional stable identifier, for machines reading the report. Unique within the playbook; the name stays the displayed label.

| Restrictions                      |                                                                                                   |
| --------------------------------- | ------------------------------------------------------------------------------------------------- |
| **Must match regular expression** | ```^[a-z0-9][a-z0-9-]*$``` [Test](https://regex101.com/?regex=%5E%5Ba-z0-9%5D%5Ba-z0-9-%5D%2A%24) |

##### <a name="spec_tiers_items_icon"></a>4.5.1.3. Property `icon`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Optional display icon (emoji) for the tier.

##### <a name="spec_tiers_items_condition"></a>4.5.1.4. Property `condition`

|                        |                                          |
| ---------------------- | ---------------------------------------- |
| **Type**               | `string`                                 |
| **Same definition as** | [condition](#spec_links_items_condition) |

**Description:** A CEL expression (https://cel.dev) that returns a bool. It reads `request`, `results`, `metadata`, and in a rule `criterion`; tiers, badges, links and presentation also read `rules` (by slug) and `rules_summary`. It is compiled, and its `results.<analyzer>` fields checked, when the playbook loads. A condition that reads a missing field is `incomplete`; `has(x.y)` tests presence.

### <a name="spec_badges"></a>4.6. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `badges`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

**Description:** Dynamic status badges displayed in the report header. Each badge is shown when its CEL condition is true.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be    | Description |
| ---------------------------------- | ----------- |
| [badges items](#spec_badges_items) | -           |

#### <a name="spec_badges_items"></a>4.6.1. badges items

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                     | Pattern | Type             | Deprecated | Definition                                        | Title/Description                                                                                                                                                                                                                                                                                                                                                                                               |
| -------------------------------------------- | ------- | ---------------- | ---------- | ------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| + [slug](#spec_badges_items_slug )           | No      | string           | No         | -                                                 | Unique identifier for the badge.                                                                                                                                                                                                                                                                                                                                                                                |
| + [scope](#spec_badges_items_scope )         | No      | string           | No         | -                                                 | Category label displayed on the left part of the badge (e.g. CVE, Freshness).                                                                                                                                                                                                                                                                                                                                   |
| + [value](#spec_badges_items_value )         | No      | string           | No         | -                                                 | Value displayed on the right part of the badge.                                                                                                                                                                                                                                                                                                                                                                 |
| + [condition](#spec_badges_items_condition ) | No      | string           | No         | Same as [condition](#spec_links_items_condition ) | A CEL expression (https://cel.dev) that returns a bool. It reads \`request\`, \`results\`, \`metadata\`, and in a rule \`criterion\`; tiers, badges, links and presentation also read \`rules\` (by slug) and \`rules_summary\`. It is compiled, and its \`results.<analyzer>\` fields checked, when the playbook loads. A condition that reads a missing field is \`incomplete\`; \`has(x.y)\` tests presence. |
| + [class](#spec_badges_items_class )         | No      | enum (of string) | No         | -                                                 | Visual style class for the badge.                                                                                                                                                                                                                                                                                                                                                                               |

##### <a name="spec_badges_items_slug"></a>4.6.1.1. Property `slug`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Unique identifier for the badge.

##### <a name="spec_badges_items_scope"></a>4.6.1.2. Property `scope`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Category label displayed on the left part of the badge (e.g. CVE, Freshness).

##### <a name="spec_badges_items_value"></a>4.6.1.3. Property `value`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Value displayed on the right part of the badge.

##### <a name="spec_badges_items_condition"></a>4.6.1.4. Property `condition`

|                        |                                          |
| ---------------------- | ---------------------------------------- |
| **Type**               | `string`                                 |
| **Same definition as** | [condition](#spec_links_items_condition) |

**Description:** A CEL expression (https://cel.dev) that returns a bool. It reads `request`, `results`, `metadata`, and in a rule `criterion`; tiers, badges, links and presentation also read `rules` (by slug) and `rules_summary`. It is compiled, and its `results.<analyzer>` fields checked, when the playbook loads. A condition that reads a missing field is `incomplete`; `has(x.y)` tests presence.

##### <a name="spec_badges_items_class"></a>4.6.1.5. Property `class`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** Visual style class for the badge.

Must be one of:
* "success"
* "warning"
* "error"
* "information"

----------------------------------------------------------------------------------------------------------------------------
Generated using [json-schema-for-humans](https://github.com/coveooss/json-schema-for-humans)
