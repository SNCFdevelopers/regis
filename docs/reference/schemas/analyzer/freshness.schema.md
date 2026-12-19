# freshness.output

**Title:** freshness.output

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

**Description:** Image age and delta versus latest tag.

| Property                                     | Pattern | Type             | Deprecated | Definition | Title/Description                                                                                                                                                                                                                                                                                    |
| -------------------------------------------- | ------- | ---------------- | ---------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| + [analyzer](#analyzer )                     | No      | const            | No         | -          | Unique identifier for the Freshness analyzer.                                                                                                                                                                                                                                                        |
| + [repository](#repository )                 | No      | string           | No         | -          | The image repository that was analyzed.                                                                                                                                                                                                                                                              |
| + [tag](#tag )                               | No      | string           | No         | -          | The image tag that was analyzed.                                                                                                                                                                                                                                                                     |
| + [tag_created](#tag_created )               | No      | string or null   | No         | -          | ISO timestamp of when the current tag was created.                                                                                                                                                                                                                                                   |
| + [latest_created](#latest_created )         | No      | string or null   | No         | -          | ISO timestamp of when the 'latest' tag was created.                                                                                                                                                                                                                                                  |
| + [age_days](#age_days )                     | No      | integer or null  | No         | -          | Number of days since the current tag was created.                                                                                                                                                                                                                                                    |
| + [behind_latest_days](#behind_latest_days ) | No      | integer or null  | No         | -          | Number of days between the creation of this tag and the 'latest' tag.                                                                                                                                                                                                                                |
| + [is_latest](#is_latest )                   | No      | boolean          | No         | -          | True if the current tag points to the same digest as the 'latest' tag.                                                                                                                                                                                                                               |
| + [reproducible_build](#reproducible_build ) | No      | boolean          | No         | -          | True if the tag's creation date is pinned to the epoch (reproducible build, e.g. SOURCE_DATE_EPOCH=0); age_days is then null because the date carries no age information.                                                                                                                            |
| - [source](#source )                         | No      | object           | No         | -          | -                                                                                                                                                                                                                                                                                                    |
| - [upstream](#upstream )                     | No      | string           | No         | -          | The upstream repository this analyzer read instead of the analyzed one, e.g. docker.io/library/redis (#991). Absent when the image has no known upstream.                                                                                                                                            |
| - [upstream_source](#upstream_source )       | No      | enum (of string) | No         | -          | Where the upstream comes from: --meta upstream, or the source in knock's verified lineage attestation (the source dependency of a SLSA provenance of build type https://knock.dev/buildtypes/transform/v1, or the upstream of a SLSA dependency ingestion statement https://slsa.dev/dependency/v1). |
| - [upstream_digest](#upstream_digest )       | No      | string           | No         | -          | The upstream digest the copy or rebuild derived from, as knock's lineage attestation states it.                                                                                                                                                                                                      |
| - [upstream_gaps](#upstream_gaps )           | No      | array of string  | No         | -          | Why the upstream could not be read (the analyzer then read the analyzed repository), or why its \`latest\` could not (\`latest_created\` is then null).                                                                                                                                              |

## <a name="analyzer"></a>1. ![Required](https://img.shields.io/badge/Required-blue) Property `analyzer`

|          |         |
| -------- | ------- |
| **Type** | `const` |

**Description:** Unique identifier for the Freshness analyzer.

Specific value: `"freshness"`

## <a name="repository"></a>2. ![Required](https://img.shields.io/badge/Required-blue) Property `repository`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The image repository that was analyzed.

## <a name="tag"></a>3. ![Required](https://img.shields.io/badge/Required-blue) Property `tag`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The image tag that was analyzed.

## <a name="tag_created"></a>4. ![Required](https://img.shields.io/badge/Required-blue) Property `tag_created`

|          |                  |
| -------- | ---------------- |
| **Type** | `string or null` |

**Description:** ISO timestamp of when the current tag was created.

## <a name="latest_created"></a>5. ![Required](https://img.shields.io/badge/Required-blue) Property `latest_created`

|          |                  |
| -------- | ---------------- |
| **Type** | `string or null` |

**Description:** ISO timestamp of when the 'latest' tag was created.

## <a name="age_days"></a>6. ![Required](https://img.shields.io/badge/Required-blue) Property `age_days`

|          |                   |
| -------- | ----------------- |
| **Type** | `integer or null` |

**Description:** Number of days since the current tag was created.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

## <a name="behind_latest_days"></a>7. ![Required](https://img.shields.io/badge/Required-blue) Property `behind_latest_days`

|          |                   |
| -------- | ----------------- |
| **Type** | `integer or null` |

**Description:** Number of days between the creation of this tag and the 'latest' tag.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

## <a name="is_latest"></a>8. ![Required](https://img.shields.io/badge/Required-blue) Property `is_latest`

|          |           |
| -------- | --------- |
| **Type** | `boolean` |

**Description:** True if the current tag points to the same digest as the 'latest' tag.

## <a name="reproducible_build"></a>9. ![Required](https://img.shields.io/badge/Required-blue) Property `reproducible_build`

|          |           |
| -------- | --------- |
| **Type** | `boolean` |

**Description:** True if the tag's creation date is pinned to the epoch (reproducible build, e.g. SOURCE_DATE_EPOCH=0); age_days is then null because the date carries no age information.

## <a name="source"></a>10. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `source`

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

### <a name="source_fetched_at"></a>10.1. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `fetched_at`

|            |             |
| ---------- | ----------- |
| **Type**   | `string`    |
| **Format** | `date-time` |

### <a name="source_built_at"></a>10.2. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `built_at`

|            |             |
| ---------- | ----------- |
| **Type**   | `string`    |
| **Format** | `date-time` |

### <a name="source_version"></a>10.3. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `version`

|          |          |
| -------- | -------- |
| **Type** | `string` |

### <a name="source_checksum"></a>10.4. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `checksum`

|          |          |
| -------- | -------- |
| **Type** | `string` |

## <a name="upstream"></a>11. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `upstream`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The upstream repository this analyzer read instead of the analyzed one, e.g. docker.io/library/redis (#991). Absent when the image has no known upstream.

## <a name="upstream_source"></a>12. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `upstream_source`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** Where the upstream comes from: --meta upstream, or the source in knock's verified lineage attestation (the source dependency of a SLSA provenance of build type https://knock.dev/buildtypes/transform/v1, or the upstream of a SLSA dependency ingestion statement https://slsa.dev/dependency/v1).

Must be one of:
* "meta"
* "attestation"

## <a name="upstream_digest"></a>13. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `upstream_digest`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The upstream digest the copy or rebuild derived from, as knock's lineage attestation states it.

## <a name="upstream_gaps"></a>14. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `upstream_gaps`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Why the upstream could not be read (the analyzer then read the analyzed repository), or why its `latest` could not (`latest_created` is then null).

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be             | Description |
| ------------------------------------------- | ----------- |
| [upstream_gaps items](#upstream_gaps_items) | -           |

### <a name="upstream_gaps_items"></a>14.1. upstream_gaps items

|          |          |
| -------- | -------- |
| **Type** | `string` |

----------------------------------------------------------------------------------------------------------------------------
Generated using [json-schema-for-humans](https://github.com/coveooss/json-schema-for-humans)
