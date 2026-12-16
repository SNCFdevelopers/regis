# document-found

The source returned exactly one document.

| Provider | Level | Tags |
| :--- | :--- | :--- |
| document | Critical | compliance |

## Parameters

| Name | Default Value | Description |
| :--- | :--- | :--- |
| `source` | `` | n/a |

## Messages

| Type | Message |
| :--- | :--- |
| **Pass** | Source ${criterion.params.source} has its document. |
| **Fail** | Source ${criterion.params.source}: status is ${results.document.sources.${criterion.params.source}.status}, expected found. |

## Playbook Example

```yaml
rules:
  - provider: document
    criterion: document-found
    options:
      source: ''
```

## Condition

```json
{
  "==": [
    {
      "var": {
        "cat": [
          "results.document.sources.",
          {
            "var": "criterion.params.source"
          },
          ".status"
        ]
      }
    },
    "found"
  ]
}
```
