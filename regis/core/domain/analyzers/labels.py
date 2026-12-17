"""Read an image's config labels, for analyzers that take a declaration from the producer."""

from __future__ import annotations

import logging

from regis.core.ports.image_inspector import ImageInspector

logger = logging.getLogger(__name__)

#: Prefix of the labels through which a producer declares an analyzer's inputs:
#: ``io.regis.<analyzer>.<field>``, the same fields as ``--meta analyzers.<analyzer>.<field>``.
LABEL_PREFIX = "io.regis."


def image_labels(inspector: ImageInspector, reference: str) -> dict[str, str]:
    """Return the config labels of *reference*, the first platform of an index.

    Empty when the image has none or cannot be read: a missing label is never an error.
    """
    try:
        manifest = inspector.get_manifest(reference)
        media_type = manifest.get("mediaType", "")
        if "list" in media_type or "index" in media_type:
            entries = manifest.get("manifests", [])
            if not entries:
                return {}
            manifest = inspector.get_manifest(entries[0]["digest"])
        config_digest = manifest.get("config", {}).get("digest")
        if not config_digest:
            return {}
        config = inspector.get_blob(config_digest)
        labels = config.get("config", {}).get("Labels") or {}
        return {str(k): str(v) for k, v in labels.items()}
    except Exception:
        logger.debug("Could not read the labels of %s", reference, exc_info=True)
        return {}


def analyzer_labels(labels: dict[str, str], analyzer: str) -> dict[str, str]:
    """Return the fields an image declares for *analyzer* through ``io.regis.<analyzer>.*``."""
    prefix = f"{LABEL_PREFIX}{analyzer}."
    return {
        key.removeprefix(prefix): value.strip()
        for key, value in labels.items()
        if key.startswith(prefix) and value.strip()
    }
