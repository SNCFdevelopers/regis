# fact-not-before

A date fact read from a source is at least margin_days away.

| Provider | Level | Tags |
| :--- | :--- | :--- |
| document | Critical | compliance |

## Parameters

| Name | Default Value | Description |
| :--- | :--- | :--- |
| `source` | `` | n/a |
| `fact` | `` | n/a |
| `margin_days` | `0` | n/a |

## Messages

| Type | Message |
| :--- | :--- |
| **Pass** | ${criterion.params.fact} from ${criterion.params.source} is at least ${criterion.params.margin_days} days away. |
| **Fail** | ${criterion.params.fact} from ${criterion.params.source} is ${results.document.sources.${criterion.params.source}.facts.${criterion.params.fact}}, less than ${criterion.params.margin_days} days away or not a date. |

## Playbook Example

```yaml
rules:
  - provider: document
    criterion: fact-not-before
    options:
      fact: ''
      margin_days: 0
      source: ''
```

## Condition

```json
{
  ">=": [
    {
      "days_until": [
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
        }
      ]
    },
    {
      "var": "criterion.params.margin_days"
    }
  ]
}
```
