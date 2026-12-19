"""Pull signed playbooks from an OCI registry, and push them there.

A playbook is published as an OCI 1.1 artifact: a small JSON config that says
what it is, and one tar+gzip layer holding the bundle directory. Its digest is its
identity; a cosign signature says who published it.

Pulling ``oci://<registry>/<repository>:<tag>`` (or ``@sha256:…``):

1. a tag is resolved to a digest first, and everything is then read by digest,
   since a tag can move between the check and the read;
2. the signature is verified for a trusted playbook signer *before* the layer is
   pulled, at every load: a cached verdict would be one more thing to trust;
3. the manifest and the layer are checked against their digests and size limits,
   and the layer is extracted within bounds (:mod:`.bundle`);
4. the bundle lands in a local cache keyed by digest, and loads as a local bundle.

Playbook signers are configured apart from image signers. Whoever may sign an
image must not be able to rewrite the rule that judges it:

- ``REGIS_PLAYBOOK_ISSUER`` with ``REGIS_PLAYBOOK_IDENTITY`` (exact) or
  ``REGIS_PLAYBOOK_IDENTITY_REGEXP``, for a keyless signer;
- ``REGIS_PLAYBOOK_PUBLIC_KEYS``, PEM files separated like ``PATH``.

``REGIS_COSIGN_TRUSTED_ROOT`` and ``REGIS_COSIGN_KEY_IGNORE_TLOG`` describe the
Sigstore instance, not a signer, and apply here too.

Pushing packs and pushes; it never signs. The publisher signs the digest it
prints with cosign, in their own pipeline.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess  # nosec B404
import tempfile
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from regis.adapters.driven.playbook import bundle
from regis.adapters.driven.registry.auth import resolve_credentials
from regis.adapters.driven.tools.public_keys import ignore_tlog, trusted_public_keys
from regis.adapters.driven.tools.regctl import (
    _RegctlCreds,
    _temp_docker_config,
    run_regctl_bytes,
)
from regis.adapters.driven.tools.resolver import ensure_tool
from regis.core.domain.errors import (
    PlaybookError,
    RegistryError,
    ToolError,
    UntrustedPlaybookError,
)

SCHEME = "oci://"
#: The artifact type of a playbook manifest.
ARTIFACT_TYPE = "application/vnd.regis.playbook.v1"
#: The media type of its config: what it is, readable without pulling the layer.
CONFIG_MEDIA_TYPE = "application/vnd.regis.playbook.config.v1+json"
#: The media type of its one layer: the bundle directory.
LAYER_MEDIA_TYPE = "application/vnd.regis.playbook.content.v1.tar+gzip"
MANIFEST_MEDIA_TYPE = "application/vnd.oci.image.manifest.v1+json"
#: The most bytes a playbook manifest may hold.
MAX_MANIFEST_BYTES = 64 * 1024

PLAYBOOK_ISSUER = "REGIS_PLAYBOOK_ISSUER"
PLAYBOOK_IDENTITY = "REGIS_PLAYBOOK_IDENTITY"
PLAYBOOK_IDENTITY_REGEXP = "REGIS_PLAYBOOK_IDENTITY_REGEXP"
PLAYBOOK_PUBLIC_KEYS = "REGIS_PLAYBOOK_PUBLIC_KEYS"
TRUSTED_ROOT = "REGIS_COSIGN_TRUSTED_ROOT"

#: cosign errors that mean "no acceptable signature", not "could not verify".
_COSIGN_NO_MATCH = (
    "no matching",
    "no signatures found",
    "no valid bundles exist",
    "none of the expected identities matched",
    "failed to verify signature",
)


def is_oci(path: str | Path) -> bool:
    """Say whether *path* names a playbook in a registry."""
    return isinstance(path, str) and path.startswith(SCHEME)


@dataclass(frozen=True)
class OciReference:
    """``oci://<registry>/<repository>`` with a tag, a digest, or both."""

    registry: str
    repository: str
    tag: str | None = None
    digest: str | None = None

    @classmethod
    def parse(cls, uri: str) -> OciReference:
        """Parse ``oci://registry/repo:tag``, ``…@sha256:<hex>`` or ``…:tag@sha256:<hex>``.

        Raises:
            PlaybookError: when *uri* is not such a reference.
        """
        if not uri.startswith(SCHEME):
            raise PlaybookError(f"'{uri}' is not an oci:// reference")
        rest = uri[len(SCHEME) :]
        digest = None
        if "@" in rest:
            rest, digest = rest.split("@", 1)
            hexpart = digest.removeprefix("sha256:")
            if (
                not digest.startswith("sha256:")
                or len(hexpart) != 64
                or any(c not in "0123456789abcdef" for c in hexpart)
            ):
                raise PlaybookError(
                    f"'{uri}' names a digest that is not sha256:<64 hex>"
                )
        registry, _, path = rest.partition("/")
        tag = None
        last = path.rsplit("/", 1)[-1]
        if ":" in last:
            path, tag = path.rsplit(":", 1)
        if not registry or not path or (tag is None and digest is None) or tag == "":
            raise PlaybookError(
                f"'{uri}' must read oci://<registry>/<repository>:<tag> or "
                f"oci://<registry>/<repository>@sha256:<digest>"
            )
        return cls(registry, path, tag, digest)

    def at(self, digest: str) -> str:
        """The regctl/cosign reference to *digest* in this repository."""
        return f"{self.registry}/{self.repository}@{digest}"

    def tagged(self) -> str:
        """The regctl reference this reference names as written (tag or digest)."""
        if self.digest:
            return self.at(self.digest)
        return f"{self.registry}/{self.repository}:{self.tag}"


