# user-blacklist

Image must not run as root. An empty user is root; a user name is not resolved to its uid.

| Provider | Level | Tags |
| :--- | :--- | :--- |
| oci | Critical | security |

## Parameters

| Name | Default Value | Description |
| :--- | :--- | :--- |
| `forbidden_user` | `root` | n/a |

## Messages

| Type | Message |
| :--- | :--- |
| **Pass** | Image runs as '${results.oci.platforms.0.user}', not as root. |
| **Fail** | Image runs as root or as '${criterion.params.forbidden_user}' (user '${results.oci.platforms.0.user}'; no user means root). |

## Playbook Example

```yaml
rules:
  - provider: oci
    criterion: user-blacklist
    options:
      forbidden_user: root
```

## Condition

```cel
results.oci.platforms[0].user != "" && !results.oci.platforms[0].user.matches("^(root|0)(:.*)?$") && results.oci.platforms[0].user != criterion.params.forbidden_user
```
