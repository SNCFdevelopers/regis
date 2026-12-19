# endoflife.output

**Title:** endoflife.output

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

**Description:** Report containing lifecycle information from endoflife.date.

| Property                                       | Pattern | Type                     | Deprecated | Definition | Title/Description                                                                                                                                                                                                                                                                                                                                          |
| ---------------------------------------------- | ------- | ------------------------ | ---------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| + [analyzer](#analyzer )                       | No      | const                    | No         | -          | Unique identifier for the EndOfLife analyzer.                                                                                                                                                                                                                                                                                                              |
| + [repository](#repository )                   | No      | string                   | No         | -          | The image repository that was analyzed.                                                                                                                                                                                                                                                                                                                    |
| + [product](#product )                         | No      | string                   | No         | -          | Product slug used to query endoflife.date.                                                                                                                                                                                                                                                                                                                 |
| - [product_source](#product_source )           | No      | enum (of string)         | No         | -          | Where the product comes from: --meta analyzers.endoflife.product or the verified declarations attestation (the operator), the manifest annotation or config label io.regis.endoflife.product (the producer), the guess from the upstream repository name (--meta upstream or knock's lineage attestation), or the guess from the analyzed repository name. |
| - [version](#version )                         | No      | string or null           | No         | -          | Version matched against the product's cycles. Null when none is declared and the tag holds none.                                                                                                                                                                                                                                                           |
| - [version_source](#version_source )           | No      | enum (of null or string) | No         | -          | Where the version comes from, as product_source; null when there is no version.                                                                                                                                                                                                                                                                            |
| - [rejected_inputs](#rejected_inputs )         | No      | array of object          | No         | -          | Declared values that fail the field's input schema and were not used, --meta included.                                                                                                                                                                                                                                                                     |
| - [declaration_gaps](#declaration_gaps )       | No      | array of string          | No         | -          | Why the declarations attestation could not be read (lookup or verification failure). Empty when it was read, or when there is none.                                                                                                                                                                                                                        |
| + [product_found](#product_found )             | No      | boolean                  | No         | -          | Whether the product was found on endoflife.date.                                                                                                                                                                                                                                                                                                           |
| + [tag](#tag )                                 | No      | string                   | No         | -          | Image tag that was analyzed.                                                                                                                                                                                                                                                                                                                               |
| + [matched_cycle](#matched_cycle )             | No      | object or null           | No         | -          | Release cycle matching the image tag, or null if no match.                                                                                                                                                                                                                                                                                                 |
| + [is_eol](#is_eol )                           | No      | boolean or null          | No         | -          | Whether the matched cycle has reached end-of-life. Null if no match.                                                                                                                                                                                                                                                                                       |
| + [active_cycles_count](#active_cycles_count ) | No      | integer or null          | No         | -          | Number of currently supported release cycles.                                                                                                                                                                                                                                                                                                              |
| + [eol_cycles_count](#eol_cycles_count )       | No      | integer or null          | No         | -          | Number of end-of-life release cycles.                                                                                                                                                                                                                                                                                                                      |
| - [source](#source )                           | No      | object                   | No         | -          | -                                                                                                                                                                                                                                                                                                                                                          |
| - [upstream](#upstream )                       | No      | string                   | No         | -          | The upstream repository the product was guessed from, e.g. docker.io/library/redis. Present only when product_source is upstream.                                                                                                                                                                                                                          |
| - [upstream_source](#upstream_source )         | No      | enum (of string)         | No         | -          | Where the upstream comes from: --meta upstream, or the source in knock's verified lineage attestation (the source dependency of a SLSA provenance of build type https://knock.dev/buildtypes/transform/v1, or the upstream of a SLSA dependency ingestion statement https://slsa.dev/dependency/v1).                                                       |
| - [upstream_digest](#upstream_digest )         | No      | string                   | No         | -          | The upstream digest the copy or rebuild derived from, as knock's lineage attestation states it.                                                                                                                                                                                                                                                            |
| - [upstream_gaps](#upstream_gaps )             | No      | array of string          | No         | -          | Why the upstream could not be read; the product was then guessed from the analyzed repository.                                                                                                                                                                                                                                                             |

## <a name="analyzer"></a>1. ![Required](https://img.shields.io/badge/Required-blue) Property `analyzer`

|          |         |
| -------- | ------- |
| **Type** | `const` |

**Description:** Unique identifier for the EndOfLife analyzer.

Specific value: `"endoflife"`

## <a name="repository"></a>2. ![Required](https://img.shields.io/badge/Required-blue) Property `repository`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The image repository that was analyzed.

## <a name="product"></a>3. ![Required](https://img.shields.io/badge/Required-blue) Property `product`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Product slug used to query endoflife.date.

## <a name="product_source"></a>4. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `product_source`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** Where the product comes from: --meta analyzers.endoflife.product or the verified declarations attestation (the operator), the manifest annotation or config label io.regis.endoflife.product (the producer), the guess from the upstream repository name (--meta upstream or knock's lineage attestation), or the guess from the analyzed repository name.

Must be one of:
* "meta"
* "attestation"
* "annotation"
* "label"
* "upstream"
* "guess"

## <a name="version"></a>5. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `version`

|          |                  |
| -------- | ---------------- |
| **Type** | `string or null` |

**Description:** Version matched against the product's cycles. Null when none is declared and the tag holds none.

## <a name="version_source"></a>6. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `version_source`

|          |                            |
| -------- | -------------------------- |
| **Type** | `enum (of null or string)` |

**Description:** Where the version comes from, as product_source; null when there is no version.

Must be one of:
* "meta"
* "attestation"
* "annotation"
* "label"
* "guess"
* null

## <a name="rejected_inputs"></a>7. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `rejected_inputs`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of object` |

**Description:** Declared values that fail the field's input schema and were not used, --meta included.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                 | Description |
| ----------------------------------------------- | ----------- |
| [rejected_inputs items](#rejected_inputs_items) | -           |

### <a name="rejected_inputs_items"></a>7.1. rejected_inputs items

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

| Property                                   | Pattern | Type             | Deprecated | Definition | Title/Description |
| ------------------------------------------ | ------- | ---------------- | ---------- | ---------- | ----------------- |
| + [source](#rejected_inputs_items_source ) | No      | enum (of string) | No         | -          | -                 |
| + [field](#rejected_inputs_items_field )   | No      | string           | No         | -          | -                 |
| + [error](#rejected_inputs_items_error )   | No      | string           | No         | -          | -                 |

#### <a name="rejected_inputs_items_source"></a>7.1.1. Property `source`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

Must be one of:
* "meta"
* "attestation"
* "annotation"
* "label"

#### <a name="rejected_inputs_items_field"></a>7.1.2. Property `field`

|          |          |
| -------- | -------- |
| **Type** | `string` |

#### <a name="rejected_inputs_items_error"></a>7.1.3. Property `error`

|          |          |
| -------- | -------- |
| **Type** | `string` |

## <a name="declaration_gaps"></a>8. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `declaration_gaps`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Why the declarations attestation could not be read (lookup or verification failure). Empty when it was read, or when there is none.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                   | Description |
| ------------------------------------------------- | ----------- |
| [declaration_gaps items](#declaration_gaps_items) | -           |

### <a name="declaration_gaps_items"></a>8.1. declaration_gaps items

|          |          |
| -------- | -------- |
| **Type** | `string` |

## <a name="product_found"></a>9. ![Required](https://img.shields.io/badge/Required-blue) Property `product_found`

|          |           |
| -------- | --------- |
| **Type** | `boolean` |

**Description:** Whether the product was found on endoflife.date.

## <a name="tag"></a>10. ![Required](https://img.shields.io/badge/Required-blue) Property `tag`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Image tag that was analyzed.

## <a name="matched_cycle"></a>11. ![Required](https://img.shields.io/badge/Required-blue) Property `matched_cycle`

|          |                  |
| -------- | ---------------- |
| **Type** | `object or null` |

**Description:** Release cycle matching the image tag, or null if no match.

| Property                                                     | Pattern | Type              | Deprecated | Definition | Title/Description                                                                                                                      |
| ------------------------------------------------------------ | ------- | ----------------- | ---------- | ---------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| - [cycle](#matched_cycle_cycle )                             | No      | string            | No         | -          | Release cycle identifier (e.g., '22.04').                                                                                              |
| - [release_date](#matched_cycle_release_date )               | No      | string or null    | No         | -          | Official release date of the cycle.                                                                                                    |
| - [eol](#matched_cycle_eol )                                 | No      | string or boolean | No         | -          | End-of-life date or status for this cycle.                                                                                             |
| - [latest](#matched_cycle_latest )                           | No      | string or null    | No         | -          | Latest version available in this cycle.                                                                                                |
| - [latest_release_date](#matched_cycle_latest_release_date ) | No      | string or null    | No         | -          | Release date of the latest version in this cycle.                                                                                      |
| - [lts](#matched_cycle_lts )                                 | No      | boolean or string | No         | -          | Whether this is a Long Term Support cycle, or the date it became one (endoflife.date gives a date for some products, such as Node.js). |

### <a name="matched_cycle_cycle"></a>11.1. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `cycle`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Release cycle identifier (e.g., '22.04').

### <a name="matched_cycle_release_date"></a>11.2. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `release_date`

|          |                  |
| -------- | ---------------- |
| **Type** | `string or null` |

**Description:** Official release date of the cycle.

### <a name="matched_cycle_eol"></a>11.3. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `eol`

|          |                     |
| -------- | ------------------- |
| **Type** | `string or boolean` |

**Description:** End-of-life date or status for this cycle.

### <a name="matched_cycle_latest"></a>11.4. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `latest`

|          |                  |
| -------- | ---------------- |
| **Type** | `string or null` |

**Description:** Latest version available in this cycle.

### <a name="matched_cycle_latest_release_date"></a>11.5. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `latest_release_date`

|          |                  |
| -------- | ---------------- |
| **Type** | `string or null` |

**Description:** Release date of the latest version in this cycle.

### <a name="matched_cycle_lts"></a>11.6. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `lts`

|          |                     |
| -------- | ------------------- |
| **Type** | `boolean or string` |

**Description:** Whether this is a Long Term Support cycle, or the date it became one (endoflife.date gives a date for some products, such as Node.js).

## <a name="is_eol"></a>12. ![Required](https://img.shields.io/badge/Required-blue) Property `is_eol`

|          |                   |
| -------- | ----------------- |
| **Type** | `boolean or null` |

**Description:** Whether the matched cycle has reached end-of-life. Null if no match.

## <a name="active_cycles_count"></a>13. ![Required](https://img.shields.io/badge/Required-blue) Property `active_cycles_count`

|          |                   |
| -------- | ----------------- |
| **Type** | `integer or null` |

**Description:** Number of currently supported release cycles.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

## <a name="eol_cycles_count"></a>14. ![Required](https://img.shields.io/badge/Required-blue) Property `eol_cycles_count`

|          |                   |
| -------- | ----------------- |
| **Type** | `integer or null` |

**Description:** Number of end-of-life release cycles.

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 0 |

## <a name="source"></a>15. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `source`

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

### <a name="source_fetched_at"></a>15.1. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `fetched_at`

|            |             |
| ---------- | ----------- |
| **Type**   | `string`    |
| **Format** | `date-time` |

### <a name="source_built_at"></a>15.2. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `built_at`

|            |             |
| ---------- | ----------- |
| **Type**   | `string`    |
| **Format** | `date-time` |

### <a name="source_version"></a>15.3. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `version`

|          |          |
| -------- | -------- |
| **Type** | `string` |

### <a name="source_checksum"></a>15.4. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `checksum`

|          |          |
| -------- | -------- |
| **Type** | `string` |

## <a name="upstream"></a>16. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `upstream`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The upstream repository the product was guessed from, e.g. docker.io/library/redis. Present only when product_source is upstream.

## <a name="upstream_source"></a>17. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `upstream_source`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** Where the upstream comes from: --meta upstream, or the source in knock's verified lineage attestation (the source dependency of a SLSA provenance of build type https://knock.dev/buildtypes/transform/v1, or the upstream of a SLSA dependency ingestion statement https://slsa.dev/dependency/v1).

Must be one of:
* "meta"
* "attestation"

## <a name="upstream_digest"></a>18. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `upstream_digest`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The upstream digest the copy or rebuild derived from, as knock's lineage attestation states it.

## <a name="upstream_gaps"></a>19. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `upstream_gaps`

|          |                   |
| -------- | ----------------- |
| **Type** | `array of string` |

**Description:** Why the upstream could not be read; the product was then guessed from the analyzed repository.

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

### <a name="upstream_gaps_items"></a>19.1. upstream_gaps items

|          |          |
| -------- | -------- |
| **Type** | `string` |

----------------------------------------------------------------------------------------------------------------------------
Generated using [json-schema-for-humans](https://github.com/coveooss/json-schema-for-humans)
