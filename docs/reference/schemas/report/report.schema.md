# report

**Title:** report

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

**Description:** Final report envelope produced by regis, containing request metadata and analyzer results.

| Property                           | Pattern | Type            | Deprecated | Definition                                   | Title/Description                                                                                                                       |
| ---------------------------------- | ------- | --------------- | ---------- | -------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| + [schemaVersion](#schemaVersion ) | No      | integer         | No         | -                                            | Report-structure contract version. Downstream consumers gate rendering on this. Distinct from \`version\` (package/snapshot).           |
| + [version](#version )             | No      | string or null  | No         | -                                            | Version of regis that generated this report.                                                                                            |
| - [tier](#tier )                   | No      | string or null  | No         | -                                            | The earned tier (e.g. Gold, Silver, Bronze) based on playbook conditions.                                                               |
| - [tier_id](#tier_id )             | No      | string          | No         | -                                            | Stable identifier of the earned tier, when the playbook declares one. Absent otherwise.                                                 |
| - [badges](#badges )               | No      | array of object | No         | -                                            | -                                                                                                                                       |
| - [metadata](#metadata )           | No      | object          | No         | -                                            | Arbitrary user-provided metadata (from --meta). Optional namespace exposed to rules as metadata.*.                                      |
| - [links](#links )                 | No      | array of object | No         | -                                            | Custom templated links.                                                                                                                 |
| + [request](#request )             | No      | object          | No         | -                                            | Metadata describing the analysis request.                                                                                               |
| - [producers](#producers )         | No      | object          | No         | -                                            | What produced each analyzer result, keyed by analyzer name. Tells a reader whether a result can be reused later. Since schemaVersion 7. |
| + [results](#results )             | No      | object          | No         | -                                            | Analyzer results keyed by analyzer name.                                                                                                |
| - [playbooks](#playbooks )         | No      | array           | No         | -                                            | List of evaluated playbook results.                                                                                                     |
| - [playbook](#playbook )           | No      | object          | No         | Same as [playbook.result](#playbooks_items ) | playbook.result                                                                                                                         |
| - [rules](#rules )                 | No      | array of object | No         | -                                            | List of unified rule results (promoted from playbooks[0]).                                                                              |
| - [rules_summary](#rules_summary ) | No      | object          | No         | -                                            | Summary of rule evaluation results.                                                                                                     |

## <a name="schemaVersion"></a>1. ![Required](https://img.shields.io/badge/Required-blue) Property `schemaVersion`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

**Description:** Report-structure contract version. Downstream consumers gate rendering on this. Distinct from `version` (package/snapshot).

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 1 |

## <a name="version"></a>2. ![Required](https://img.shields.io/badge/Required-blue) Property `version`

|          |                  |
| -------- | ---------------- |
| **Type** | `string or null` |

**Description:** Version of regis that generated this report.

## <a name="tier"></a>3. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `tier`

|          |                  |
| -------- | ---------------- |
| **Type** | `string or null` |

**Description:** The earned tier (e.g. Gold, Silver, Bronze) based on playbook conditions.

## <a name="tier_id"></a>4. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `tier_id`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Stable identifier of the earned tier, when the playbook declares one. Absent otherwise.

## <a name="badges"></a>5. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `badges`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be | Description |
| ------------------------------- | ----------- |
| [badges items](#badges_items)   | -           |

### <a name="badges_items"></a>5.1. badges items

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                        | Pattern | Type             | Deprecated | Definition | Title/Description                                  |
| ------------------------------- | ------- | ---------------- | ---------- | ---------- | -------------------------------------------------- |
| - [slug](#badges_items_slug )   | No      | string           | No         | -          | Unique identifier for the badge.                   |
| + [scope](#badges_items_scope ) | No      | string           | No         | -          | Domain of the badge (e.g., 'security', 'hygiene'). |
| - [value](#badges_items_value ) | No      | string or null   | No         | -          | Display value or grade (e.g., 'A', '95%').         |
| + [class](#badges_items_class ) | No      | enum (of string) | No         | -          | Visual style indicator.                            |
| - [label](#badges_items_label ) | No      | string           | No         | -          | The full label string (scope or scope: value).     |

#### <a name="badges_items_slug"></a>5.1.1. Property `slug`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Unique identifier for the badge.

#### <a name="badges_items_scope"></a>5.1.2. Property `scope`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Domain of the badge (e.g., 'security', 'hygiene').

#### <a name="badges_items_value"></a>5.1.3. Property `value`

|          |                  |
| -------- | ---------------- |
| **Type** | `string or null` |

**Description:** Display value or grade (e.g., 'A', '95%').

#### <a name="badges_items_class"></a>5.1.4. Property `class`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** Visual style indicator.

Must be one of:
* "success"
* "warning"
* "error"
* "information"

#### <a name="badges_items_label"></a>5.1.5. Property `label`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The full label string (scope or scope: value).

## <a name="metadata"></a>6. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `metadata`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

**Description:** Arbitrary user-provided metadata (from --meta). Optional namespace exposed to rules as metadata.*.

| Property                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#metadata_additionalProperties ) | No      | object | No         | -          | -                 |

## <a name="links"></a>7. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `links`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

**Description:** Custom templated links.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be | Description |
| ------------------------------- | ----------- |
| [links items](#links_items)     | -           |

### <a name="links_items"></a>7.1. links items

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                       | Pattern | Type   | Deprecated | Definition | Title/Description           |
| ------------------------------ | ------- | ------ | ---------- | ---------- | --------------------------- |
| + [label](#links_items_label ) | No      | string | No         | -          | Display label for the link. |
| + [url](#links_items_url )     | No      | string | No         | -          | Target URL.                 |

#### <a name="links_items_label"></a>7.1.1. Property `label`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Display label for the link.

#### <a name="links_items_url"></a>7.1.2. Property `url`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Target URL.

## <a name="request"></a>8. ![Required](https://img.shields.io/badge/Required-blue) Property `request`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

**Description:** Metadata describing the analysis request.

| Property                             | Pattern | Type            | Deprecated | Definition | Title/Description                                               |
| ------------------------------------ | ------- | --------------- | ---------- | ---------- | --------------------------------------------------------------- |
| + [url](#request_url )               | No      | string          | No         | -          | Original URL or image reference provided by the user.           |
| + [registry](#request_registry )     | No      | string          | No         | -          | Resolved registry hostname (e.g. registry-1.docker.io).         |
| + [repository](#request_repository ) | No      | string          | No         | -          | Full repository path (e.g. library/nginx).                      |
| + [tag](#request_tag )               | No      | string          | No         | -          | Image tag that was analyzed.                                    |
| - [digest](#request_digest )         | No      | string or null  | No         | -          | Resolved image manifest digest (e.g. sha256-xxx), if available. |
| + [analyzers](#request_analyzers )   | No      | array of string | No         | -          | List of analyzer names that were executed.                      |
| + [timestamp](#request_timestamp )   | No      | string          | No         | -          | ISO 8601 UTC timestamp of the analysis.                         |

### <a name="request_url"></a>8.1. ![Required](https://img.shields.io/badge/Required-blue) Property `url`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Original URL or image reference provided by the user.

### <a name="request_registry"></a>8.2. ![Required](https://img.shields.io/badge/Required-blue) Property `registry`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Resolved registry hostname (e.g. registry-1.docker.io).

### <a name="request_repository"></a>8.3. ![Required](https://img.shields.io/badge/Required-blue) Property `repository`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Full repository path (e.g. library/nginx).

### <a name="request_tag"></a>8.4. ![Required](https://img.shields.io/badge/Required-blue) Property `tag`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Image tag that was analyzed.

### <a name="request_digest"></a>8.5. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `digest`

|          |                  |
| -------- | ---------------- |
| **Type** | `string or null` |

**Description:** Resolved image manifest digest (e.g. sha256-xxx), if available.

### <a name="request_analyzers"></a>8.6. ![Required](https://img.shields.io/badge/Required-blue) Property `analyzers`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** List of analyzer names that were executed.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be             | Description |
| ------------------------------------------- | ----------- |
| [analyzers items](#request_analyzers_items) | -           |

#### <a name="request_analyzers_items"></a>8.6.1. analyzers items

|          |          |
| -------- | -------- |
| **Type** | `string` |

### <a name="request_timestamp"></a>8.7. ![Required](https://img.shields.io/badge/Required-blue) Property `timestamp`

|            |             |
| ---------- | ----------- |
| **Type**   | `string`    |
| **Format** | `date-time` |

**Description:** ISO 8601 UTC timestamp of the analysis.

## <a name="producers"></a>9. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `producers`

|                           |                                                                                                        |
| ------------------------- | ------------------------------------------------------------------------------------------------------ |
| **Type**                  | `object`                                                                                               |
| **Additional properties** | [![Should-conform](https://img.shields.io/badge/Should-conform-blue)](#producers_additionalProperties) |

**Description:** What produced each analyzer result, keyed by analyzer name. Tells a reader whether a result can be reused later. Since schemaVersion 7.

| Property                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| -------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#producers_additionalProperties ) | No      | object | No         | -          | -                 |

### <a name="producers_additionalProperties"></a>9.1. Property `additionalProperties`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                          | Pattern | Type             | Deprecated | Definition | Title/Description                                                                                                                                                                                                                                               |
| ----------------------------------------------------------------- | ------- | ---------------- | ---------- | ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| + [depends_on](#producers_additionalProperties_depends_on )       | No      | enum (of string) | No         | -          | What the result depends on: \`image\` (the image content alone, valid as long as the digest), \`database\` (the image and a database, see \`database\`), \`time\` (the date of the run or a remote state, never reusable) or \`call\` (what the caller passed). |
| - [tool](#producers_additionalProperties_tool )                   | No      | string           | No         | -          | External tool the analyzer runs (e.g. 'grype').                                                                                                                                                                                                                 |
| - [tool_version](#producers_additionalProperties_tool_version )   | No      | string           | No         | -          | Version of the tool binary that ran. Absent when it could not be read.                                                                                                                                                                                          |
| - [database](#producers_additionalProperties_database )           | No      | object           | No         | -          | The database the result was matched against.                                                                                                                                                                                                                    |
| - [inputs_digest](#producers_additionalProperties_inputs_digest ) | No      | string           | No         | -          | SHA-256 of the inputs the analyzer used, in canonical JSON (sorted keys, no spaces). Present only for an analyzer that reads inputs, such as \`endoflife\`. Two results for the same digest with different values had different inputs.                         |

#### <a name="producers_additionalProperties_depends_on"></a>9.1.1. ![Required](https://img.shields.io/badge/Required-blue) Property `depends_on`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** What the result depends on: `image` (the image content alone, valid as long as the digest), `database` (the image and a database, see `database`), `time` (the date of the run or a remote state, never reusable) or `call` (what the caller passed).

Must be one of:
* "image"
* "database"
* "time"
* "call"

#### <a name="producers_additionalProperties_tool"></a>9.1.2. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `tool`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** External tool the analyzer runs (e.g. 'grype').

#### <a name="producers_additionalProperties_tool_version"></a>9.1.3. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `tool_version`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Version of the tool binary that ran. Absent when it could not be read.

#### <a name="producers_additionalProperties_database"></a>9.1.4. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `database`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

**Description:** The database the result was matched against.

| Property                                                         | Pattern | Type   | Deprecated | Definition | Title/Description                 |
| ---------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | --------------------------------- |
| - [built_at](#producers_additionalProperties_database_built_at ) | No      | string | No         | -          | When the database was built.      |
| - [version](#producers_additionalProperties_database_version )   | No      | string | No         | -          | Schema version of the database.   |
| - [checksum](#producers_additionalProperties_database_checksum ) | No      | string | No         | -          | Checksum of the database archive. |

##### <a name="producers_additionalProperties_database_built_at"></a>9.1.4.1. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `built_at`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** When the database was built.

##### <a name="producers_additionalProperties_database_version"></a>9.1.4.2. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `version`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Schema version of the database.

##### <a name="producers_additionalProperties_database_checksum"></a>9.1.4.3. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `checksum`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Checksum of the database archive.

#### <a name="producers_additionalProperties_inputs_digest"></a>9.1.5. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `inputs_digest`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** SHA-256 of the inputs the analyzer used, in canonical JSON (sorted keys, no spaces). Present only for an analyzer that reads inputs, such as `endoflife`. Two results for the same digest with different values had different inputs.

| Restrictions                      |                                                                                                     |
| --------------------------------- | --------------------------------------------------------------------------------------------------- |
| **Must match regular expression** | ```^sha256:[0-9a-f]{64}$``` [Test](https://regex101.com/?regex=%5Esha256%3A%5B0-9a-f%5D%7B64%7D%24) |

## <a name="results"></a>10. ![Required](https://img.shields.io/badge/Required-blue) Property `results`

|                           |                                                                                                      |
| ------------------------- | ---------------------------------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                                             |
| **Additional properties** | [![Should-conform](https://img.shields.io/badge/Should-conform-blue)](#results_additionalProperties) |

**Description:** Analyzer results keyed by analyzer name.

| Property                             | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#results_additionalProperties ) | No      | object | No         | -          | -                 |

### <a name="results_additionalProperties"></a>10.1. Property `additionalProperties`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

## <a name="playbooks"></a>11. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `playbooks`

|          |         |
| -------- | ------- |
| **Type** | `array` |

**Description:** List of evaluated playbook results.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be     | Description                                                                        |
| ----------------------------------- | ---------------------------------------------------------------------------------- |
| [playbook.result](#playbooks_items) | Final playbook result produced by regis, containing metadata and analyzer results. |

### <a name="playbooks_items"></a>11.1. playbook.result

**Title:** playbook.result

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |
| **Defined in**            | ../playbook/result.schema.json                                              |

**Description:** Final playbook result produced by regis, containing metadata and analyzer results.

| Property                                                 | Pattern | Type            | Deprecated | Definition | Title/Description                                                                                       |
| -------------------------------------------------------- | ------- | --------------- | ---------- | ---------- | ------------------------------------------------------------------------------------------------------- |
| + [playbook_name](#playbooks_items_playbook_name )       | No      | string          | No         | -          | Identifier of the playbook that was executed.                                                           |
| - [playbook_version](#playbooks_items_playbook_version ) | No      | string or null  | No         | -          | SemVer of the playbook that produced this report.                                                       |
| - [ruleset_hash](#playbooks_items_ruleset_hash )         | No      | string          | No         | -          | Tamper-evident sha256 fingerprint of the resolved, enforced ruleset (sha256:<hex>).                     |
| - [source](#playbooks_items_source )                     | No      | object          | No         | -          | Where the playbook came from, when it was pulled from a registry (oci://). Absent for a local playbook. |
| - [api_version](#playbooks_items_api_version )           | No      | string or null  | No         | -          | apiVersion of the playbook that produced this result (e.g. "regis.io/v1alpha1").                        |
| - [sidebar](#playbooks_items_sidebar )                   | No      | object          | No         | -          | Sidebar navigation metadata for the report UI.                                                          |
| - [version](#playbooks_items_version )                   | No      | string or null  | No         | -          | Version of regis that generated this report.                                                            |
| - [tier](#playbooks_items_tier )                         | No      | string or null  | No         | -          | The earned tier (e.g. Gold, Silver, Bronze) based on playbook conditions.                               |
| - [tier_id](#playbooks_items_tier_id )                   | No      | string          | No         | -          | Stable identifier of the earned tier, when the playbook declares one. Absent otherwise.                 |
| - [badges](#playbooks_items_badges )                     | No      | array of object | No         | -          | -                                                                                                       |
| - [rules](#playbooks_items_rules )                       | No      | array of object | No         | -          | -                                                                                                       |
| - [rules_summary](#playbooks_items_rules_summary )       | No      | object          | No         | -          | -                                                                                                       |
| + [score](#playbooks_items_score )                       | No      | integer         | No         | -          | Overall percentage of the playbook's rules that passed.                                                 |
| - [links](#playbooks_items_links )                       | No      | array of object | No         | -          | External links associated with this playbook result.                                                    |
| - [checklists](#playbooks_items_checklists )             | No      | array of object | No         | -          | Resolved checklists surfaced to downstream integrations.                                                |
| - [templates](#playbooks_items_templates )               | No      | array of object | No         | -          | Cookiecutter templates surfaced to downstream integrations.                                             |

#### <a name="playbooks_items_playbook_name"></a>11.1.1. Property `playbook_name`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Identifier of the playbook that was executed.

#### <a name="playbooks_items_playbook_version"></a>11.1.2. Property `playbook_version`

|          |                  |
| -------- | ---------------- |
| **Type** | `string or null` |

**Description:** SemVer of the playbook that produced this report.

#### <a name="playbooks_items_ruleset_hash"></a>11.1.3. Property `ruleset_hash`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Tamper-evident sha256 fingerprint of the resolved, enforced ruleset (sha256:<hex>).

#### <a name="playbooks_items_source"></a>11.1.4. Property `source`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

**Description:** Where the playbook came from, when it was pulled from a registry (oci://). Absent for a local playbook.

| Property                                                        | Pattern | Type        | Deprecated | Definition | Title/Description                                                                                                                                                  |
| --------------------------------------------------------------- | ------- | ----------- | ---------- | ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| + [uri](#playbooks_items_source_uri )                           | No      | string      | No         | -          | The reference the playbook was given as, tag or digest.                                                                                                            |
| + [digest](#playbooks_items_source_digest )                     | No      | string      | No         | -          | The manifest digest the reference resolved to: the playbook's identity.                                                                                            |
| + [signer](#playbooks_items_source_signer )                     | No      | Combination | No         | -          | The trusted playbook signer whose signature verified: a keyless identity and issuer, or a public key fingerprint. Null only when an unsigned playbook was allowed. |
| - [unsigned_allowed](#playbooks_items_source_unsigned_allowed ) | No      | const       | No         | -          | Present when --allow-unsigned-playbook let a playbook load that no trusted signer signed.                                                                          |

##### <a name="playbooks_items_source_uri"></a>11.1.4.1. Property `uri`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The reference the playbook was given as, tag or digest.

| Restrictions                      |                                                                   |
| --------------------------------- | ----------------------------------------------------------------- |
| **Must match regular expression** | ```^oci://``` [Test](https://regex101.com/?regex=%5Eoci%3A%2F%2F) |

##### <a name="playbooks_items_source_digest"></a>11.1.4.2. Property `digest`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The manifest digest the reference resolved to: the playbook's identity.

| Restrictions                      |                                                                                                     |
| --------------------------------- | --------------------------------------------------------------------------------------------------- |
| **Must match regular expression** | ```^sha256:[0-9a-f]{64}$``` [Test](https://regex101.com/?regex=%5Esha256%3A%5B0-9a-f%5D%7B64%7D%24) |

##### <a name="playbooks_items_source_signer"></a>11.1.4.3. Property `signer`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `combining`                                                                 |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

**Description:** The trusted playbook signer whose signature verified: a keyless identity and issuer, or a public key fingerprint. Null only when an unsigned playbook was allowed.

| One of(Option)                                    |
| ------------------------------------------------- |
| [item 0](#playbooks_items_source_signer_oneOf_i0) |
| [item 1](#playbooks_items_source_signer_oneOf_i1) |
| [item 2](#playbooks_items_source_signer_oneOf_i2) |

###### <a name="playbooks_items_source_signer_oneOf_i0"></a>11.1.4.3.1. Property `item 0`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                        | Pattern | Type   | Deprecated | Definition | Title/Description |
| --------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [identity](#playbooks_items_source_signer_oneOf_i0_identity ) | No      | string | No         | -          | -                 |
| + [issuer](#playbooks_items_source_signer_oneOf_i0_issuer )     | No      | string | No         | -          | -                 |

###### <a name="playbooks_items_source_signer_oneOf_i0_identity"></a>11.1.4.3.1.1. Property `identity`

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="playbooks_items_source_signer_oneOf_i0_issuer"></a>11.1.4.3.1.2. Property `issuer`

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="playbooks_items_source_signer_oneOf_i1"></a>11.1.4.3.2. Property `item 1`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [key](#playbooks_items_source_signer_oneOf_i1_key ) | No      | string | No         | -          | -                 |

###### <a name="playbooks_items_source_signer_oneOf_i1_key"></a>11.1.4.3.2.1. Property `key`

|          |          |
| -------- | -------- |
| **Type** | `string` |

| Restrictions                      |                                                                                                     |
| --------------------------------- | --------------------------------------------------------------------------------------------------- |
| **Must match regular expression** | ```^sha256:[0-9a-f]{64}$``` [Test](https://regex101.com/?regex=%5Esha256%3A%5B0-9a-f%5D%7B64%7D%24) |

###### <a name="playbooks_items_source_signer_oneOf_i2"></a>11.1.4.3.3. Property `item 2`

|          |        |
| -------- | ------ |
| **Type** | `null` |

##### <a name="playbooks_items_source_unsigned_allowed"></a>11.1.4.4. Property `unsigned_allowed`

|          |         |
| -------- | ------- |
| **Type** | `const` |

**Description:** Present when --allow-unsigned-playbook let a playbook load that no trusted signer signed.

Specific value: `true`

#### <a name="playbooks_items_api_version"></a>11.1.5. Property `api_version`

|          |                  |
| -------- | ---------------- |
| **Type** | `string or null` |

**Description:** apiVersion of the playbook that produced this result (e.g. "regis.io/v1alpha1").

#### <a name="playbooks_items_sidebar"></a>11.1.6. Property `sidebar`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

**Description:** Sidebar navigation metadata for the report UI.

#### <a name="playbooks_items_version"></a>11.1.7. Property `version`

|          |                  |
| -------- | ---------------- |
| **Type** | `string or null` |

**Description:** Version of regis that generated this report.

#### <a name="playbooks_items_tier"></a>11.1.8. Property `tier`

|          |                  |
| -------- | ---------------- |
| **Type** | `string or null` |

**Description:** The earned tier (e.g. Gold, Silver, Bronze) based on playbook conditions.

#### <a name="playbooks_items_tier_id"></a>11.1.9. Property `tier_id`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Stable identifier of the earned tier, when the playbook declares one. Absent otherwise.

#### <a name="playbooks_items_badges"></a>11.1.10. Property `badges`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be               | Description |
| --------------------------------------------- | ----------- |
| [badges items](#playbooks_items_badges_items) | -           |

##### <a name="playbooks_items_badges_items"></a>11.1.10.1. badges items

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                        | Pattern | Type             | Deprecated | Definition | Title/Description                                  |
| ----------------------------------------------- | ------- | ---------------- | ---------- | ---------- | -------------------------------------------------- |
| - [slug](#playbooks_items_badges_items_slug )   | No      | string           | No         | -          | Unique identifier for the badge.                   |
| + [scope](#playbooks_items_badges_items_scope ) | No      | string           | No         | -          | Domain of the badge (e.g., 'security', 'hygiene'). |
| - [value](#playbooks_items_badges_items_value ) | No      | string or null   | No         | -          | Display value or grade (e.g., 'A', '95%').         |
| + [class](#playbooks_items_badges_items_class ) | No      | enum (of string) | No         | -          | Visual style indicator.                            |
| - [label](#playbooks_items_badges_items_label ) | No      | string           | No         | -          | The full label string (scope or scope: value).     |

###### <a name="playbooks_items_badges_items_slug"></a>11.1.10.1.1. Property `slug`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Unique identifier for the badge.

###### <a name="playbooks_items_badges_items_scope"></a>11.1.10.1.2. Property `scope`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Domain of the badge (e.g., 'security', 'hygiene').

###### <a name="playbooks_items_badges_items_value"></a>11.1.10.1.3. Property `value`

|          |                  |
| -------- | ---------------- |
| **Type** | `string or null` |

**Description:** Display value or grade (e.g., 'A', '95%').

###### <a name="playbooks_items_badges_items_class"></a>11.1.10.1.4. Property `class`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** Visual style indicator.

Must be one of:
* "success"
* "warning"
* "error"
* "information"

###### <a name="playbooks_items_badges_items_label"></a>11.1.10.1.5. Property `label`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The full label string (scope or scope: value).

#### <a name="playbooks_items_rules"></a>11.1.11. Property `rules`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be             | Description |
| ------------------------------------------- | ----------- |
| [rules items](#playbooks_items_rules_items) | -           |

##### <a name="playbooks_items_rules_items"></a>11.1.11.1. rules items

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                                     | Pattern | Type             | Deprecated | Definition | Title/Description                                                                                                                                                                                       |
| ------------------------------------------------------------ | ------- | ---------------- | ---------- | ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| + [slug](#playbooks_items_rules_items_slug )                 | No      | string           | No         | -          | Unique identifier for the rule.                                                                                                                                                                         |
| + [description](#playbooks_items_rules_items_description )   | No      | string           | No         | -          | Human-readable name of the rule.                                                                                                                                                                        |
| - [level](#playbooks_items_rules_items_level )               | No      | string           | No         | -          | Severity level of the rule (e.g. critical, warning, info). Distinct from the playbook tier.                                                                                                             |
| - [tags](#playbooks_items_rules_items_tags )                 | No      | array of string  | No         | -          | Associated metadata tags.                                                                                                                                                                               |
| + [passed](#playbooks_items_rules_items_passed )             | No      | boolean          | No         | -          | Whether the rule criteria were met.                                                                                                                                                                     |
| + [status](#playbooks_items_rules_items_status )             | No      | enum (of string) | No         | -          | passed or failed: the condition was computed. incomplete: it read data that is missing. error: it could not be computed (a type error, a bad call), a playbook error that breaches at any --fail-level. |
| + [message](#playbooks_items_rules_items_message )           | No      | string           | No         | -          | Reasoning or details for the rule result.                                                                                                                                                               |
| - [analyzers](#playbooks_items_rules_items_analyzers )       | No      | array of string  | No         | -          | List of analyzers that contributed data to this rule.                                                                                                                                                   |
| - [criterion](#playbooks_items_rules_items_criterion )       | No      | string           | No         | -          | Slug of the criterion template this rule instantiated, when applicable.                                                                                                                                 |
| - [observed](#playbooks_items_rules_items_observed )         | No      | object           | No         | -          | Image facts the rule's condition read, keyed by dotted path (results.* or request.*). Large lists and objects are summarized.                                                                           |
| - [threshold](#playbooks_items_rules_items_threshold )       | No      | object           | No         | -          | Rule parameters the condition read, keyed by parameter name. Empty when the condition hard-codes its threshold.                                                                                         |
| - [missing_keys](#playbooks_items_rules_items_missing_keys ) | No      | array of string  | No         | -          | Data keys the condition needed but could not read. Empty unless status is incomplete.                                                                                                                   |
| - [error](#playbooks_items_rules_items_error )               | No      | string           | No         | -          | Why the condition could not be computed. Present only when status is error.                                                                                                                             |

###### <a name="playbooks_items_rules_items_slug"></a>11.1.11.1.1. Property `slug`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Unique identifier for the rule.

###### <a name="playbooks_items_rules_items_description"></a>11.1.11.1.2. Property `description`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Human-readable name of the rule.

###### <a name="playbooks_items_rules_items_level"></a>11.1.11.1.3. Property `level`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Severity level of the rule (e.g. critical, warning, info). Distinct from the playbook tier.

###### <a name="playbooks_items_rules_items_tags"></a>11.1.11.1.4. Property `tags`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Associated metadata tags.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                       | Description |
| ----------------------------------------------------- | ----------- |
| [tags items](#playbooks_items_rules_items_tags_items) | -           |

###### <a name="playbooks_items_rules_items_tags_items"></a>11.1.11.1.4.1. tags items

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="playbooks_items_rules_items_passed"></a>11.1.11.1.5. Property `passed`

|          |           |
| -------- | --------- |
| **Type** | `boolean` |

**Description:** Whether the rule criteria were met.

###### <a name="playbooks_items_rules_items_status"></a>11.1.11.1.6. Property `status`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** passed or failed: the condition was computed. incomplete: it read data that is missing. error: it could not be computed (a type error, a bad call), a playbook error that breaches at any --fail-level.

Must be one of:
* "passed"
* "failed"
* "incomplete"
* "error"

###### <a name="playbooks_items_rules_items_message"></a>11.1.11.1.7. Property `message`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Reasoning or details for the rule result.

###### <a name="playbooks_items_rules_items_analyzers"></a>11.1.11.1.8. Property `analyzers`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** List of analyzers that contributed data to this rule.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                 | Description |
| --------------------------------------------------------------- | ----------- |
| [analyzers items](#playbooks_items_rules_items_analyzers_items) | -           |

###### <a name="playbooks_items_rules_items_analyzers_items"></a>11.1.11.1.8.1. analyzers items

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="playbooks_items_rules_items_criterion"></a>11.1.11.1.9. Property `criterion`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Slug of the criterion template this rule instantiated, when applicable.

###### <a name="playbooks_items_rules_items_observed"></a>11.1.11.1.10. Property `observed`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

**Description:** Image facts the rule's condition read, keyed by dotted path (results.* or request.*). Large lists and objects are summarized.

###### <a name="playbooks_items_rules_items_threshold"></a>11.1.11.1.11. Property `threshold`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

**Description:** Rule parameters the condition read, keyed by parameter name. Empty when the condition hard-codes its threshold.

###### <a name="playbooks_items_rules_items_missing_keys"></a>11.1.11.1.12. Property `missing_keys`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Data keys the condition needed but could not read. Empty unless status is incomplete.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                       | Description |
| --------------------------------------------------------------------- | ----------- |
| [missing_keys items](#playbooks_items_rules_items_missing_keys_items) | -           |

###### <a name="playbooks_items_rules_items_missing_keys_items"></a>11.1.11.1.12.1. missing_keys items

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="playbooks_items_rules_items_error"></a>11.1.11.1.13. Property `error`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Why the condition could not be computed. Present only when status is error.

#### <a name="playbooks_items_rules_summary"></a>11.1.12. Property `rules_summary`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                           | Pattern | Type            | Deprecated | Definition | Title/Description |
| -------------------------------------------------- | ------- | --------------- | ---------- | ---------- | ----------------- |
| + [score](#playbooks_items_rules_summary_score )   | No      | integer         | No         | -          | -                 |
| + [total](#playbooks_items_rules_summary_total )   | No      | array of string | No         | -          | -                 |
| + [passed](#playbooks_items_rules_summary_passed ) | No      | array of string | No         | -          | -                 |
| - [by_tag](#playbooks_items_rules_summary_by_tag ) | No      | object          | No         | -          | -                 |

##### <a name="playbooks_items_rules_summary_score"></a>11.1.12.1. Property `score`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

| Restrictions |          |
| ------------ | -------- |
| **Minimum**  | &ge; 0   |
| **Maximum**  | &le; 100 |

##### <a name="playbooks_items_rules_summary_total"></a>11.1.12.2. Property `total`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                           | Description |
| --------------------------------------------------------- | ----------- |
| [total items](#playbooks_items_rules_summary_total_items) | -           |

###### <a name="playbooks_items_rules_summary_total_items"></a>11.1.12.2.1. total items

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="playbooks_items_rules_summary_passed"></a>11.1.12.3. Property `passed`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                             | Description |
| ----------------------------------------------------------- | ----------- |
| [passed items](#playbooks_items_rules_summary_passed_items) | -           |

###### <a name="playbooks_items_rules_summary_passed_items"></a>11.1.12.3.1. passed items

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="playbooks_items_rules_summary_by_tag"></a>11.1.12.4. Property `by_tag`

|                           |                                                                                                                                   |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                                                                          |
| **Additional properties** | [![Should-conform](https://img.shields.io/badge/Should-conform-blue)](#playbooks_items_rules_summary_by_tag_additionalProperties) |

| Property                                                          | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#playbooks_items_rules_summary_by_tag_additionalProperties ) | No      | object | No         | -          | -                 |

###### <a name="playbooks_items_rules_summary_by_tag_additionalProperties"></a>11.1.12.4.1. Property `additionalProperties`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                                                                   | Pattern | Type            | Deprecated | Definition | Title/Description |
| ------------------------------------------------------------------------------------------ | ------- | --------------- | ---------- | ---------- | ----------------- |
| + [rules](#playbooks_items_rules_summary_by_tag_additionalProperties_rules )               | No      | array of string | No         | -          | -                 |
| + [passed_rules](#playbooks_items_rules_summary_by_tag_additionalProperties_passed_rules ) | No      | array of string | No         | -          | -                 |
| + [score](#playbooks_items_rules_summary_by_tag_additionalProperties_score )               | No      | integer         | No         | -          | -                 |

###### <a name="playbooks_items_rules_summary_by_tag_additionalProperties_rules"></a>11.1.12.4.1.1. Property `rules`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                                       | Description |
| ------------------------------------------------------------------------------------- | ----------- |
| [rules items](#playbooks_items_rules_summary_by_tag_additionalProperties_rules_items) | -           |

###### <a name="playbooks_items_rules_summary_by_tag_additionalProperties_rules_items"></a>11.1.12.4.1.1.1. rules items

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="playbooks_items_rules_summary_by_tag_additionalProperties_passed_rules"></a>11.1.12.4.1.2. Property `passed_rules`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                                                     | Description |
| --------------------------------------------------------------------------------------------------- | ----------- |
| [passed_rules items](#playbooks_items_rules_summary_by_tag_additionalProperties_passed_rules_items) | -           |

###### <a name="playbooks_items_rules_summary_by_tag_additionalProperties_passed_rules_items"></a>11.1.12.4.1.2.1. passed_rules items

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="playbooks_items_rules_summary_by_tag_additionalProperties_score"></a>11.1.12.4.1.3. Property `score`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

| Restrictions |          |
| ------------ | -------- |
| **Minimum**  | &ge; 0   |
| **Maximum**  | &le; 100 |

#### <a name="playbooks_items_score"></a>11.1.13. Property `score`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

**Description:** Overall percentage of the playbook's rules that passed.

| Restrictions |          |
| ------------ | -------- |
| **Minimum**  | &ge; 0   |
| **Maximum**  | &le; 100 |

#### <a name="playbooks_items_links"></a>11.1.14. Property `links`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

**Description:** External links associated with this playbook result.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be             | Description |
| ------------------------------------------- | ----------- |
| [links items](#playbooks_items_links_items) | -           |

##### <a name="playbooks_items_links_items"></a>11.1.14.1. links items

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                       | Pattern | Type   | Deprecated | Definition | Title/Description           |
| ---------------------------------------------- | ------- | ------ | ---------- | ---------- | --------------------------- |
| + [label](#playbooks_items_links_items_label ) | No      | string | No         | -          | Display label for the link. |
| + [url](#playbooks_items_links_items_url )     | No      | string | No         | -          | Target URL.                 |

###### <a name="playbooks_items_links_items_label"></a>11.1.14.1.1. Property `label`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Display label for the link.

###### <a name="playbooks_items_links_items_url"></a>11.1.14.1.2. Property `url`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Target URL.

#### <a name="playbooks_items_checklists"></a>11.1.15. Property `checklists`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

**Description:** Resolved checklists surfaced to downstream integrations.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                       | Description |
| ----------------------------------------------------- | ----------- |
| [checklists items](#playbooks_items_checklists_items) | -           |

##### <a name="playbooks_items_checklists_items"></a>11.1.15.1. checklists items

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                            | Pattern | Type            | Deprecated | Definition | Title/Description                |
| --------------------------------------------------- | ------- | --------------- | ---------- | ---------- | -------------------------------- |
| + [title](#playbooks_items_checklists_items_title ) | No      | string          | No         | -          | Display title for the checklist. |
| + [items](#playbooks_items_checklists_items_items ) | No      | array of object | No         | -          | -                                |

###### <a name="playbooks_items_checklists_items_title"></a>11.1.15.1.1. Property `title`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Display title for the checklist.

###### <a name="playbooks_items_checklists_items_items"></a>11.1.15.1.2. Property `items`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                              | Description |
| ------------------------------------------------------------ | ----------- |
| [items items](#playbooks_items_checklists_items_items_items) | -           |

###### <a name="playbooks_items_checklists_items_items_items"></a>11.1.15.1.2.1. items items

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                                            | Pattern | Type    | Deprecated | Definition | Title/Description |
| ------------------------------------------------------------------- | ------- | ------- | ---------- | ---------- | ----------------- |
| + [label](#playbooks_items_checklists_items_items_items_label )     | No      | string  | No         | -          | -                 |
| + [checked](#playbooks_items_checklists_items_items_items_checked ) | No      | boolean | No         | -          | -                 |

###### <a name="playbooks_items_checklists_items_items_items_label"></a>11.1.15.1.2.1.1. Property `label`

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="playbooks_items_checklists_items_items_items_checked"></a>11.1.15.1.2.1.2. Property `checked`

|          |           |
| -------- | --------- |
| **Type** | `boolean` |

#### <a name="playbooks_items_templates"></a>11.1.16. Property `templates`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

**Description:** Cookiecutter templates surfaced to downstream integrations.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                     | Description |
| --------------------------------------------------- | ----------- |
| [templates items](#playbooks_items_templates_items) | -           |

##### <a name="playbooks_items_templates_items"></a>11.1.16.1. templates items

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `combining`                                                                 |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                                   | Pattern | Type   | Deprecated | Definition | Title/Description |
| ---------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [url](#playbooks_items_templates_items_url )             | No      | string | No         | -          | -                 |
| - [package](#playbooks_items_templates_items_package )     | No      | string | No         | -          | -                 |
| - [directory](#playbooks_items_templates_items_directory ) | No      | string | No         | -          | -                 |

| Any of(Option)                                      |
| --------------------------------------------------- |
| [item 0](#playbooks_items_templates_items_anyOf_i0) |
| [item 1](#playbooks_items_templates_items_anyOf_i1) |

###### <a name="playbooks_items_templates_items_anyOf_i0"></a>11.1.16.1.1. Property `item 0`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_2"></a>11.1.16.1.1.1. The following properties are required
* url

###### <a name="playbooks_items_templates_items_anyOf_i1"></a>11.1.16.1.2. Property `item 1`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

###### <a name="autogenerated_heading_3"></a>11.1.16.1.2.1. The following properties are required
* package

###### <a name="playbooks_items_templates_items_url"></a>11.1.16.1.3. Property `url`

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="playbooks_items_templates_items_package"></a>11.1.16.1.4. Property `package`

|          |          |
| -------- | -------- |
| **Type** | `string` |

###### <a name="playbooks_items_templates_items_directory"></a>11.1.16.1.5. Property `directory`

|          |          |
| -------- | -------- |
| **Type** | `string` |

## <a name="playbook"></a>12. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `playbook`

**Title:** playbook.result

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |
| **Same definition as**    | [playbook.result](#playbooks_items)                                         |

**Description:** Primary playbook result (shorthand for playbooks[0]).

## <a name="rules"></a>13. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `rules`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

**Description:** List of unified rule results (promoted from playbooks[0]).

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be | Description |
| ------------------------------- | ----------- |
| [rules items](#rules_items)     | -           |

### <a name="rules_items"></a>13.1. rules items

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                   | Pattern | Type             | Deprecated | Definition | Title/Description                                                                                                                                                                                       |
| ------------------------------------------ | ------- | ---------------- | ---------- | ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| + [slug](#rules_items_slug )               | No      | string           | No         | -          | Unique identifier for the rule.                                                                                                                                                                         |
| + [description](#rules_items_description ) | No      | string           | No         | -          | Human-readable name of the rule.                                                                                                                                                                        |
| - [level](#rules_items_level )             | No      | string           | No         | -          | Severity level of the rule (e.g. critical, warning, info). Distinct from the playbook tier.                                                                                                             |
| - [tags](#rules_items_tags )               | No      | array of string  | No         | -          | Associated metadata tags.                                                                                                                                                                               |
| + [passed](#rules_items_passed )           | No      | boolean          | No         | -          | Whether the rule criteria were met.                                                                                                                                                                     |
| + [status](#rules_items_status )           | No      | enum (of string) | No         | -          | passed or failed: the condition was computed. incomplete: it read data that is missing. error: it could not be computed (a type error, a bad call), a playbook error that breaches at any --fail-level. |
| + [message](#rules_items_message )         | No      | string           | No         | -          | Reasoning or details for the rule result.                                                                                                                                                               |
| - [analyzers](#rules_items_analyzers )     | No      | array of string  | No         | -          | List of analyzers that contributed data to this rule.                                                                                                                                                   |
| - [criterion](#rules_items_criterion )     | No      | string           | No         | -          | Slug of the criterion template this rule instantiated, when applicable.                                                                                                                                 |

#### <a name="rules_items_slug"></a>13.1.1. Property `slug`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Unique identifier for the rule.

#### <a name="rules_items_description"></a>13.1.2. Property `description`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Human-readable name of the rule.

#### <a name="rules_items_level"></a>13.1.3. Property `level`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Severity level of the rule (e.g. critical, warning, info). Distinct from the playbook tier.

#### <a name="rules_items_tags"></a>13.1.4. Property `tags`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Associated metadata tags.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be       | Description |
| ------------------------------------- | ----------- |
| [tags items](#rules_items_tags_items) | -           |

##### <a name="rules_items_tags_items"></a>13.1.4.1. tags items

|          |          |
| -------- | -------- |
| **Type** | `string` |

#### <a name="rules_items_passed"></a>13.1.5. Property `passed`

|          |           |
| -------- | --------- |
| **Type** | `boolean` |

**Description:** Whether the rule criteria were met.

#### <a name="rules_items_status"></a>13.1.6. Property `status`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** passed or failed: the condition was computed. incomplete: it read data that is missing. error: it could not be computed (a type error, a bad call), a playbook error that breaches at any --fail-level.

Must be one of:
* "passed"
* "failed"
* "incomplete"
* "error"

#### <a name="rules_items_message"></a>13.1.7. Property `message`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Reasoning or details for the rule result.

#### <a name="rules_items_analyzers"></a>13.1.8. Property `analyzers`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** List of analyzers that contributed data to this rule.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                 | Description |
| ----------------------------------------------- | ----------- |
| [analyzers items](#rules_items_analyzers_items) | -           |

##### <a name="rules_items_analyzers_items"></a>13.1.8.1. analyzers items

|          |          |
| -------- | -------- |
| **Type** | `string` |

#### <a name="rules_items_criterion"></a>13.1.9. Property `criterion`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Slug of the criterion template this rule instantiated, when applicable.

## <a name="rules_summary"></a>14. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `rules_summary`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

**Description:** Summary of rule evaluation results.

| Property                           | Pattern | Type            | Deprecated | Definition | Title/Description |
| ---------------------------------- | ------- | --------------- | ---------- | ---------- | ----------------- |
| - [score](#rules_summary_score )   | No      | integer         | No         | -          | -                 |
| - [total](#rules_summary_total )   | No      | array of string | No         | -          | -                 |
| - [passed](#rules_summary_passed ) | No      | array of string | No         | -          | -                 |
| - [by_tag](#rules_summary_by_tag ) | No      | object          | No         | -          | -                 |

### <a name="rules_summary_score"></a>14.1. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `score`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

| Restrictions |          |
| ------------ | -------- |
| **Minimum**  | &ge; 0   |
| **Maximum**  | &le; 100 |

### <a name="rules_summary_total"></a>14.2. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `total`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be           | Description |
| ----------------------------------------- | ----------- |
| [total items](#rules_summary_total_items) | -           |

#### <a name="rules_summary_total_items"></a>14.2.1. total items

|          |          |
| -------- | -------- |
| **Type** | `string` |

### <a name="rules_summary_passed"></a>14.3. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `passed`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be             | Description |
| ------------------------------------------- | ----------- |
| [passed items](#rules_summary_passed_items) | -           |

#### <a name="rules_summary_passed_items"></a>14.3.1. passed items

|          |          |
| -------- | -------- |
| **Type** | `string` |

### <a name="rules_summary_by_tag"></a>14.4. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `by_tag`

|                           |                                                                                                                   |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                                                          |
| **Additional properties** | [![Should-conform](https://img.shields.io/badge/Should-conform-blue)](#rules_summary_by_tag_additionalProperties) |

| Property                                          | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#rules_summary_by_tag_additionalProperties ) | No      | object | No         | -          | -                 |

#### <a name="rules_summary_by_tag_additionalProperties"></a>14.4.1. Property `additionalProperties`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                                                                   | Pattern | Type            | Deprecated | Definition | Title/Description                    |
| -------------------------------------------------------------------------- | ------- | --------------- | ---------- | ---------- | ------------------------------------ |
| + [rules](#rules_summary_by_tag_additionalProperties_rules )               | No      | array of string | No         | -          | List of rule slugs in this group.    |
| + [passed_rules](#rules_summary_by_tag_additionalProperties_passed_rules ) | No      | array of string | No         | -          | List of slugs for rules that passed. |
| + [score](#rules_summary_by_tag_additionalProperties_score )               | No      | integer         | No         | -          | Percentage score for this group.     |

##### <a name="rules_summary_by_tag_additionalProperties_rules"></a>14.4.1.1. ![Required](https://img.shields.io/badge/Required-blue) Property `rules`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** List of rule slugs in this group.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                       | Description |
| --------------------------------------------------------------------- | ----------- |
| [rules items](#rules_summary_by_tag_additionalProperties_rules_items) | -           |

###### <a name="rules_summary_by_tag_additionalProperties_rules_items"></a>14.4.1.1.1. rules items

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="rules_summary_by_tag_additionalProperties_passed_rules"></a>14.4.1.2. ![Required](https://img.shields.io/badge/Required-blue) Property `passed_rules`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** List of slugs for rules that passed.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                                     | Description |
| ----------------------------------------------------------------------------------- | ----------- |
| [passed_rules items](#rules_summary_by_tag_additionalProperties_passed_rules_items) | -           |

###### <a name="rules_summary_by_tag_additionalProperties_passed_rules_items"></a>14.4.1.2.1. passed_rules items

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="rules_summary_by_tag_additionalProperties_score"></a>14.4.1.3. ![Required](https://img.shields.io/badge/Required-blue) Property `score`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

**Description:** Percentage score for this group.

| Restrictions |          |
| ------------ | -------- |
| **Minimum**  | &ge; 0   |
| **Maximum**  | &le; 100 |

----------------------------------------------------------------------------------------------------------------------------
Generated using [json-schema-for-humans](https://github.com/coveooss/json-schema-for-humans)
