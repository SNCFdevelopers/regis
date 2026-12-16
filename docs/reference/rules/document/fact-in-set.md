# fact-in-set

A fact read from a source is one of the allowed values.

| Provider | Level | Tags |
| :--- | :--- | :--- |
| document | Critical | compliance |

## Parameters

| Name | Default Value | Description |
| :--- | :--- | :--- |
| `source` | `` | n/a |
| `fact` | `` | n/a |
| `values` | `[]` | n/a |

## Messages

| Type | Message |
| :--- | :--- |
| **Pass** | ${criterion.params.fact} from ${criterion.params.source} is allowed. |
| **Fail** | ${criterion.params.fact} from ${criterion.params.source} is ${results.document.sources.${criterion.params.source}.facts.${criterion.params.fact}}, expected one of ${criterion.params.values}. |

## Playbook Example

```yaml
rules:
  - provider: document
    criterion: fact-in-set
    options:
      fact: ''
      source: ''
      values: []
```

## Condition

```json
{
  "in": [
    {
      "var": {
        "cat": [
          "results.document.sources.",
          {
            "var": "criterion.params.source"
          },
          ".facts.",
          {
            "var": "criterion.params.fact"
          }
        ]
      }
    },
    {
      "var": "criterion.params.values"
    }
  ]
}
```
