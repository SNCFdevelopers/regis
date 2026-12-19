"""Packing a playbook bundle, and extracting an untrusted layer within bounds."""

from __future__ import annotations

import gzip
import io
import shutil
import tarfile
from importlib import resources
from pathlib import Path

import pytest

from regis.adapters.driven.playbook import bundle
from regis.adapters.driven.playbook.bundle import BundleError


def _default(tmp_path: Path) -> Path:
    target = tmp_path / "src"
    shutil.copytree(str(resources.files("regis") / "playbooks" / "default"), target)
    return target


def _layer(*members: tuple[tarfile.TarInfo, bytes | None]) -> bytes:
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w") as tar:
        for info, data in members:
            if data is not None:
                info.size = len(data)
            tar.addfile(info, io.BytesIO(data) if data is not None else None)
    return gzip.compress(raw.getvalue())


def _file(name: str, data: bytes = b"x") -> tuple[tarfile.TarInfo, bytes]:
    return tarfile.TarInfo(name), data


def test_pack_then_extract_round_trips(tmp_path):
    src = _default(tmp_path)
    (src / "templates" / "t").mkdir(parents=True)
    (src / "templates" / "t" / "a.md").write_text("hello")
    (src / "README.md").write_text("not packed")
    out = tmp_path / "out"
    out.mkdir()
    bundle.extract(bundle.pack(src), out)
    assert (out / "playbook.yaml").read_bytes() == (src / "playbook.yaml").read_bytes()
    assert (out / "templates" / "t" / "a.md").read_text() == "hello"
    assert not (out / "README.md").exists()


def test_pack_is_reproducible(tmp_path):
    src = _default(tmp_path)
    first = bundle.pack(src)
    (src / "playbook.yaml").touch()  # a new mtime changes nothing
    assert bundle.pack(src) == first


def test_pack_refuses_a_link(tmp_path):
    src = _default(tmp_path)
    (src / "templates").mkdir()
    (src / "templates" / "l").symlink_to("/etc/passwd")
    with pytest.raises(BundleError, match="link"):
        bundle.pack(src)


def test_pack_needs_a_playbook(tmp_path):
    (tmp_path / "meta.schema.json").write_text("{}")
    with pytest.raises(BundleError, match="no playbook"):
        bundle.pack(tmp_path)


def test_pack_refuses_a_bundle_too_large(tmp_path, monkeypatch):
    src = _default(tmp_path)
    monkeypatch.setattr(bundle, "MAX_LAYER_BYTES", 10)
    with pytest.raises(BundleError, match="at most 10"):
        bundle.pack(src)


@pytest.mark.parametrize(
    "name",
    ["../evil", "/etc/passwd", "bin/sh", "playbook.yml", "templates/../../x"],
)
def test_extract_refuses_a_path_not_allowed(tmp_path, name):
    with pytest.raises(BundleError, match="not allowed"):
        bundle.extract(_layer(_file(name)), tmp_path)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("kind", [tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.FIFOTYPE])
def test_extract_refuses_links_and_devices(tmp_path, kind):
    info = tarfile.TarInfo("templates/x")
    info.type = kind
    info.linkname = "/etc/passwd"
    with pytest.raises(BundleError, match="not a regular file"):
        bundle.extract(_layer((info, None)), tmp_path)


def test_extract_refuses_a_path_leaving_through_a_link(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    dest = tmp_path / "dest"
    dest.mkdir()
    (dest / "templates").symlink_to(outside)
    with pytest.raises(BundleError, match="leaving"):
        bundle.extract(_layer(_file("templates/x")), dest)
    assert list(outside.iterdir()) == []


def test_extract_refuses_too_many_bytes(tmp_path, monkeypatch):
    monkeypatch.setattr(bundle, "MAX_EXTRACTED_BYTES", 5)
    with pytest.raises(BundleError, match="more than 5 bytes"):
        bundle.extract(_layer(_file("playbook.yaml", b"123456")), tmp_path)


def test_extract_refuses_too_many_entries(tmp_path, monkeypatch):
    monkeypatch.setattr(bundle, "MAX_ENTRIES", 1)
    layer = _layer(_file("templates/a"), _file("templates/b"))
    with pytest.raises(BundleError, match="more than 1 entries"):
        bundle.extract(layer, tmp_path)


def test_extract_refuses_a_large_layer(tmp_path, monkeypatch):
    monkeypatch.setattr(bundle, "MAX_LAYER_BYTES", 3)
    with pytest.raises(BundleError, match="at most 3"):
        bundle.extract(b"abcd", tmp_path)


def test_extract_refuses_what_is_not_a_tar_gzip(tmp_path):
    with pytest.raises(BundleError, match="not a tar"):
        bundle.extract(b"plain text", tmp_path)


def test_extract_refuses_a_truncated_layer(tmp_path):
    layer = _layer(_file("playbook.yaml", b"a" * 4096))
    with pytest.raises(BundleError):
        bundle.extract(gzip.compress(gzip.decompress(layer)[:700]), tmp_path)


def test_extract_skips_the_root_entry(tmp_path):
    root = tarfile.TarInfo("./")
    root.type = tarfile.DIRTYPE
    bundle.extract(_layer((root, None), _file("./playbook.yaml", b"k: v")), tmp_path)
    assert (tmp_path / "playbook.yaml").read_text() == "k: v"
