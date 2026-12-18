"""Tests for reading image labels and the io.regis.<analyzer>.* declarations."""

from regis.core.domain.analyzers.labels import (
    analyzer_labels,
    image_declarations,
    image_labels,
)
from tests.fakes import FakeImageInspector


def test_labels_of_a_single_manifest():
    inspector = FakeImageInspector(
        manifest={"config": {"digest": "sha256:cfg"}},
        blob={"config": {"Labels": {"a": "1"}}},
    )
    assert image_labels(inspector, "1.0") == {"a": "1"}


def test_labels_of_an_index_come_from_its_first_platform():
    inspector = FakeImageInspector(
        manifests={
            "1.0": {
                "mediaType": "application/vnd.oci.image.index.v1+json",
                "manifests": [{"digest": "sha256:amd64"}],
            },
            "sha256:amd64": {"config": {"digest": "sha256:cfg"}},
        },
        blobs={"sha256:cfg": {"config": {"Labels": {"b": "2"}}}},
    )
    assert image_labels(inspector, "1.0") == {"b": "2"}


def test_no_labels_is_empty():
    empty_index = FakeImageInspector(
        manifest={
            "mediaType": "application/vnd.oci.image.index.v1+json",
            "manifests": [],
        }
    )
    assert image_labels(empty_index, "1.0") == {}
    assert image_labels(FakeImageInspector(manifest={}), "1.0") == {}
    no_labels = FakeImageInspector(
        manifest={"config": {"digest": "sha256:cfg"}}, blob={"config": {}}
    )
    assert image_labels(no_labels, "1.0") == {}


def test_an_unreadable_image_is_empty():
    class _Failing(FakeImageInspector):
        def get_manifest(self, reference):
            raise RuntimeError("registry down")

    assert image_labels(_Failing(), "1.0") == {}


def test_analyzer_labels_keep_only_its_namespace():
    labels = {
        "io.regis.endoflife.product": " nodejs ",
        "io.regis.endoflife.version": "  ",
        "io.regis.freshness.x": "1",
        "org.opencontainers.image.source": "https://example.org",
    }
    assert analyzer_labels(labels, "endoflife") == {"product": "nodejs"}


def test_annotations_of_index_and_manifest_apart_from_labels():
    inspector = FakeImageInspector(
        manifests={
            "1.0": {
                "mediaType": "application/vnd.oci.image.index.v1+json",
                "annotations": {"io.regis.endoflife.product": "python", "a": "index"},
                "manifests": [{"digest": "sha256:amd64"}],
            },
            "sha256:amd64": {
                "annotations": {"io.regis.endoflife.product": "nodejs"},
                "config": {"digest": "sha256:cfg"},
            },
        },
        blobs={
            "sha256:cfg": {"config": {"Labels": {"io.regis.endoflife.product": "go"}}}
        },
    )
    declared = image_declarations(inspector, "1.0")
    # The platform manifest overrides the index.
    assert declared.annotations == {
        "io.regis.endoflife.product": "nodejs",
        "a": "index",
    }
    assert declared.labels == {"io.regis.endoflife.product": "go"}


def test_annotations_survive_an_unreadable_config():
    class _NoBlob(FakeImageInspector):
        def get_blob(self, digest):
            raise RuntimeError("blob gone")

    inspector = _NoBlob(
        manifest={"annotations": {"k": "v"}, "config": {"digest": "sha256:cfg"}}
    )
    declared = image_declarations(inspector, "1.0")
    assert declared.annotations == {"k": "v"}
    assert declared.labels == {}


def test_an_empty_index_keeps_its_annotations():
    inspector = FakeImageInspector(
        manifest={
            "mediaType": "application/vnd.oci.image.index.v1+json",
            "annotations": {"k": "v"},
            "manifests": [],
        }
    )
    assert image_declarations(inspector, "1.0").annotations == {"k": "v"}
