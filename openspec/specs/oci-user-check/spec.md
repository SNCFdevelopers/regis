# oci-user-check Specification

## Purpose
Defines when the `oci` criterion `user-blacklist` considers that an image runs as root, so that a playbook rule built on it refuses root images however their user is spelled.

## Requirements

### Requirement: An image that runs as root fails the criterion

The criterion SHALL fail when the user of the image's first platform config is empty, `root` or `0`, alone or followed by `:` and any group.

#### Scenario: No declared user

- **WHEN** an image's config has no `User` (or an empty one)
- **THEN** the rule fails, and its message says the image runs as root because it declares no user

#### Scenario: Numeric root

- **WHEN** an image's config `User` is `0`, `0:0` or `0:1000`
- **THEN** the rule fails

#### Scenario: Named root with a group

- **WHEN** an image's config `User` is `root` or `root:root`
- **THEN** the rule fails

#### Scenario: Non-root user

- **WHEN** an image's config `User` is `101:101`, `999` or `app`
- **THEN** the rule passes

### Requirement: The forbidden user still fails in addition to root

The criterion SHALL also fail when the user equals the `forbidden_user` parameter exactly, and a `forbidden_user` other than `root` SHALL NOT make a root image pass.

#### Scenario: Custom forbidden user

- **WHEN** a playbook sets `forbidden_user: "1000:1000"` and the image's `User` is `1000:1000`
- **THEN** the rule fails

#### Scenario: Custom forbidden user and a root image

- **WHEN** a playbook sets `forbidden_user: "1000:1000"` and the image declares no user
- **THEN** the rule fails

### Requirement: An unreadable user is not a pass

The criterion SHALL report `incomplete` when the analyzer could not read the image config and reports the user as `unknown`.

#### Scenario: Config not readable

- **WHEN** the `oci` analyzer reports `user: unknown`
- **THEN** the rule is `incomplete`, not `passed`
