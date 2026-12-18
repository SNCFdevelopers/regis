"""Read what an image declares for analyzers: manifest annotations and config labels.

Both are the producer's word (ADR local/0023): a producer can write manifest
annotations, and a copy by digest keeps them. The operator declares through
``--meta`` or a signed attestation (:mod:`regis.core.domain.declarations`). An
analyzer still keeps annotations and labels apart and reports which one it used.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from regis.core.ports.image_inspector import ImageInspector

logger = logging.getLogger(__name__)

#: Prefix of the keys through which an image declares an analyzer's inputs:
#: ``io.regis.<analyzer>.<field>``, the same fields as ``--meta analyzers.<analyzer>.<field>``.
LABEL_PREFIX = "io.regis."


@dataclass(frozen=True)
class ImageDeclarations:
    """The annotations (index, then platform manifest) and config labels of an image."""

    annotations: dict[str, str] = field(default_factory=dict)
    labels: dict[str, str] = field(default_factory=dict)


def _strings(mapping: Any) -> dict[str, str]:
    if not isinstance(mapping, dict):
        return {}
    return {str(k): str(v) for k, v in mapping.items()}


def image_declarations(inspector: ImageInspector, reference: str) -> ImageDeclarations:
    """Return the annotations and labels of *reference*, the first platform of an index.

    Annotations of the platform manifest override those of the index. Empty when the
    image declares nothing or cannot be read: a missing declaration is never an error.
    """
    annotations: dict[str, str] = {}
    try:
        manifest = inspector.get_manifest(reference)
        media_type = manifest.get("mediaType", "")
        if "list" in media_type or "index" in media_type:
            annotations.update(_strings(manifest.get("annotations")))
            entries = manifest.get("manifests", [])
            if not entries:
                return ImageDeclarations(annotations=annotations)
            manifest = inspector.get_manifest(entries[0]["digest"])
        annotations.update(_strings(manifest.get("annotations")))
        config_digest = manifest.get("config", {}).get("digest")
        if not config_digest:
            return ImageDeclarations(annotations=annotations)
        config = inspector.get_blob(config_digest)
        labels = _strings(config.get("config", {}).get("Labels"))
        return ImageDeclarations(annotations=annotations, labels=labels)
    except Exception:
        logger.debug("Could not read the declarations of %s", reference, exc_info=True)
        return ImageDeclarations(annotations=annotations)


def image_labels(inspector: ImageInspector, reference: str) -> dict[str, str]:
    """Return the config labels of *reference*, the first platform of an index."""
    return image_declarations(inspector, reference).labels


def analyzer_labels(labels: dict[str, str], analyzer: str) -> dict[str, str]:
    """Return the fields a key/value map declares for *analyzer* through ``io.regis.<analyzer>.*``.

    Works on labels and on annotations alike.
    """
    prefix = f"{LABEL_PREFIX}{analyzer}."
    return {
        key.removeprefix(prefix): value.strip()
        for key, value in labels.items()
        if key.startswith(prefix) and value.strip()
    }
