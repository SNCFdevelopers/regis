# Document analyzer

**Title:** Document analyzer

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

**Description:** Facts read from external JSON documents declared with --source.

| Property                 | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| + [analyzer](#analyzer ) | No      | const  | No         | -          | -                 |
| + [sources](#sources )   | No      | object | No         | -          | -                 |
| - [source](#source )     | No      | object | No         | -          | -                 |

## <a name="analyzer"></a>1. ![Required](https://img.shields.io/badge/Required-blue) Property `analyzer`

|          |         |
| -------- | ------- |
| **Type** | `const` |

Specific value: `"document"`

## <a name="sources"></a>2. ![Required](https://img.shields.io/badge/Required-blue) Property `sources`

|                           |                                                                                                      |
| ------------------------- | ---------------------------------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                                             |
| **Additional properties** | [![Should-conform](https://img.shields.io/badge/Should-conform-blue)](#sources_additionalProperties) |

| Property                             | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#sources_additionalProperties ) | No      | object | No         | -          | -                 |

### <a name="sources_additionalProperties"></a>2.1. Property `additionalProperties`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                  | Pattern | Type             | Deprecated | Definition | Title/Description                                                   |
| --------------------------------------------------------- | ------- | ---------------- | ---------- | ---------- | ------------------------------------------------------------------- |
| + [status](#sources_additionalProperties_status )         | No      | enum (of string) | No         | -          | found: one candidate; missing: none; ambiguous: several (no facts). |
| + [candidates](#sources_additionalProperties_candidates ) | No      | integer          | No         | -          | -                                                                   |
| + [facts](#sources_additionalProperties_facts )           | No      | object           | No         | -          | The facts declared by the source, read from the one candidate.      |
| + [read](#sources_additionalProperties_read )             | No      | object           | No         | -          | -                                                                   |

#### <a name="sources_additionalProperties_status"></a>2.1.1. ![Required](https://img.shields.io/badge/Required-blue) Property `status`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** found: one candidate; missing: none; ambiguous: several (no facts).

Must be one of:
* "found"
* "missing"
* "ambiguous"

#### <a name="sources_additionalProperties_candidates"></a>2.1.2. ![Required](https://img.shields.io/badge/Required-blue) Property `candidates`

|          |           |
| -------- | --------- |
| **Type** | `integer` |

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

#### <a name="sources_additionalProperties_facts"></a>2.1.3. ![Required](https://img.shields.io/badge/Required-blue) Property `facts`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

**Description:** The facts declared by the source, read from the one candidate.

#### <a name="sources_additionalProperties_read"></a>2.1.4. ![Required](https://img.shields.io/badge/Required-blue) Property `read`

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                                             | Pattern | Type   | Deprecated | Definition | Title/Description |
| -------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [url](#sources_additionalProperties_read_url )                     | No      | string | No         | -          | -                 |
| + [fetched_at](#sources_additionalProperties_read_fetched_at )       | No      | string | No         | -          | -                 |
| - [etag](#sources_additionalProperties_read_etag )                   | No      | string | No         | -          | -                 |
| - [last_modified](#sources_additionalProperties_read_last_modified ) | No      | string | No         | -          | -                 |

##### <a name="sources_additionalProperties_read_url"></a>2.1.4.1. ![Required](https://img.shields.io/badge/Required-blue) Property `url`

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="sources_additionalProperties_read_fetched_at"></a>2.1.4.2. ![Required](https://img.shields.io/badge/Required-blue) Property `fetched_at`

|            |             |
| ---------- | ----------- |
| **Type**   | `string`    |
| **Format** | `date-time` |

##### <a name="sources_additionalProperties_read_etag"></a>2.1.4.3. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `etag`

|          |          |
| -------- | -------- |
| **Type** | `string` |

##### <a name="sources_additionalProperties_read_last_modified"></a>2.1.4.4. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `last_modified`

|          |          |
| -------- | -------- |
| **Type** | `string` |

## <a name="source"></a>3. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `source`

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

### <a name="source_fetched_at"></a>3.1. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `fetched_at`

|            |             |
| ---------- | ----------- |
| **Type**   | `string`    |
| **Format** | `date-time` |

### <a name="source_built_at"></a>3.2. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `built_at`

|            |             |
| ---------- | ----------- |
| **Type**   | `string`    |
| **Format** | `date-time` |

### <a name="source_version"></a>3.3. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `version`

|          |          |
| -------- | -------- |
| **Type** | `string` |

### <a name="source_checksum"></a>3.4. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `checksum`

|          |          |
| -------- | -------- |
| **Type** | `string` |

----------------------------------------------------------------------------------------------------------------------------
Generated using [json-schema-for-humans](https://github.com/coveooss/json-schema-for-humans)
