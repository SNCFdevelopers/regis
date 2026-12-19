# declarations/v1 predicate

**Title:** declarations/v1 predicate

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

**Description:** The predicate of an in-toto attestation of type https://regis.dev/predicate/declarations/v1 (ADR local/0023): the analyzer inputs an operator declares about one digest, in the shape of --meta analyzers.<analyzer>.<field>. regis trusts it only when cosign verifies it for a configured signer; among several, the latest attested_at wins. A predicate that does not match this schema is ignored and reported as a gap. Each analyzer's own fields are checked afterwards against its schema under meta/analyzers/.

| Property                       | Pattern | Type   | Deprecated | Definition | Title/Description                                                                                                                                    |
| ------------------------------ | ------- | ------ | ---------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| + [analyzers](#analyzers )     | No      | object | No         | -          | Inputs per analyzer name, e.g. {"endoflife": {"product": "nodejs", "version": "22"}}. An empty object retracts what an earlier attestation declared. |
| + [attested_at](#attested_at ) | No      | string | No         | -          | When the attester signed the declarations, RFC 3339 with an offset (e.g. 2026-12-18T10:00:00Z). Orders several verified attestations on one digest.  |

## <a name="analyzers"></a>1. ![Required](https://img.shields.io/badge/Required-blue) Property `analyzers`

|                           |                                                                                                        |
| ------------------------- | ------------------------------------------------------------------------------------------------------ |
| **Type**                  | `object`                                                                                               |
| **Additional properties** | [![Should-conform](https://img.shields.io/badge/Should-conform-blue)](#analyzers_additionalProperties) |

**Description:** Inputs per analyzer name, e.g. {"endoflife": {"product": "nodejs", "version": "22"}}. An empty object retracts what an earlier attestation declared.

| Property                               | Pattern | Type   | Deprecated | Definition | Title/Description                      |
| -------------------------------------- | ------- | ------ | ---------- | ---------- | -------------------------------------- |
| - [](#analyzers_additionalProperties ) | No      | object | No         | -          | The analyzer's inputs, field by field. |

### <a name="analyzers_additionalProperties"></a>1.1. Property `additionalProperties`

|                           |                                                                             |
| ------------------------- | --------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                    |
| **Additional properties** | ![Any type: allowed](https://img.shields.io/badge/Any%20type-allowed-green) |

**Description:** The analyzer's inputs, field by field.

## <a name="attested_at"></a>2. ![Required](https://img.shields.io/badge/Required-blue) Property `attested_at`

|            |             |
| ---------- | ----------- |
| **Type**   | `string`    |
| **Format** | `date-time` |

**Description:** When the attester signed the declarations, RFC 3339 with an offset (e.g. 2026-12-18T10:00:00Z). Orders several verified attestations on one digest.

----------------------------------------------------------------------------------------------------------------------------
Generated using [json-schema-for-humans](https://github.com/coveooss/json-schema-for-humans)
