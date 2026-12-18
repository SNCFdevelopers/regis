# version-not-self-declared

The end-of-life version is not named by the image itself.

| Provider | Level | Tags |
| :--- | :--- | :--- |
| endoflife | Warning | endoflife |

## Messages

| Type | Message |
| :--- | :--- |
| **Pass** | The version checked is named by the operator or guessed from the tag. |
| **Fail** | The version checked (${results.endoflife.version}) is named by the image itself (${results.endoflife.version_source} io.regis.endoflife.version). |

## Playbook Example

```yaml
rules:
  - provider: endoflife
    criterion: version-not-self-declared
```

## Condition

```json
{
  "!": {
    "in": [
      {
        "var": "results.endoflife.version_source"
      },
      [
        "annotation",
        "label"
      ]
    ]
  }
}
```
