# product-not-self-declared

The end-of-life product is not named by the image's own label.

| Provider | Level | Tags |
| :--- | :--- | :--- |
| endoflife | Warning | endoflife |

## Messages

| Type | Message |
| :--- | :--- |
| **Pass** | The product checked is named by the operator or guessed from the image name. |
| **Fail** | The product checked (${results.endoflife.product}) is named by the image's own label io.regis.endoflife.product. |

## Playbook Example

```yaml
rules:
  - provider: endoflife
    criterion: product-not-self-declared
```

## Condition

```json
{
  "!=": [
    {
      "var": "results.endoflife.product_source"
    },
    "label"
  ]
}
```
