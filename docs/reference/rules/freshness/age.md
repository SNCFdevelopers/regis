# age

Image should be less than expected days old.

| Provider | Level | Tags |
| :--- | :--- | :--- |
| freshness | Warning | freshness |

## Parameters

| Name | Default Value | Description |
| :--- | :--- | :--- |
| `max_days` | `30` | n/a |

## Messages

| Type | Message |
| :--- | :--- |
| **Pass** | Image is less than ${criterion.params.max_days} days old, or its build date is pinned (reproducible build). |
| **Fail** | Image is older than ${criterion.params.max_days} days (${results.freshness.age_days} days). |

## Playbook Example

```yaml
rules:
  - provider: freshness
    criterion: age
    options:
      max_days: 30
```

## Condition

```cel
results.freshness.reproducible_build || results.freshness.age_days < criterion.params.max_days
```
