"""The upstream of a mirrored image: --meta, then knock's lineage attestation (#991)."""

from __future__ import annotations

from unittest.mock import patch

import pytest
import responses

from regis.core.application.analyze_image import AnalyzeImage
from regis.core.domain.analyzers.freshness import FreshnessAnalyzer
from regis.core.domain.analyzers.popularity import PopularityAnalyzer
from regis.core.domain.analyzers.versioning import VersioningAnalyzer
from regis.core.domain.context import AnalysisContext
from regis.core.domain.errors import RegistryError, ToolError
from regis.core.domain.upstream import (
    DEPENDENCY_PREDICATE_TYPE,
    KNOCK_TRANSFORM_BUILD_TYPE,
    PROVENANCE_PREDICATE_TYPE,
    Upstream,
    UpstreamLookup,
    parse_upstream,
    resolve_upstream,
)
from regis.core.model.image_reference import ImageReference
from tests.fakes import (
    FakeImageInspector,
    FakePresentationRenderer,
    FakeReportSink,
    FakeToolRunner,
)

MIRROR = ImageReference(registry="harbor.example", repository="hub/redis", tag="7.2")


def _copy(source: object, created: object = None, source_digest: object = None) -> dict:
    """A knock dependency ingestion statement (a copy) naming *source* as upstream."""
    upstream: dict = {"version": "7.2"}
    if isinstance(source, str):
        registry, _, name = source.partition("/")
        upstream.update(registry=f"oci://{registry}", name=name)
    else:
        upstream.update(registry=source, name="x")
    if source_digest is not None:
        algo, _, hexa = str(source_digest).partition(":")
        upstream["digest"] = {algo: hexa}
    predicate: dict = {"upstream": upstream}
    if created is not None:
        predicate["ingestion"] = {"timestamp": created, "path": "oci://h/x:1"}
    return {"predicateType": DEPENDENCY_PREDICATE_TYPE, "predicate": predicate}


def _provenance(
    source: str,
    digest: dict | None = None,
    started: str | None = None,
    build_type: str = KNOCK_TRANSFORM_BUILD_TYPE,
    name: str = "source",
) -> dict:
    run: dict = {"builder": {"id": "https://knock.example/builders/main"}}
    if started is not None:
        run["metadata"] = {"startedOn": started}
    return {
        "predicateType": PROVENANCE_PREDICATE_TYPE,
        "predicate": {
            "buildDefinition": {
                "buildType": build_type,
                "externalParameters": {"policy": "p"},
                "resolvedDependencies": [
                    {"uri": "oci://ghcr.io/o/base", "name": "base"},
                    {"uri": source, "digest": digest or {}, "name": name},
                ],
            },
            "runDetails": run,
        },
    }


@pytest.mark.parametrize(
    ("reference", "registry", "repository"),
    [
        ("docker.io/library/redis", "docker.io", "library/redis"),
        ("redis", "docker.io", "library/redis"),
        ("redis:7.2", "docker.io", "library/redis"),
        ("bitnami/redis@sha256:abc", "docker.io", "bitnami/redis"),
        ("index.docker.io/nginx", "docker.io", "library/nginx"),
        ("ghcr.io/o/r:1", "ghcr.io", "o/r"),
        ("localhost:5000/team/app", "localhost:5000", "team/app"),
        ("localhost/app", "localhost", "app"),
    ],
)
def test_parse_upstream(reference: str, registry: str, repository: str) -> None:
    assert parse_upstream(reference) == ImageReference(
        registry=registry, repository=repository, tag="latest"
    )


@pytest.mark.parametrize("reference", ["", "Docker.io/UPPER", "ghcr.io/o/../r", "a b"])
def test_parse_upstream_refuses_a_malformed_reference(reference: str) -> None:
    assert parse_upstream(reference) is None


class _Recorder(FakeToolRunner):
    """Answer each predicate type with the statements of that type."""

    def __init__(self, statements: list[dict], gaps: list[str] | None = None) -> None:
        super().__init__()
        self.statements = statements
        self.gaps = gaps or []
        self.seen: list[tuple[ImageReference, str]] = []

    def verified_attestations(self, image, predicate_type):
        self.seen.append((image, predicate_type))
        mine = [
            s
            for s in self.statements
            if s.get("predicateType", predicate_type) == predicate_type
        ]
        gaps = self.gaps if predicate_type == DEPENDENCY_PREDICATE_TYPE else []
        return mine, list(gaps)


