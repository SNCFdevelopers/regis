# cve.output

**Title:** cve.output

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

**Description:** Vulnerability scan results from Grype.

| Property                                         | Pattern | Type    | Deprecated | Definition | Title/Description                                                                                                                                                                           |
| ------------------------------------------------ | ------- | ------- | ---------- | ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| + [analyzer](#analyzer )                         | No      | const   | No         | -          | -                                                                                                                                                                                           |
| + [repository](#repository )                     | No      | string  | No         | -          | -                                                                                                                                                                                           |
| + [tag](#tag )                                   | No      | string  | No         | -          | -                                                                                                                                                                                           |
| + [scanner_version](#scanner_version )           | No      | string  | No         | -          | Version of the grype CLI used.                                                                                                                                                              |
| + [vulnerability_count](#vulnerability_count )   | No      | integer | No         | -          | -                                                                                                                                                                                           |
| + [critical_count](#critical_count )             | No      | integer | No         | -          | -                                                                                                                                                                                           |
| + [high_count](#high_count )                     | No      | integer | No         | -          | -                                                                                                                                                                                           |
| + [medium_count](#medium_count )                 | No      | integer | No         | -          | -                                                                                                                                                                                           |
| + [low_count](#low_count )                       | No      | integer | No         | -          | -                                                                                                                                                                                           |
| + [negligible_count](#negligible_count )         | No      | integer | No         | -          | -                                                                                                                                                                                           |
| + [unknown_count](#unknown_count )               | No      | integer | No         | -          | -                                                                                                                                                                                           |
| + [fixed_count](#fixed_count )                   | No      | integer | No         | -          | -                                                                                                                                                                                           |
| - [without_cve_id_count](#without_cve_id_count ) | No      | integer | No         | -          | Distinct advisories without a CVE identifier (GHSA-only, for example). They cannot match CISA KEV, so a rule on KnownExploited never counts them.                                           |
| + [vulnerabilities](#vulnerabilities )           | No      | array   | No         | -          | One entry per match: a vulnerability on one package. A CEL rule filters them: results.cve.vulnerabilities.filter(v, v.KnownExploited).size() == 0.                                          |
| + [suppressed](#suppressed )                     | No      | array   | No         | -          | Findings an OpenVEX statement sets aside (not_affected or fixed). Not counted in vulnerability_count and the severity counts. Same fields as vulnerabilities, with VexStatus and VexSource. |
| + [suppressed_count](#suppressed_count )         | No      | integer | No         | -          | -                                                                                                                                                                                           |
| - [vex](#vex )                                   | No      | object  | No         | -          | The OpenVEX documents applied, and why some could not be read. Absent when there was none.                                                                                                  |
| - [source](#source )                             | No      | object  | No         | -          | -                                                                                                                                                                                           |

## <a name="analyzer"></a>1. ![Required](https://img.shields.io/badge/Required-blue) Property `analyzer`

|          |         |
| -------- | ------- |
| **Type** | `const` |

Specific value: `"cve"`

## <a name="repository"></a>2. ![Required](https://img.shields.io/badge/Required-blue) Property `repository`

|          |          |
| -------- | -------- |
| **Type** | `string` |

## <a name="tag"></a>3. ![Required](https://img.shields.io/badge/Required-blue) Property `tag`

|          |          |
| -------- | -------- |
| **Type** | `string` |

## <a name="scanner_version"></a>4. ![Required](https://img.shields.io/badge/Required-blue) Property `scanner_version`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Version of the grype CLI used.

## <a name="vulnerability_count"></a>5. ![Required](https://img.shields.io/badge/Required-blue) Property `vulnerability_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

## <a name="critical_count"></a>6. ![Required](https://img.shields.io/badge/Required-blue) Property `critical_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

## <a name="high_count"></a>7. ![Required](https://img.shields.io/badge/Required-blue) Property `high_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

## <a name="medium_count"></a>8. ![Required](https://img.shields.io/badge/Required-blue) Property `medium_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

## <a name="low_count"></a>9. ![Required](https://img.shields.io/badge/Required-blue) Property `low_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

## <a name="negligible_count"></a>10. ![Required](https://img.shields.io/badge/Required-blue) Property `negligible_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

## <a name="unknown_count"></a>11. ![Required](https://img.shields.io/badge/Required-blue) Property `unknown_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

## <a name="fixed_count"></a>12. ![Required](https://img.shields.io/badge/Required-blue) Property `fixed_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

## <a name="without_cve_id_count"></a>13. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `without_cve_id_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

**Description:** Distinct advisories without a CVE identifier (GHSA-only, for example). They cannot match CISA KEV, so a rule on KnownExploited never counts them.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

## <a name="vulnerabilities"></a>14. ![Required](https://img.shields.io/badge/Required-blue) Property `vulnerabilities`

|          |         |
| -------- | ------- |
| **Type** | `array` |

**Description:** One entry per match: a vulnerability on one package. A CEL rule filters them: results.cve.vulnerabilities.filter(v, v.KnownExploited).size() == 0.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be         | Description |
| --------------------------------------- | ----------- |
| [vulnerability](#vulnerabilities_items) | -           |

### <a name="vulnerabilities_items"></a>14.1. vulnerability

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |
| **Defined in**            | #/$defs/vulnerability                                                       |

| Property                                                       | Pattern | Type             | Deprecated | Definition | Title/Description                                                                                              |
| -------------------------------------------------------------- | ------- | ---------------- | ---------- | ---------- | -------------------------------------------------------------------------------------------------------------- |
| + [VulnerabilityID](#vulnerabilities_items_VulnerabilityID )   | No      | string           | No         | -          | -                                                                                                              |
| + [PkgName](#vulnerabilities_items_PkgName )                   | No      | string           | No         | -          | -                                                                                                              |
| + [PkgType](#vulnerabilities_items_PkgType )                   | No      | string           | No         | -          | Package type, as grype reports it (apk, deb, go-module, python, …), or unknown.                                |
| - [Purl](#vulnerabilities_items_Purl )                         | No      | string           | No         | -          | Package URL of the package, as grype reports it. An OpenVEX subcomponent names a package this way.             |
| + [InstalledVersion](#vulnerabilities_items_InstalledVersion ) | No      | string           | No         | -          | -                                                                                                              |
| - [FixedVersion](#vulnerabilities_items_FixedVersion )         | No      | string           | No         | -          | -                                                                                                              |
| + [Severity](#vulnerabilities_items_Severity )                 | No      | string           | No         | -          | -                                                                                                              |
| - [Fixed](#vulnerabilities_items_Fixed )                       | No      | boolean          | No         | -          | True when the scanner reports a fix for this vulnerability.                                                    |
| - [FixState](#vulnerabilities_items_FixState )                 | No      | string           | No         | -          | The scanner's fix state: fixed, not-fixed, wont-fix or unknown.                                                |
| - [KnownExploited](#vulnerabilities_items_KnownExploited )     | No      | boolean          | No         | -          | True when the vulnerability is in the CISA Known Exploited Vulnerabilities catalog.                            |
| - [KEVDateAdded](#vulnerabilities_items_KEVDateAdded )         | No      | string           | No         | -          | The date it was added to CISA KEV.                                                                             |
| - [EPSS](#vulnerabilities_items_EPSS )                         | No      | number           | No         | -          | EPSS probability of exploitation in the next 30 days. Absent without a CVE identifier.                         |
| - [EPSSPercentile](#vulnerabilities_items_EPSSPercentile )     | No      | number           | No         | -          | -                                                                                                              |
| - [Risk](#vulnerabilities_items_Risk )                         | No      | number           | No         | -          | The scanner's risk score, which combines severity, EPSS and KEV.                                               |
| - [Title](#vulnerabilities_items_Title )                       | No      | string           | No         | -          | -                                                                                                              |
| - [Description](#vulnerabilities_items_Description )           | No      | string           | No         | -          | -                                                                                                              |
| - [VexStatus](#vulnerabilities_items_VexStatus )               | No      | enum (of string) | No         | -          | Status of the OpenVEX statement that decides this finding. not_affected and fixed set it aside, in suppressed. |
| - [VexJustification](#vulnerabilities_items_VexJustification ) | No      | string           | No         | -          | The statement's justification (not_affected), from OpenVEX's list.                                             |
| - [VexImpact](#vulnerabilities_items_VexImpact )               | No      | string           | No         | -          | The statement's impact_statement.                                                                              |
| - [VexAction](#vulnerabilities_items_VexAction )               | No      | string           | No         | -          | The statement's action_statement (affected).                                                                   |
| - [VexTimestamp](#vulnerabilities_items_VexTimestamp )         | No      | string           | No         | -          | When the statement was made or last updated, else its document's timestamp.                                    |
| - [VexAuthor](#vulnerabilities_items_VexAuthor )               | No      | string           | No         | -          | The author of the statement's document.                                                                        |
| - [VexSource](#vulnerabilities_items_VexSource )               | No      | enum (of string) | No         | -          | file: given with regis analyze --vex. attestation: attached to the digest and verified for a trusted signer.   |
| - [VexDocument](#vulnerabilities_items_VexDocument )           | No      | string           | No         | -          | The document's @id, else its path or the attested digest.                                                      |

#### <a name="vulnerabilities_items_VulnerabilityID"></a>14.1.1. Property `VulnerabilityID`

|          |          |
| -------- | -------- |
| **Type** | `string` |

#### <a name="vulnerabilities_items_PkgName"></a>14.1.2. Property `PkgName`

|          |          |
| -------- | -------- |
| **Type** | `string` |

#### <a name="vulnerabilities_items_PkgType"></a>14.1.3. Property `PkgType`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Package type, as grype reports it (apk, deb, go-module, python, …), or unknown.

#### <a name="vulnerabilities_items_Purl"></a>14.1.4. Property `Purl`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Package URL of the package, as grype reports it. An OpenVEX subcomponent names a package this way.

#### <a name="vulnerabilities_items_InstalledVersion"></a>14.1.5. Property `InstalledVersion`

|          |          |
| -------- | -------- |
| **Type** | `string` |

#### <a name="vulnerabilities_items_FixedVersion"></a>14.1.6. Property `FixedVersion`

|          |          |
| -------- | -------- |
| **Type** | `string` |

#### <a name="vulnerabilities_items_Severity"></a>14.1.7. Property `Severity`

|          |          |
| -------- | -------- |
| **Type** | `string` |

#### <a name="vulnerabilities_items_Fixed"></a>14.1.8. Property `Fixed`

|          |           |
| -------- | --------- |
| **Type** | `boolean` |

**Description:** True when the scanner reports a fix for this vulnerability.

#### <a name="vulnerabilities_items_FixState"></a>14.1.9. Property `FixState`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The scanner's fix state: fixed, not-fixed, wont-fix or unknown.

#### <a name="vulnerabilities_items_KnownExploited"></a>14.1.10. Property `KnownExploited`

|          |           |
| -------- | --------- |
| **Type** | `boolean` |

**Description:** True when the vulnerability is in the CISA Known Exploited Vulnerabilities catalog.

#### <a name="vulnerabilities_items_KEVDateAdded"></a>14.1.11. Property `KEVDateAdded`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The date it was added to CISA KEV.

#### <a name="vulnerabilities_items_EPSS"></a>14.1.12. Property `EPSS`

|          |          |
| -------- | -------- |
| **Type** | `number` |

**Description:** EPSS probability of exploitation in the next 30 days. Absent without a CVE identifier.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |
| **Maximum**  | &le; 1 |

#### <a name="vulnerabilities_items_EPSSPercentile"></a>14.1.13. Property `EPSSPercentile`

|          |          |
| -------- | -------- |
| **Type** | `number` |

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |
| **Maximum**  | &le; 1 |

#### <a name="vulnerabilities_items_Risk"></a>14.1.14. Property `Risk`

|          |          |
| -------- | -------- |
| **Type** | `number` |

**Description:** The scanner's risk score, which combines severity, EPSS and KEV.

#### <a name="vulnerabilities_items_Title"></a>14.1.15. Property `Title`

|          |          |
| -------- | -------- |
| **Type** | `string` |

#### <a name="vulnerabilities_items_Description"></a>14.1.16. Property `Description`

|          |          |
| -------- | -------- |
| **Type** | `string` |

#### <a name="vulnerabilities_items_VexStatus"></a>14.1.17. Property `VexStatus`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** Status of the OpenVEX statement that decides this finding. not_affected and fixed set it aside, in suppressed.

Must be one of:
* "not_affected"
* "affected"
* "fixed"
* "under_investigation"

#### <a name="vulnerabilities_items_VexJustification"></a>14.1.18. Property `VexJustification`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The statement's justification (not_affected), from OpenVEX's list.

#### <a name="vulnerabilities_items_VexImpact"></a>14.1.19. Property `VexImpact`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The statement's impact_statement.

#### <a name="vulnerabilities_items_VexAction"></a>14.1.20. Property `VexAction`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The statement's action_statement (affected).

#### <a name="vulnerabilities_items_VexTimestamp"></a>14.1.21. Property `VexTimestamp`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** When the statement was made or last updated, else its document's timestamp.

#### <a name="vulnerabilities_items_VexAuthor"></a>14.1.22. Property `VexAuthor`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The author of the statement's document.

#### <a name="vulnerabilities_items_VexSource"></a>14.1.23. Property `VexSource`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** file: given with regis analyze --vex. attestation: attached to the digest and verified for a trusted signer.

Must be one of:
* "file"
* "attestation"

#### <a name="vulnerabilities_items_VexDocument"></a>14.1.24. Property `VexDocument`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The document's @id, else its path or the attested digest.

## <a name="suppressed"></a>15. ![Required](https://img.shields.io/badge/Required-blue) Property `suppressed`

|          |         |
| -------- | ------- |
| **Type** | `array` |

**Description:** Findings an OpenVEX statement sets aside (not_affected or fixed). Not counted in vulnerability_count and the severity counts. Same fields as vulnerabilities, with VexStatus and VexSource.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be    | Description |
| ---------------------------------- | ----------- |
| [vulnerability](#suppressed_items) | -           |

### <a name="suppressed_items"></a>15.1. vulnerability

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |
| **Same definition as**    | [vulnerabilities_items](#vulnerabilities_items)                             |

## <a name="suppressed_count"></a>16. ![Required](https://img.shields.io/badge/Required-blue) Property `suppressed_count`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

## <a name="vex"></a>17. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `vex`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

**Description:** The OpenVEX documents applied, and why some could not be read. Absent when there was none.

| Property                       | Pattern | Type            | Deprecated | Definition | Title/Description |
| ------------------------------ | ------- | --------------- | ---------- | ---------- | ----------------- |
| + [documents](#vex_documents ) | No      | array of object | No         | -          | -                 |
| + [gaps](#vex_gaps )           | No      | array of string | No         | -          | -                 |

### <a name="vex_documents"></a>17.1. ![Required](https://img.shields.io/badge/Required-blue) Property `documents`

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

| Each item of this array must be         | Description |
| --------------------------------------- | ----------- |
| [documents items](#vex_documents_items) | -           |

#### <a name="vex_documents_items"></a>17.1.1. documents items

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                 | Pattern | Type             | Deprecated | Definition | Title/Description |
| ---------------------------------------- | ------- | ---------------- | ---------- | ---------- | ----------------- |
| + [source](#vex_documents_items_source ) | No      | enum (of string) | No         | -          | -                 |
| + [origin](#vex_documents_items_origin ) | No      | string           | No         | -          | -                 |
| + [digest](#vex_documents_items_digest ) | No      | string           | No         | -          | -                 |
| - [id](#vex_documents_items_id )         | No      | string           | No         | -          | -                 |

##### <a name="vex_documents_items_source"></a>17.1.1.1. Property `source`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

Must be one of:
* "file"
* "attestation"

##### <a name="vex_documents_items_origin"></a>17.1.1.2. Property `origin`

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="vex_documents_items_digest"></a>17.1.1.3. Property `digest`

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="vex_documents_items_id"></a>17.1.1.4. Property `id`

|          |          |
| -------- | -------- |
| **Type** | `string` |

### <a name="vex_gaps"></a>17.2. ![Required](https://img.shields.io/badge/Required-blue) Property `gaps`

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

| Each item of this array must be | Description |
| ------------------------------- | ----------- |
| [gaps items](#vex_gaps_items)   | -           |

#### <a name="vex_gaps_items"></a>17.2.1. gaps items

|          |          |
| -------- | -------- |
| **Type** | `string` |

## <a name="source"></a>18. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `source`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                            | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [fetched_at](#source_fetched_at ) | No      | string | No         | -          | -                 |
| - [built_at](#source_built_at )     | No      | string | No         | -          | -                 |
| - [version](#source_version )       | No      | string | No         | -          | -                 |
| - [checksum](#source_checksum )     | No      | string | No         | -          | -                 |

### <a name="source_fetched_at"></a>18.1. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `fetched_at`

|            |             |
| ---------- | ----------- |
| **Type**   | `string`    |
| **Format** | `date-time` |

### <a name="source_built_at"></a>18.2. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `built_at`

|            |             |
| ---------- | ----------- |
| **Type**   | `string`    |
| **Format** | `date-time` |

### <a name="source_version"></a>18.3. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `version`

|          |          |
| -------- | -------- |
| **Type** | `string` |

### <a name="source_checksum"></a>18.4. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `checksum`

|          |          |
| -------- | -------- |
| **Type** | `string` |

----------------------------------------------------------------------------------------------------------------------------
Generated using [json-schema-for-humans](https://github.com/coveooss/json-schema-for-humans)
