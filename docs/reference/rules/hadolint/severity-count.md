# severity-count

Max allowed violations for a given severity level.

| Provider | Level | Tags |
| :--- | :--- | :--- |
| hadolint | Warning | best-practices |

## Parameters

| Name | Default Value | Description |
| :--- | :--- | :--- |
| `level` | `error` | n/a |
| `max_count` | `0` | n/a |

## Messages

| Type | Message |
| :--- | :--- |
| **Pass** | Hadolint ${criterion.params.level} issues are within limits. |
| **Fail** | Hadolint found ${results.hadolint.issues_by_level.${criterion.params.level}} ${criterion.params.level} issues (max allowed: ${criterion.params.max_count}). |

## Playbook Example

```yaml
rules:
  - provider: hadolint
    criterion: severity-count
    options:
      level: error
      max_count: 0
```

## Condition

```cel
results.hadolint.issues_by_level[criterion.params.level] <= criterion.params.max_count
```
