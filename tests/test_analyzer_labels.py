"""Tests for reading image labels and the io.regis.<analyzer>.* declarations."""

from regis.core.domain.analyzers.labels import analyzer_labels, image_labels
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
