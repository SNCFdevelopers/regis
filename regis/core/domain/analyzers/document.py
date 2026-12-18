"""Document analyzer — reads named facts from external JSON documents (#911).

Sources come from the files given with ``--source``, never from a playbook: a
playbook can be fetched over https and must not choose which host gets a token.
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote, urlsplit, urlunsplit

import jsonschema

from regis.core.domain.analyzers.base import AnalyzerError, BaseAnalyzer
from regis.core.domain.context import AnalysisContext
from regis.core.ports.document_fetcher import DocumentFetcher

_VAR = re.compile(r"\$\{metadata\.([A-Za-z0-9_.-]+)\}")

SOURCES_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["sources"],
    "additionalProperties": False,
    "properties": {
        "sources": {
            "type": "object",
            "additionalProperties": {
                "type": "object",
                "required": ["url", "facts"],
                "additionalProperties": False,
                "properties": {
                    "url": {"type": "string", "pattern": "^https?://"},
                    "auth": {
                        "type": "object",
                        "required": ["header", "env"],
                        "additionalProperties": False,
                        "properties": {
                            "header": {"type": "string"},
                            "scheme": {"type": "string"},
                            "env": {"type": "string"},
                        },
                    },
                    "items": {"type": "string"},
                    "select": {
                        "type": "object",
                        "additionalProperties": {"type": "string"},
                    },
                    "facts": {
                        "type": "object",
                        "minProperties": 1,
                        "additionalProperties": {"type": "string"},
                    },
                    "secret_query": {"type": "boolean"},
                    "timeout": {"type": "number", "exclusiveMinimum": 0},
                },
                # A token is never sent in clear: a source with ``auth`` is https.
                "if": {"required": ["auth"]},
                "then": {"properties": {"url": {"pattern": "^https://"}}},
            },
        }
    },
}


def validate_sources(config: Any) -> dict[str, dict[str, Any]]:
    """Validate a parsed sources file; return its ``sources`` mapping."""
    try:
        jsonschema.validate(config, SOURCES_SCHEMA)
    except jsonschema.ValidationError as exc:
        where = ".".join(str(p) for p in exc.absolute_path) or "root"
        raise AnalyzerError(f"invalid sources file at {where}: {exc.message}") from exc
    return config["sources"]


def read_path(obj: Any, path: str) -> Any:
    """Read a dotted path (``fields.Verdict``, ``value.0.id``); ``None`` when absent."""
    for part in path.split("."):
        if isinstance(obj, dict):
            obj = obj.get(part)
        elif isinstance(obj, list) and part.isdigit() and int(part) < len(obj):
            obj = obj[int(part)]
        else:
            return None
    return obj


def _expand(template: str, metadata: dict[str, Any], *, encode: bool) -> str:
    def sub(m: re.Match[str]) -> str:
        value = read_path(metadata, m.group(1))
        if value is None:
            raise AnalyzerError(f"--meta {m.group(1)} is required by the source")
        return quote(str(value), safe="") if encode else str(value)

    return _VAR.sub(sub, template)


def expand_url(template: str, metadata: dict[str, Any]) -> str:
    """Fill ``${metadata.*}`` in the path and query, URL-encoded.

    A variable in the scheme or host is refused, so a ``--meta`` value can never
    send the token to another host.
    """
    head = urlsplit(template)
    if "${" in head.scheme or "${" in head.netloc:
        raise AnalyzerError("a source URL cannot take a variable in its host")
    return _expand(template, metadata, encode=True)


class DocumentAnalyzer(BaseAnalyzer):
    """Read named facts from external JSON documents declared with ``--source``."""

    name = "document"
    schema_file = "analyzer/document.schema.json"

    def __init__(
        self,
        sources: dict[str, dict[str, Any]] | None = None,
        metadata: dict[str, Any] | None = None,
        fetcher: DocumentFetcher | None = None,
    ) -> None:
        self._sources = sources or {}
        self._metadata = metadata or {}
        self._fetcher = fetcher

    @classmethod
    def default_criteria(cls) -> list[dict[str, Any]]:
        base = "results.document.sources.${criterion.params.source}"
        status = {
            "var": {
                "cat": [
                    "results.document.sources.",
                    {"var": "criterion.params.source"},
                    ".status",
                ]
            }
        }
        fact = {
            "var": {
                "cat": [
                    "results.document.sources.",
                    {"var": "criterion.params.source"},
                    ".facts.",
                    {"var": "criterion.params.fact"},
                ]
            }
        }
        return [
            {
                "slug": "document-found",
                "description": "The source returned exactly one document.",
                "level": "critical",
                "tags": ["compliance"],
                "params": {"source": ""},
                "condition": {"==": [status, "found"]},
                "messages": {
                    "pass": "Source ${criterion.params.source} has its document.",  # nosec B105
                    "fail": f"Source ${{criterion.params.source}}: status is ${{{base}.status}}, expected found.",
                },
            },
            {
                "slug": "fact-in-set",
                "description": "A fact read from a source is one of the allowed values.",
                "level": "critical",
                "tags": ["compliance"],
                "params": {"source": "", "fact": "", "values": []},
                "condition": {"in": [fact, {"var": "criterion.params.values"}]},
                "messages": {
                    "pass": "${criterion.params.fact} from ${criterion.params.source} is allowed.",  # nosec B105
                    "fail": f"${{criterion.params.fact}} from ${{criterion.params.source}} is ${{{base}.facts.${{criterion.params.fact}}}}, expected one of ${{criterion.params.values}}.",
                },
            },
            {
                "slug": "fact-not-before",
                "description": "A date fact read from a source is at least margin_days away.",
                "level": "critical",
                "tags": ["compliance"],
                "params": {"source": "", "fact": "", "margin_days": 0},
                "condition": {
                    ">=": [
                        {"days_until": [fact]},
                        {"var": "criterion.params.margin_days"},
                    ]
                },
                "messages": {
                    "pass": "${criterion.params.fact} from ${criterion.params.source} is at least ${criterion.params.margin_days} days away.",  # nosec B105
                    "fail": f"${{criterion.params.fact}} from ${{criterion.params.source}} is ${{{base}.facts.${{criterion.params.fact}}}}, less than ${{criterion.params.margin_days}} days away or not a date.",
                },
            },
        ]

    def analyze(self, ctx: AnalysisContext | None = None) -> dict[str, Any]:
        """Read every source; raise ``AnalyzerError`` when one cannot be read."""
        if not self._sources or self._fetcher is None:
            raise AnalyzerError("the document analyzer needs --source")
        return {
            "analyzer": self.name,
            "sources": {n: self._read(s) for n, s in self._sources.items()},
        }

    def _read(self, source: dict[str, Any]) -> dict[str, Any]:
        url = expand_url(source["url"], self._metadata)
        headers = {"Accept": "application/json"}
        auth = source.get("auth")
        if auth:
            secret = os.environ.get(auth["env"])
            if not secret:
                raise AnalyzerError(f"environment variable {auth['env']} is not set")
            scheme = auth.get("scheme")
            headers[auth["header"]] = f"{scheme} {secret}" if scheme else secret
        assert self._fetcher is not None  # checked in analyze()
        doc = self._fetcher.fetch(
            url, headers=headers, timeout=source.get("timeout", 30)
        )

        candidates = [doc.body]
        if "items" in source:
            candidates = read_path(doc.body, source["items"])
            if not isinstance(candidates, list):
                raise AnalyzerError(
                    f"'{source['items']}' is not a list in the document"
                )
        for path, expected in (source.get("select") or {}).items():
            want = _expand(expected, self._metadata, encode=False)
            candidates = [c for c in candidates if str(read_path(c, path)) == want]

        status = {0: "missing", 1: "found"}.get(len(candidates), "ambiguous")
        facts: dict[str, Any] = {}
        if status == "found":
            for name, path in source["facts"].items():
                value = read_path(candidates[0], path)
                if value is not None:
                    facts[name] = value

        shown = urlsplit(url)
        if source.get("secret_query"):
            shown = shown._replace(query="")
        read = {
            "url": urlunsplit(shown),
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }
        if doc.etag:
            read["etag"] = doc.etag
        if doc.last_modified:
            read["last_modified"] = doc.last_modified
        return {
            "status": status,
            "candidates": len(candidates),
            "facts": facts,
            "read": read,
        }
