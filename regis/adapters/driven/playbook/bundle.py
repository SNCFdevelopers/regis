"""Pack a playbook bundle into one tar+gzip layer, and extract one within bounds.

A bundle is the directory regis already loads: ``playbook.yaml`` (or
``playbook.json``), an optional ``meta.schema.json``, and ``templates/``. A layer
pulled from a registry is untrusted until its signature verified, and even then a
tar is a classic attack surface, so extraction accepts only regular files and
directories, at allowlisted paths, inside the destination, within size limits.

Packing is reproducible: the same directory gives the same bytes, so the same
playbook pushed twice gets the same digest.
"""

from __future__ import annotations

import gzip
import io
import tarfile
from pathlib import Path, PurePosixPath

from regis.core.domain.errors import PlaybookError

#: The most bytes a compressed layer may hold.
MAX_LAYER_BYTES = 5 * 1024 * 1024
#: The most bytes all extracted files may hold together.
MAX_EXTRACTED_BYTES = 20 * 1024 * 1024
#: The most entries (files and directories) a bundle may hold.
MAX_ENTRIES = 1000

#: Files a bundle may carry at its root.
ROOT_FILES = frozenset({"playbook.yaml", "playbook.json", "meta.schema.json"})
#: The directory a bundle may carry, with anything below it.
TEMPLATES_DIR = "templates"


class BundleError(PlaybookError):
    """Raised when a directory cannot be packed or a layer cannot be extracted."""


def allowed(name: str) -> bool:
    """Say whether *name*, a path relative to the bundle root, may be in a bundle."""
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        return False
    if len(path.parts) == 1:
        return path.name in ROOT_FILES or path.name == TEMPLATES_DIR
    return path.parts[0] == TEMPLATES_DIR


def pack(directory: Path) -> bytes:
    """Return the tar+gzip layer of the bundle in *directory*.

    Only allowlisted paths are packed; links are refused, since extraction would
    refuse them. Entries are sorted, owned by 0:0, dated 0, so packing is
    reproducible.

    Raises:
        BundleError: when the directory holds a link, or the layer is too large.
    """
    names: list[str] = []
    for path in sorted(directory.rglob("*")):
        name = path.relative_to(directory).as_posix()
        if not allowed(name):
            continue
        if path.is_symlink():
            raise BundleError(
                f"refusing to pack link '{name}': a bundle holds files only"
            )
        names.append(name)
    if not any(n in ROOT_FILES - {"meta.schema.json"} for n in names):
        raise BundleError(f"'{directory}' holds no playbook.yaml or playbook.json")

    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for name in names:
            path = directory / name
            info = tarfile.TarInfo(name)
            info.mtime = 0
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            if path.is_dir():
                info.type = tarfile.DIRTYPE
                info.mode = 0o755
                tar.addfile(info)
                continue
            data = path.read_bytes()
            info.size = len(data)
            info.mode = 0o644
            tar.addfile(info, io.BytesIO(data))
    layer = gzip.compress(raw.getvalue(), mtime=0)
    if len(layer) > MAX_LAYER_BYTES:
        raise BundleError(
            f"the bundle packs into {len(layer)} bytes; a playbook layer holds at most "
            f"{MAX_LAYER_BYTES}"
        )
    return layer


def extract(layer: bytes, destination: Path) -> None:
    """Extract the tar+gzip *layer* into *destination*, an empty directory.

    Raises:
        BundleError: when the layer is too large, is not a tar+gzip, or holds an
            entry that is not a regular file or a directory, a path outside the
            allowlist, or more bytes or entries than allowed.
    """
    if len(layer) > MAX_LAYER_BYTES:
        raise BundleError(
            f"the playbook layer holds {len(layer)} bytes; at most {MAX_LAYER_BYTES}"
        )
    try:
        tar = tarfile.open(fileobj=io.BytesIO(layer), mode="r:gz")
    except (tarfile.TarError, OSError, EOFError) as exc:
        raise BundleError(f"the playbook layer is not a tar+gzip: {exc}") from exc

    root = destination.resolve()
    total = 0
    count = 0
    with tar:
        try:
            # Read member by member: gzip can expand far beyond MAX_LAYER_BYTES, so
            # sizes are counted from the headers before anything is written.
            for member in tar:
                count += 1
                if count > MAX_ENTRIES:
                    raise BundleError(
                        f"the playbook layer holds more than {MAX_ENTRIES} entries"
                    )
                name = member.name.removeprefix("./").rstrip("/")
                if not name or name == ".":
                    continue
                if not allowed(name):
                    raise BundleError(
                        f"the playbook layer holds a path not allowed: '{member.name}'"
                    )
                target = (root / name).resolve()
                if target != root and root not in target.parents:
                    raise BundleError(
                        f"the playbook layer holds a path leaving the bundle: '{member.name}'"
                    )
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                if not member.isreg():
                    raise BundleError(
                        f"the playbook layer holds '{member.name}', which is not a regular "
                        f"file: links and devices are refused"
                    )
                total += member.size
                if total > MAX_EXTRACTED_BYTES:
                    raise BundleError(
                        f"the playbook layer extracts to more than {MAX_EXTRACTED_BYTES} bytes"
                    )
                source = tar.extractfile(member)
                if source is None:  # pragma: no cover - isreg() guarantees a file
                    raise BundleError(
                        f"cannot read '{member.name}' from the playbook layer"
                    )
                data = source.read(member.size + 1)
                if len(data) != member.size:
                    raise BundleError(
                        f"'{member.name}' does not hold the size its header says"
                    )
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        except (tarfile.TarError, OSError, EOFError) as exc:
            raise BundleError(f"the playbook layer cannot be read: {exc}") from exc
