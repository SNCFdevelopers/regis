# endoflife.inputs

**Title:** endoflife.inputs

|                           |                                                                |
| ------------------------- | -------------------------------------------------------------- |
| **Type**                  | `object`                                                       |
| **Additional properties** | ![Not allowed](https://img.shields.io/badge/Not%20allowed-red) |

**Description:** What the endoflife analyzer cannot read from the image: --meta analyzers.endoflife.<field>, or the same field in a verified declarations attestation (predicate https://regis.dev/predicate/declarations/v1). The image may give it as io.regis.endoflife.<field>, a manifest annotation or config label, both the producer's word. Precedence: --meta, the attestation, the annotation, the label, the guess.

| Property               | Pattern | Type   | Deprecated | Definition | Title/Description                                                                                            |
| ---------------------- | ------- | ------ | ---------- | ---------- | ------------------------------------------------------------------------------------------------------------ |
| - [product](#product ) | No      | string | No         | -          | endoflife.date product slug, e.g. nodejs (https://endoflife.date/api/v1/products).                           |
| - [version](#version ) | No      | string | No         | -          | Version or release cycle of the product in the image, e.g. 22 or 3.19, matched against the product's cycles. |

## <a name="product"></a>1. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `product`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** endoflife.date product slug, e.g. nodejs (https://endoflife.date/api/v1/products).

| Restrictions                      |                                                                                                         |
| --------------------------------- | ------------------------------------------------------------------------------------------------------- |
| **Must match regular expression** | ```^[a-z0-9][a-z0-9.+-]*$``` [Test](https://regex101.com/?regex=%5E%5Ba-z0-9%5D%5Ba-z0-9.%2B-%5D%2A%24) |

## <a name="version"></a>2. ![Optional](https://img.shields.io/badge/Optional-yellow) Property `version`

|          |          |
| -------- | -------- |
| **Type** | `string` |

**Description:** Version or release cycle of the product in the image, e.g. 22 or 3.19, matched against the product's cycles.

| Restrictions                      |                                                                                                                     |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| **Must match regular expression** | ```^[0-9A-Za-z][0-9A-Za-z.+-]*$``` [Test](https://regex101.com/?regex=%5E%5B0-9A-Za-z%5D%5B0-9A-Za-z.%2B-%5D%2A%24) |

----------------------------------------------------------------------------------------------------------------------------
Generated using [json-schema-for-humans](https://github.com/coveooss/json-schema-for-humans)
