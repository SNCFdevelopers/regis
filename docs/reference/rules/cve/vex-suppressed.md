# vex-suppressed

Max allowed findings set aside by an OpenVEX statement that match a CEL predicate on one of them, `v`. For example, refuse a statement given as a file: `v.VexSource != "attestation"`, or one older than six months: `days_until(v.VexTimestamp) < -180`.

| Provider | Level | Tags |
| :--- | :--- | :--- |
| cve | Warning | security |

## Parameters

| Name | Default Value | Description |
| :--- | :--- | :--- |
| `where` | required | A CEL expression |
| `max_count` | `0` | n/a |

## Messages

| Type | Message |
| :--- | :--- |
| **Pass** | No more than ${criterion.params.max_count} findings set aside by VEX match ${criterion.params.where}. |
| **Fail** | More than ${criterion.params.max_count} findings set aside by VEX match ${criterion.params.where}. |

## Playbook Example

```yaml
rules:
  - provider: cve
    criterion: vex-suppressed
    options:
      max_count: 0
      where: <CEL expression>
```

## Condition

```cel
results.cve.suppressed.filter(v, ${criterion.params.where}).size() <= criterion.params.max_count
```