def test_meta_wins_and_verifies_nothing() -> None:
    tools = _Recorder([_copy("docker.io/library/valkey")])
    found = resolve_upstream(
        MIRROR, FakeImageInspector(), tools, {"upstream": "docker.io/library/redis"}
    )
    assert found.reference == "docker.io/library/redis"
    assert found.source == "meta"
    assert tools.seen == []
    assert found.fields() == {
        "upstream": "docker.io/library/redis",
        "upstream_source": "meta",
    }


def test_the_attestation_on_the_digest_gives_source_and_digest() -> None:
    tools = _Recorder(
        [
            _copy(
                "docker.io/library/valkey",
                created="2026-12-01T00:00:00Z",
                source_digest="sha256:old",
            ),
            _copy(
                "docker.io/library/redis",
                created="2026-12-18T10:00:00+00:00",
                source_digest="sha256:up",
            ),
            {"predicate": "not a mapping"},
        ],
        gaps=["key abc: expired"],
    )
    found = resolve_upstream(
        MIRROR, FakeImageInspector(digest="sha256:copy"), tools, {}
    )
    target = ImageReference(
        registry="harbor.example", repository="hub/redis", tag="sha256:copy"
    )
    assert tools.seen == [
        (target, PROVENANCE_PREDICATE_TYPE),
        (target, DEPENDENCY_PREDICATE_TYPE),
    ]
    assert found.fields() == {
        "upstream": "docker.io/library/redis",
        "upstream_source": "attestation",
        "upstream_digest": "sha256:up",
        "upstream_gaps": ["lineage attestation verification failed: key abc: expired"],
    }
    assert found.on_docker_hub


def test_undated_or_garbled_created_counts_as_oldest() -> None:
    tools = _Recorder(
        [
            _copy("docker.io/library/redis", created="2026-12-18T10:00:00"),
            _copy("docker.io/library/a", created="yesterday"),
            _copy("docker.io/library/b"),
        ]
    )
    digest_ref = ImageReference(registry="r.example", repository="x", tag="sha256:d")
    found = resolve_upstream(digest_ref, FakeImageInspector(digest=None), tools, {})
    assert found.reference == "docker.io/library/redis"
    assert found.digest is None
    # A digest reference is verified as is, without a lookup.
    assert tools.seen[0][0] == digest_ref


def test_a_rebuild_provenance_gives_its_source_dependency() -> None:
    tools = _Recorder(
        [
            _provenance(
                "oci://docker.io/library/redis",
                {"sha512": "x", "sha256": "up"},
                "2026-12-18T10:00:00+00:00",
            ),
            _copy("docker.io/library/valkey", created="2026-12-01T00:00:00Z"),
        ]
    )
    found = resolve_upstream(MIRROR, FakeImageInspector(), tools, {})
    assert found.fields() == {
        "upstream": "docker.io/library/redis",
        "upstream_source": "attestation",
        "upstream_digest": "sha256:up",
    }


def test_an_ingestion_statement_without_upstream_is_a_gap() -> None:
    tools = _Recorder([{"predicateType": DEPENDENCY_PREDICATE_TYPE, "predicate": {}}])
    assert resolve_upstream(MIRROR, FakeImageInspector(), tools, {}).gaps == (
        "lineage attestation has no usable source: None",
    )


def test_another_builders_provenance_names_no_upstream() -> None:
    tools = _Recorder(
        [_provenance("oci://docker.io/library/redis", build_type="https://other/v1")]
    )
    assert resolve_upstream(MIRROR, FakeImageInspector(), tools, {}) == Upstream()


def test_a_knock_provenance_without_source_dependency_is_a_gap() -> None:
    tools = _Recorder([_provenance("oci://docker.io/library/redis", name="base")])
    assert resolve_upstream(MIRROR, FakeImageInspector(), tools, {}).gaps == (
        "lineage attestation has no usable source: None",
    )


def test_a_provenance_with_a_digest_of_another_algorithm_or_none() -> None:
    other = _Recorder([_provenance("docker.io/library/redis", {"sha512": "x"})])
    assert resolve_upstream(MIRROR, FakeImageInspector(), other, {}).digest == (
        "sha512:x"
    )
    bad = _provenance("docker.io/library/redis")
    bad["predicate"]["buildDefinition"]["resolvedDependencies"][1]["digest"] = "x"
    bad["predicate"]["runDetails"] = "garbled"
    found = resolve_upstream(MIRROR, FakeImageInspector(), _Recorder([bad]), {})
    assert found.reference == "docker.io/library/redis"
    assert found.digest is None


