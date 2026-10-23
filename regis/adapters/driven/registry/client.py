"""HTTP client for the Docker Registry V2 API."""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urlsplit

import requests

from regis.core.domain.errors import RegistryError as _CoreRegistryError

logger = logging.getLogger(__name__)

# Docker Hub authentication endpoint, used only when a Docker Hub host omits
# the realm from its challenge.
_DOCKER_HUB_HOSTS = frozenset({"docker.io", "index.docker.io", "registry-1.docker.io"})
_DOCKER_AUTH_URL = "https://auth.docker.io/token"
_DOCKER_AUTH_SERVICE = "registry.docker.io"


class RegistryError(_CoreRegistryError):
    """Raised when a registry API call fails.

    Subclasses the core :class:`regis.core.domain.errors.RegistryError` so the
    hexagonal core can catch legacy-branch registry failures by their core type
    during the P3 bridge (the core must not import this adapter module).
    """


class RegistryClient:
    """Client for interacting with a Docker Registry V2 API.

    Handles token-based authentication transparently.

    Args:
        registry: Registry hostname (e.g. ``registry-1.docker.io``).
        repository: Full repository path (e.g. ``library/nginx``).
        timeout: HTTP request timeout in seconds.
    """

    def __init__(
        self,
        registry: str,
        repository: str,
        *,
        username: str | None = None,
        password: str | None = None,
        timeout: int = 30,
    ) -> None:
        self.registry = registry
        self.repository = repository
        self.username = username
        self.password = password
        self.timeout = timeout
        self._session = requests.Session()
        self._token: str | None = None
        self._base_url = f"https://{registry}/v2"

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def list_tags(self) -> list[str]:
        """Return all tags for the repository.

        Returns:
            Sorted list of tag names.

        Raises:
            RegistryError: If the API call fails.
        """
        data = self._get(f"/{self.repository}/tags/list")
        tags: list[str] = data.get("tags") or []
        return sorted(tags)

    def get_manifest(self, tag: str) -> dict[str, Any]:
        """Fetch the manifest for a given tag.

        Tries the OCI / Docker V2 fat manifest first, then falls back to
        the V2 schema 2 manifest.

        Args:
            tag: The image tag.

        Returns:
            Parsed manifest JSON.
        """
        accept = (
            "application/vnd.oci.image.index.v1+json, "
            "application/vnd.docker.distribution.manifest.list.v2+json, "
            "application/vnd.oci.image.manifest.v1+json, "
            "application/vnd.docker.distribution.manifest.v2+json"
        )
        return self._get(f"/{self.repository}/manifests/{tag}", accept=accept)

    def get_blob(self, digest: str) -> dict[str, Any]:
        """Fetch a blob (typically an image config) by digest.

        Args:
            digest: The blob digest (e.g. ``sha256:abc123...``).

        Returns:
            Parsed blob JSON.
        """
        return self._get(f"/{self.repository}/blobs/{digest}")

    def get_digest(self, tag: str) -> str | None:
        """Fetch the Docker-Content-Digest for a given tag using a HEAD request.

        Args:
            tag: The image tag.

        Returns:
            The digest string (e.g. ``sha256:abc...``), or None if not returned by the registry.

        Raises:
            RegistryError: If the API call fails.
        """
        accept = (
            "application/vnd.oci.image.index.v1+json, "
            "application/vnd.docker.distribution.manifest.list.v2+json, "
            "application/vnd.oci.image.manifest.v1+json, "
            "application/vnd.docker.distribution.manifest.v2+json"
        )
        url = self._base_url + f"/{self.repository}/manifests/{tag}"
        headers = {"Accept": accept}

        # Try without auth first, then authenticate on 401.
        resp = self._request(url, headers, method="HEAD")
        if resp.status_code == 401:
            self._authenticate(resp)
            resp = self._request(url, headers, method="HEAD")

        if resp.status_code != 200:
            raise RegistryError(f"Registry returned {resp.status_code} for HEAD {url}")

        return resp.headers.get("Docker-Content-Digest")

    def get_referrers(self, digest: str) -> list[dict[str, Any]]:
        """Return the OCI referrer descriptors of *digest*.

        Tries the Referrers API, then the ``sha256-<hex>`` fallback tag (OCI
        distribution spec) when the API answers 404. Both absent means no referrers.

        Raises:
            RegistryError: If either lookup fails with a status other than 404.
        """
        accept = "application/vnd.oci.image.index.v1+json"
        paths = (
            f"/{self.repository}/referrers/{digest}",
            f"/{self.repository}/manifests/{digest.replace(':', '-')}",
        )
        for path in paths:
            url = self._base_url + path
            resp = self._request(url, {"Accept": accept})
            if resp.status_code == 401:
                self._authenticate(resp)
                resp = self._request(url, {"Accept": accept})
            if resp.status_code == 404:
                continue
            if resp.status_code != 200:
                raise RegistryError(
                    f"Registry returned {resp.status_code} for {url}: {resp.text[:200]}"
                )
            manifests: list[dict[str, Any]] = resp.json().get("manifests") or []
            return manifests
        return []

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _get(
        self,
        path: str,
        *,
        accept: str | None = None,
    ) -> dict[str, Any]:
        """Make an authenticated GET request to the registry."""
        url = self._base_url + path
        headers: dict[str, str] = {}

        if accept:
            headers["Accept"] = accept

        # Try without auth first, then authenticate on 401.
        resp = self._request(url, headers)
        if resp.status_code == 401:
            self._authenticate(resp)
            resp = self._request(url, headers)

        if resp.status_code != 200:
            raise RegistryError(
                f"Registry returned {resp.status_code} for {url}: {resp.text[:200]}"
            )

        return resp.json()  # type: ignore[no-any-return]

    def _request(
        self,
        url: str,
        headers: dict[str, str],
        method: str = "GET",
    ) -> requests.Response:
        """Execute a single HTTP request, attaching the bearer token if available."""
        req_headers = {**headers}
        if self._token:
            req_headers["Authorization"] = f"Bearer {self._token}"

        logger.debug("%s %s", method, url)
        return self._session.request(
            method, url, headers=req_headers, timeout=self.timeout
        )

    def _authenticate(self, response: requests.Response) -> None:
        """Parse a ``WWW-Authenticate`` header and obtain a bearer token.

        Credentials are sent as Basic auth to the realm the registry names, but
        only over https: a plaintext realm gets an anonymous token request. A
        challenge without a Bearer realm (``Basic``, or none) is refused rather
        than defaulted, except for Docker Hub whose realm is known.

        Raises:
            RegistryError: if the registry is not Docker Hub and its challenge
                names no Bearer realm.
        """
        www_auth = response.headers.get("WWW-Authenticate", "")
        params = _parse_www_authenticate(www_auth)

        realm = params.get("realm")
        if realm is None:
            if self.registry not in _DOCKER_HUB_HOSTS:
                raise RegistryError(
                    f"Registry {self.registry} answered 401 without a Bearer realm "
                    f"({www_auth[:80]!r}); regis only supports token authentication."
                )
            realm = _DOCKER_AUTH_URL
        service = params.get("service", _DOCKER_AUTH_SERVICE)
        scope = params.get("scope", f"repository:{self.repository}:pull")

        logger.debug(
            "Authenticating: realm=%s service=%s scope=%s", realm, service, scope
        )

        auth = None
        if self.username and self.password:
            if urlsplit(realm).scheme == "https":
                auth = (self.username, self.password)
            else:
                logger.warning(
                    "Not sending credentials for %s to realm %s: only https realms "
                    "receive Basic auth.",
                    self.registry,
                    realm,
                )

        token_resp = self._session.get(
            realm,
            params={"service": service, "scope": scope},
            auth=auth,
            timeout=self.timeout,
        )
        token_resp.raise_for_status()
        self._token = token_resp.json().get("token")


def _parse_www_authenticate(header: str) -> dict[str, str]:
    """Parse a ``Bearer realm=...,service=...,scope=...`` header into a dict.

    Any other scheme (``Basic`` for instance) yields an empty dict: its
    ``realm`` is a display string, not a token endpoint.
    """
    if not header.lower().startswith("bearer "):
        return {}
    header = header[7:]

    params: dict[str, str] = {}
    for part in header.split(","):
        part = part.strip()
        if "=" not in part:
            continue
        key, value = part.split("=", 1)
        params[key.strip()] = value.strip().strip('"')
    return params