@dataclass(frozen=True)
class Signer:
    """A trusted playbook signer: how the report names it, and the cosign flags."""

    name: Mapping[str, str]
    args: tuple[str, ...]


def playbook_signers() -> tuple[list[Signer], list[str]]:
    """Read the playbook signers the operator configured, and one gap per unusable key."""
    signers: list[Signer] = []
    root = os.environ.get(TRUSTED_ROOT)
    root_args = ("--trusted-root", root) if root else ()
    issuer = os.environ.get(PLAYBOOK_ISSUER, "")
    identity = os.environ.get(PLAYBOOK_IDENTITY, "")
    identity_regexp = os.environ.get(PLAYBOOK_IDENTITY_REGEXP, "")
    if issuer and (identity or identity_regexp):
        flag = "--certificate-identity" if identity else "--certificate-identity-regexp"
        value = identity or identity_regexp
        signers.append(
            Signer(
                {"identity": value, "issuer": issuer},
                ("--certificate-oidc-issuer", issuer, flag, value, *root_args),
            )
        )
    keys, gaps = trusted_public_keys(PLAYBOOK_PUBLIC_KEYS)
    tlog = ("--insecure-ignore-tlog=true",) if ignore_tlog() else root_args
    signers += [Signer({"key": k.fingerprint}, ("--key", k.path, *tlog)) for k in keys]
    return signers, gaps


@dataclass(frozen=True)
class FetchedPlaybook:
    """A playbook pulled from a registry: its local bundle, and where it came from."""

    path: Path
    #: ``{uri, digest, signer}`` for the report; ``signer`` is None only when an
    #: unsigned playbook was allowed, and ``unsigned_allowed`` then says so.
    source: dict[str, Any]


def default_cache_dir() -> Path:
    """``$REGIS_CACHE_DIR/playbooks``, else ``$XDG_CACHE_HOME/regis/playbooks``."""
    explicit = os.environ.get("REGIS_CACHE_DIR")
    if explicit:
        return Path(explicit) / "playbooks"
    xdg = os.environ.get("XDG_CACHE_HOME")
    base = Path(xdg) if xdg else Path.home() / ".cache"
    return base / "regis" / "playbooks"


Regctl = Callable[[str, list[str]], bytes]
Cosign = Callable[[str, list[str]], "subprocess.CompletedProcess[str]"]


def _regctl(registry: str, args: list[str]) -> bytes:
    username, password = resolve_credentials(registry)
    return run_regctl_bytes(_RegctlCreds(registry, username, password), args)


def _cosign(registry: str, args: list[str]) -> subprocess.CompletedProcess[str]:
    binary = ensure_tool("cosign")
    env = os.environ.copy()
    username, password = resolve_credentials(registry)
    config_dir = None
    if username and password:
        config_dir = _temp_docker_config(_RegctlCreds(registry, username, password))
        env["DOCKER_CONFIG"] = config_dir
    try:
        return subprocess.run(  # nosec B603
            [binary, *args],
            capture_output=True,
            text=True,
            check=False,
            env=env,
            timeout=120,
        )
    except subprocess.TimeoutExpired as exc:
        raise ToolError("cosign timed out after 120s") from exc
    finally:
        if config_dir:
            shutil.rmtree(config_dir, ignore_errors=True)


