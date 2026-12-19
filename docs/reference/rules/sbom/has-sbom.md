# has-sbom

Image must provide a Software Bill of Materials.

| Provider | Level | Tags |
| :--- | :--- | :--- |
| sbom | Warning | compliance |

## Messages

| Type | Message |
| :--- | :--- |
| **Pass** | SBOM is available for this image. |
| **Fail** | No SBOM could be generated or found for this image. |

## Playbook Example

```yaml
rules:
  - provider: sbom
    criterion: has-sbom
```

## Condition

```cel
results.sbom.has_sbom == true
```
