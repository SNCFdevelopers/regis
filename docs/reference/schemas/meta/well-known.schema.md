# Regis Well-Known Metadata

**Title:** Regis Well-Known Metadata

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

**Description:** Standard metadata fields recognized by regis across all playbooks.

| Property                     | Pattern | Type   | Deprecated | Definition | Title/Description                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| ---------------------------- | ------- | ------ | ---------- | ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| - [ci](#ci )                 | No      | object | No         | -          | Continuous-integration context for the analysis run.                                                                                                                                                                                                                                                                                                                                                                                                          |
| - [upstream](#upstream )     | No      | string | No         | -          | The upstream repository the analyzed image was copied or rebuilt from, e.g. docker.io/library/redis. The project analyzers (popularity, freshness, versioning) read it instead of the analyzed repository. Wins over the source in knock's lineage attestation (the source dependency of a SLSA provenance of build type https://knock.dev/buildtypes/transform/v1, or the upstream of a SLSA dependency ingestion statement https://slsa.dev/dependency/v1). |
| - [](#additionalProperties ) | No      | object | No         | -          | -                                                                                                                                                                                                                                                                                                                                                                                                                                                             |

## <a name="ci"></a>1. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `ci`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

**Description:** Continuous-integration context for the analysis run.

| Property                        | Pattern | Type             | Deprecated | Definition | Title/Description                |
| ------------------------------- | ------- | ---------------- | ---------- | ---------- | -------------------------------- |
| - [platform](#ci_platform )     | No      | enum (of string) | No         | -          | CI platform running the analysis |
| - [job](#ci_job )               | No      | object           | No         | -          | -                                |
| - [](#ci_additionalProperties ) | No      | object           | No         | -          | -                                |

### <a name="ci_platform"></a>1.1. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `platform`

|          |                    |
| -------- | ------------------ |
| **Type** | `enum (of string)` |

**Description:** CI platform running the analysis

Must be one of:
* "github"
* "gitlab"

### <a name="ci_job"></a>1.2. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `job`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

| Property                            | Pattern | Type   | Deprecated | Definition | Title/Description               |
| ----------------------------------- | ------- | ------ | ---------- | ---------- | ------------------------------- |
| - [id](#ci_job_id )                 | No      | string | No         | -          | Unique identifier of the CI job |
| - [url](#ci_job_url )               | No      | string | No         | -          | URL to the CI job run           |
| - [](#ci_job_additionalProperties ) | No      | object | No         | -          | -                               |

#### <a name="ci_job_id"></a>1.2.1. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `id`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Unique identifier of the CI job

#### <a name="ci_job_url"></a>1.2.2. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `url`

|            |          |
| ---------- | -------- |
| **Type**   | `string` |
| **Format** | `uri`    |

**Description:** URL to the CI job run

## <a name="upstream"></a>2. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `upstream`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** The upstream repository the analyzed image was copied or rebuilt from, e.g. docker.io/library/redis. The project analyzers (popularity, freshness, versioning) read it instead of the analyzed repository. Wins over the source in knock's lineage attestation (the source dependency of a SLSA provenance of build type https://knock.dev/buildtypes/transform/v1, or the upstream of a SLSA dependency ingestion statement https://slsa.dev/dependency/v1).

| Restrictions                      |                                                                                                 |
| --------------------------------- | ----------------------------------------------------------------------------------------------- |
| **Must match regular expression** | ```^[A-Za-z0-9.:/_-]+$``` [Test](https://regex101.com/?regex=%5E%5BA-Za-z0-9.%3A%2F_-%5D%2B%24) |

----------------------------------------------------------------------------------------------------------------------------
Generated using [json-schema-for-humans](https://github.com/coveooss/json-schema-for-humans)