def _sha256(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _subject(stdout: str) -> str | None:
    """The certificate subject cosign printed, when it printed one."""
    try:
        payloads = json.loads(stdout)
    except ValueError:
        return None
    for payload in payloads if isinstance(payloads, list) else []:
        optional = payload.get("optional") if isinstance(payload, dict) else None
        if isinstance(optional, dict) and isinstance(optional.get("Subject"), str):
            return str(optional["Subject"])
    return None


class OciPlaybookStore:
    """Pull and push playbook artifacts with regctl, verify them with cosign."""

    def __init__(
        self,
        *,
        cache_dir: Path | None = None,
        regctl: Regctl = _regctl,
        cosign: Cosign = _cosign,
        signers: Callable[[], tuple[list[Signer], list[str]]] = playbook_signers,
    ) -> None:
        self._cache_dir = cache_dir or default_cache_dir()
        self._regctl = regctl
        self._cosign = cosign
        self._signers = signers

    # ------------------------------------------------------------------ pull

    def fetch(self, uri: str, *, allow_unsigned: bool = False) -> FetchedPlaybook:
        """Pull the playbook *uri* names, verified, into the local cache.

        Raises:
            UntrustedPlaybookError: when no trusted signer signed it and
                *allow_unsigned* is False.
            PlaybookError: when the artifact cannot be read, is not a playbook,
                or breaks a limit.
        """
        ref = OciReference.parse(uri)
        digest = self._resolve(ref)
        signer = self._verify(ref, digest, allow_unsigned=allow_unsigned)
        path = self._cached(digest) or self._pull(ref, digest)
        source: dict[str, Any] = {"uri": uri, "digest": digest, "signer": signer}
        if signer is None:
            source["unsigned_allowed"] = True
        return FetchedPlaybook(path, source)

    def _resolve(self, ref: OciReference) -> str:
        if ref.digest:
            return ref.digest
        try:
            out = self._regctl(ref.registry, ["image", "digest", ref.tagged()])
        except RegistryError as exc:
            raise PlaybookError(
                f"cannot resolve {SCHEME}{ref.tagged()}: {exc}"
            ) from exc
        digest = out.decode("utf-8", errors="replace").strip()
        if not digest.startswith("sha256:"):
            raise PlaybookError(
                f"the registry gave no sha256 digest for {SCHEME}{ref.tagged()}: {digest!r}"
            )
        return digest

    def _verify(
        self, ref: OciReference, digest: str, *, allow_unsigned: bool
    ) -> dict[str, str] | None:
        """Return the first trusted signer that signed *digest*, else refuse or allow."""
        signers, gaps = self._signers()
        target = ref.at(digest)
        for signer in signers:
            try:
                proc = self._cosign(ref.registry, ["verify", target, *signer.args])
            except ToolError as exc:
                gaps.append(f"signer {_label(signer.name)}: {exc}")
                continue
            if proc.returncode == 0:
                name = dict(signer.name)
                subject = _subject(proc.stdout)
                if "identity" in name and subject:
                    name["identity"] = subject
                return name
            if not any(m in proc.stderr for m in _COSIGN_NO_MATCH):
                tail = proc.stderr.strip()[-300:]
                gaps.append(
                    f"signer {_label(signer.name)}: cosign verify failed: {tail}"
                )
        if allow_unsigned:
            return None
        if not signers:
            why = (
                "no playbook signer is configured: set REGIS_PLAYBOOK_ISSUER with "
                "REGIS_PLAYBOOK_IDENTITY (or _IDENTITY_REGEXP), or REGIS_PLAYBOOK_PUBLIC_KEYS"
            )
        else:
            why = "no trusted playbook signer signed it"
        detail = "".join(f"\n  - {gap}" for gap in gaps)
        raise UntrustedPlaybookError(
            f"refusing playbook {SCHEME}{target}: {why}{detail}"
        )

    def _cached(self, digest: str) -> Path | None:
        path = self._cache_dir / digest.replace(":", "-")
        return path if path.is_dir() else None

    def _pull(self, ref: OciReference, digest: str) -> Path:
        layer_desc = self._manifest_layer(ref, digest)
        try:
            layer = self._regctl(
                ref.registry,
                [
                    "blob",
                    "get",
                    f"{ref.registry}/{ref.repository}",
                    layer_desc["digest"],
                ],
            )
        except RegistryError as exc:
            raise PlaybookError(
                f"cannot pull the playbook layer of {SCHEME}{ref.at(digest)}: {exc}"
            ) from exc
        if len(layer) != layer_desc["size"] or _sha256(layer) != layer_desc["digest"]:
            raise PlaybookError(
                f"the playbook layer of {SCHEME}{ref.at(digest)} does not match its digest"
            )
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(prefix=".pull-", dir=self._cache_dir))
        try:
            bundle.extract(layer, staging)
            final = self._cache_dir / digest.replace(":", "-")
            try:
                staging.rename(final)
            except OSError:
                # Another run cached the same digest first: same bytes, keep theirs.
                if not final.is_dir():
                    raise
                shutil.rmtree(staging, ignore_errors=True)
            return final
        except BaseException:
            shutil.rmtree(staging, ignore_errors=True)
            raise

    def _manifest_layer(self, ref: OciReference, digest: str) -> dict[str, Any]:
        """Read the manifest by digest and return its one playbook layer descriptor."""
        where = f"{SCHEME}{ref.at(digest)}"
        try:
            raw = self._regctl(
                ref.registry,
                ["manifest", "get", ref.at(digest), "--format", "raw-body"],
            )
        except RegistryError as exc:
            raise PlaybookError(f"cannot read the manifest of {where}: {exc}") from exc
        if len(raw) > MAX_MANIFEST_BYTES:
            raise PlaybookError(
                f"the manifest of {where} exceeds {MAX_MANIFEST_BYTES} bytes"
            )
        if _sha256(raw) != digest:
            raise PlaybookError(f"the manifest of {where} does not match its digest")
        try:
            manifest = json.loads(raw)
        except ValueError as exc:
            raise PlaybookError(f"the manifest of {where} is not JSON: {exc}") from exc
        config = manifest.get("config") or {}
        kind = manifest.get("artifactType")
        if (
            kind not in (None, ARTIFACT_TYPE)
            or config.get("mediaType") != CONFIG_MEDIA_TYPE
        ):
            raise PlaybookError(
                f"{where} is not a regis playbook: artifactType {kind!r}, config "
                f"{config.get('mediaType')!r}; expected {ARTIFACT_TYPE!r}, {CONFIG_MEDIA_TYPE!r}"
            )
        layers = manifest.get("layers") or []
        if len(layers) != 1 or layers[0].get("mediaType") != LAYER_MEDIA_TYPE:
            raise PlaybookError(
                f"{where} must hold exactly one layer of type {LAYER_MEDIA_TYPE}"
            )
        layer = layers[0]
        size = layer.get("size")
        if not isinstance(size, int) or size < 0 or size > bundle.MAX_LAYER_BYTES:
            raise PlaybookError(
                f"the playbook layer of {where} declares {size!r} bytes; at most "
                f"{bundle.MAX_LAYER_BYTES}"
            )
        if not str(layer.get("digest", "")).startswith("sha256:"):
            raise PlaybookError(f"the playbook layer of {where} has no sha256 digest")
        return {"digest": layer["digest"], "size": size}

    # ------------------------------------------------------------------ push

    def push(self, directory: Path, uri: str, playbook: Mapping[str, Any]) -> str:
        """Pack the bundle in *directory* and push it to *uri*; return its digest.

        *playbook* is the validated, loaded playbook: its name and version go into
        the config. Nothing is signed.

        Raises:
            PlaybookError: when *uri* names a digest, the bundle cannot be packed,
                or the registry refuses the push.
        """
        ref = OciReference.parse(uri)
        if ref.digest or not ref.tag:
            raise PlaybookError(f"push to a tag, not a digest: '{uri}'")
        layer = bundle.pack(directory)
        config = {
            "apiVersion": playbook.get("apiVersion"),
            "name": playbook.get("slug"),
            "version": playbook.get("version"),
        }
        with tempfile.TemporaryDirectory(prefix="regis-push-") as tmp:
            layer_path = Path(tmp) / "playbook.tar.gz"
            config_path = Path(tmp) / "config.json"
            layer_path.write_bytes(layer)
            config_path.write_text(json.dumps(config, sort_keys=True), encoding="utf-8")
            try:
                self._regctl(
                    ref.registry,
                    [
                        "artifact",
                        "put",
                        "--artifact-type",
                        ARTIFACT_TYPE,
                        "--config-type",
                        CONFIG_MEDIA_TYPE,
                        "--config-file",
                        str(config_path),
                        "--file-media-type",
                        LAYER_MEDIA_TYPE,
                        "--file",
                        str(layer_path),
                        ref.tagged(),
                    ],
                )
            except RegistryError as exc:
                raise PlaybookError(f"cannot push to {uri}: {exc}") from exc
        return self._resolve(ref)


def _label(name: Mapping[str, str]) -> str:
    return name.get("key") or name.get("identity") or "?"