def test_no_attestation_means_no_upstream() -> None:
    found = resolve_upstream(MIRROR, FakeImageInspector(), FakeToolRunner(), {})
    assert found == Upstream()
    assert found.fields() == {}
    assert found.reference is None
    assert not found.on_docker_hub


def test_failures_are_gaps() -> None:
    class _Failing(FakeImageInspector):
        def get_digest(self, reference):
            raise RegistryError("401")

    assert resolve_upstream(MIRROR, _Failing(), FakeToolRunner(), {}).gaps == (
        "subject digest lookup failed: 401",
    )
    assert resolve_upstream(
        MIRROR, FakeImageInspector(digest=None), FakeToolRunner(), {}
    ).gaps == ("registry returned no digest for the reference",)
    broken = FakeToolRunner(verified_attestations=ToolError("cosign missing"))
    assert resolve_upstream(MIRROR, FakeImageInspector(), broken, {}).gaps == (
        "lineage attestation verification failed: cosign missing",
        "lineage attestation verification failed: cosign missing",
    )
    unusable = _Recorder([_copy(42)])
    assert resolve_upstream(MIRROR, FakeImageInspector(), unusable, {}).gaps == (
        "lineage attestation has no usable source: None",
    )


def test_an_invalid_meta_value_is_set_aside_for_the_attestation() -> None:
    tools = _Recorder([_copy("docker.io/library/redis")])
    found = resolve_upstream(MIRROR, FakeImageInspector(), tools, {"upstream": 7})
    assert found.source == "attestation"
    assert found.gaps == ("--meta upstream is not a repository: 7",)


def test_lookup_resolves_once_and_builds_one_inspector() -> None:
    tools = _Recorder([_copy("docker.io/library/redis")])
    built: list[ImageReference] = []

    def factory(image: ImageReference) -> FakeImageInspector:
        built.append(image)
        return FakeImageInspector(tags=["7.2", "7.4"])

    lookup = UpstreamLookup(MIRROR, FakeImageInspector(), tools, {}, factory)
    first = lookup.upstream_inspector()
    assert lookup.upstream_inspector() is first
    assert lookup.upstream() is lookup.upstream()
    assert len(tools.seen) == 2  # one verification per lineage predicate type
    assert built == [parse_upstream("docker.io/library/redis")]


def test_lookup_without_upstream_or_factory_gives_no_inspector() -> None:
    assert (
        UpstreamLookup(
            MIRROR, FakeImageInspector(), FakeToolRunner()
        ).upstream_inspector()
        is None
    )
    lookup = UpstreamLookup(
        MIRROR, FakeImageInspector(), FakeToolRunner(), {"upstream": "redis"}
    )
    assert lookup.upstream_inspector() is None


def _ctx(
    *,
    mirror: FakeImageInspector | None = None,
    upstream: FakeImageInspector | None = None,
    metadata: dict | None = None,
    tag: str = "7.2",
) -> AnalysisContext:
    image = ImageReference(registry="harbor.example", repository="hub/redis", tag=tag)
    inspector = mirror or FakeImageInspector()
    lookup = UpstreamLookup(
        image,
        inspector,
        FakeToolRunner(),
        metadata or {},
        (lambda _: upstream) if upstream is not None else None,
    )
    return AnalysisContext(image, inspector, FakeToolRunner(), metadata or {}, lookup)


