# tag-blacklist

Image tag should not be 'latest'.

| Provider | Level | Tags |
| :--- | :--- | :--- |
| oci | Warning | lifecycle |

## Messages

| Type | Message |
| :--- | :--- |
| **Pass** | Image tag is not 'latest'. |
| **Fail** | Image is using the 'latest' tag. Use immutable version tags instead. |

## Playbook Example

```yaml
rules:
  - provider: oci
    criterion: tag-blacklist
```

## Condition

```cel
request.tag != "latest"
```
