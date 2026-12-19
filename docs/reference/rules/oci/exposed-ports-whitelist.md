# exposed-ports-whitelist

Image exposes permitted ports.

| Provider | Level | Tags |
| :--- | :--- | :--- |
| oci | Warning | security |

## Parameters

| Name | Default Value | Description |
| :--- | :--- | :--- |
| `allowed_ports` | `['80', '443']` | n/a |

## Messages

| Type | Message |
| :--- | :--- |
| **Pass** | All exposed ports are allowed. |
| **Fail** | Image exposes unauthorized ports: ${results.oci.platforms.0.exposed_ports}. |

## Playbook Example

```yaml
rules:
  - provider: oci
    criterion: exposed-ports-whitelist
    options:
      allowed_ports:
      - '80'
      - '443'
```

## Condition

```cel
results.oci.platforms[0].exposed_ports.all(p, p in criterion.params.allowed_ports)
```