class TestProjectAnalyzers:
    @responses.activate
    def test_popularity_asks_docker_hub_about_the_upstream(self) -> None:
        responses.add(
            responses.GET,
            "https://hub.docker.com/v2/repositories/library/redis",
            json={"pull_count": 10, "star_count": 2},
        )
        report = PopularityAnalyzer().analyze(
            _ctx(metadata={"upstream": "docker.io/library/redis"})
        )
        assert report["repository"] == "library/redis"
        assert report["is_official"] is True
        assert report["upstream"] == "docker.io/library/redis"
        assert report["upstream_source"] == "meta"
        PopularityAnalyzer().validate(report)

    @responses.activate
    def test_popularity_failures_still_say_which_upstream(self) -> None:
        responses.add(
            responses.GET,
            "https://hub.docker.com/v2/repositories/bitnami/redis",
            status=404,
        )
        report = PopularityAnalyzer().analyze(
            _ctx(metadata={"upstream": "bitnami/redis"})
        )
        assert report["available"] is False
        assert report["upstream"] == "docker.io/bitnami/redis"
        responses.replace(
            responses.GET,
            "https://hub.docker.com/v2/repositories/bitnami/redis",
            body=ConnectionError("down"),
        )
        report = PopularityAnalyzer().analyze(
            _ctx(metadata={"upstream": "bitnami/redis"})
        )
        assert report["available"] is False
        assert report["upstream_source"] == "meta"

    def test_popularity_does_not_ask_docker_hub_about_another_registry(self) -> None:
        with patch("regis.core.domain.analyzers.popularity.requests.get") as get:
            report = PopularityAnalyzer().analyze(
                _ctx(metadata={"upstream": "ghcr.io/o/app"})
            )
        get.assert_not_called()
        assert report["available"] is False
        assert report["repository"] == "o/app"
        assert report["upstream"] == "ghcr.io/o/app"
        PopularityAnalyzer().validate(report)

    def test_freshness_compares_with_the_upstream_latest(self) -> None:
        mirror = FakeImageInspector(
            manifest={"mediaType": "single", "config": {"digest": "sha256:c"}},
            blob={"created": "2026-11-01T00:00:00Z"},
        )
        upstream = FakeImageInspector(
            manifest={"mediaType": "single", "config": {"digest": "sha256:u"}},
            blob={"created": "2026-12-01T00:00:00Z"},
        )
        report = FreshnessAnalyzer().analyze(
            _ctx(
                mirror=mirror,
                upstream=upstream,
                metadata={"upstream": "redis"},
                tag="latest",
            )
        )
        # The mirror's own `latest` is 30 days behind what upstream released.
        assert report["latest_created"] == "2026-12-01T00:00:00Z"
        assert report["behind_latest_days"] == 30
        assert report["is_latest"] is False
        assert report["upstream"] == "docker.io/library/redis"
        FreshnessAnalyzer().validate(report)

    def test_freshness_says_when_the_upstream_latest_is_unreadable(self) -> None:
        # Docker Hub answers 429 past its anonymous quota (seen on a real run).
        mirror = FakeImageInspector(
            manifest={"mediaType": "single", "config": {"digest": "sha256:c"}},
            blob={"created": "2026-11-01T00:00:00Z"},
        )

        class RateLimited(FakeImageInspector):
            def get_manifest(self, reference: str) -> dict:
                raise RegistryError("rate limit exceeded [http 429]")

        report = FreshnessAnalyzer().analyze(
            _ctx(mirror=mirror, upstream=RateLimited(), metadata={"upstream": "redis"})
        )
        assert report["latest_created"] is None
        assert report["behind_latest_days"] is None
        assert report["upstream_gaps"] == [
            "upstream latest unreadable: rate limit exceeded [http 429]"
        ]
        FreshnessAnalyzer().validate(report)

    def test_versioning_lists_upstream_tags(self) -> None:
        mirror = FakeImageInspector(tags=["7.2"])
        upstream = FakeImageInspector(tags=["7", "7.2", "7.2.4", "7.4.1", "alpine"])
        report = VersioningAnalyzer().analyze(
            _ctx(mirror=mirror, upstream=upstream, metadata={"upstream": "redis"})
        )
        assert report["total_tags"] == 5
        assert report["repository"] == "hub/redis"
        assert report["upstream_source"] == "meta"
        VersioningAnalyzer().validate(report)

    def test_without_upstream_the_mirror_is_read(self) -> None:
        mirror = FakeImageInspector(tags=["7.2", "latest"])
        report = VersioningAnalyzer().analyze(_ctx(mirror=mirror))
        assert report["total_tags"] == 2
        assert "upstream" not in report


def test_analyze_image_shares_one_lookup_and_uses_the_upstream_factory() -> None:
    upstream_built: list[ImageReference] = []

    def upstream_factory(image: ImageReference) -> FakeImageInspector:
        upstream_built.append(image)
        return FakeImageInspector(tags=["1", "2"])

    use_case = AnalyzeImage(
        tools=FakeToolRunner(),
        inspector_factory=lambda image: FakeImageInspector(tags=["1"]),
        sink=FakeReportSink(),
        presentation=FakePresentationRenderer(),
        upstream_inspector_factory=upstream_factory,
    )
    meta = {"upstream": "docker.io/library/redis"}
    reports = use_case.run(MIRROR, {"versioning": VersioningAnalyzer}, metadata=meta)
    assert reports["versioning"]["total_tags"] == 2
    one = use_case.run_one(MIRROR, VersioningAnalyzer, metadata=meta)
    assert one["total_tags"] == 2
    assert len(upstream_built) == 2
