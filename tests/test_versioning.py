import time

import pytest

from regis.core.domain.analyzers.base import AnalyzerError
from regis.core.domain.analyzers.versioning import (
    _PRERELEASE_RE,
    VersioningAnalyzer,
    _classify_tag,
)
from tests.fakes import FakeImageInspector, make_ctx

# ---------------------------------------------------------------------------
# Tag classification unit tests
# ---------------------------------------------------------------------------


class TestClassifyTag:
    """Test individual tag classification."""

    @pytest.mark.parametrize(
        "tag,expected",
        [
            ("1.0.0", "semver"),
            ("v1.0.0", "semver"),
            ("2.4.1", "semver"),
            ("0.1.0", "semver"),
        ],
    )
    def test_semver(self, tag, expected):
        assert _classify_tag(tag) == expected

    @pytest.mark.parametrize(
        "tag,expected",
        [
            ("1.0.0-alpha", "semver-prerelease"),
            ("v2.0.0-rc.1", "semver-prerelease"),
            ("1.0.0-beta.2", "semver-prerelease"),
        ],
    )
    def test_semver_prerelease(self, tag, expected):
        assert _classify_tag(tag) == expected

    @pytest.mark.parametrize(
        "tag,expected",
        [
            ("1.88.0-alpine", "semver-variant"),
            ("1.88.0-slim-bookworm", "semver-variant"),
            ("v2.0.0-bullseye", "semver-variant"),
            ("1.91.0-alpine3.21", "semver-variant"),
            ("1.0.0-slim", "semver-variant"),
            ("1.0.0-slim-trixie", "semver-variant"),
        ],
    )
    def test_semver_variant(self, tag, expected):
        assert _classify_tag(tag) == expected

    @pytest.mark.parametrize(
        "tag,expected",
        [
            ("2024.01", "calver"),
            ("2024.12.25", "calver"),
            ("v2024.06", "calver"),
        ],
    )
    def test_calver(self, tag, expected):
        assert _classify_tag(tag) == expected

    @pytest.mark.parametrize(
        "tag,expected",
        [
            ("1", "numeric"),
            ("1.2", "numeric"),
            ("v8", "numeric"),
            ("1.27.4.1", "numeric"),
        ],
    )
    def test_numeric(self, tag, expected):
        assert _classify_tag(tag) == expected

    @pytest.mark.parametrize(
        "tag,expected",
        [
            ("abc1234", "hash"),
            ("deadbeef", "hash"),
            ("a1b2c3d4e5f6", "hash"),
        ],
    )
    def test_hash(self, tag, expected):
        assert _classify_tag(tag) == expected

    @pytest.mark.parametrize(
        "tag,expected",
        [
            ("1.0.0-glibc", "semver-variant"),
            ("1.0.0-musl", "semver-variant"),
            ("1.24.1-ubuntu", "semver-variant"),
        ],
    )
    def test_semver_variant_libc(self, tag, expected):
        assert _classify_tag(tag) == expected

    @pytest.mark.parametrize(
        "tag,expected",
        [
            ("1-glibc", "numeric-variant"),
            ("1-musl", "numeric-variant"),
            ("1.23-ubuntu", "numeric-variant"),
            ("1-alpine", "numeric-variant"),
        ],
    )
    def test_numeric_variant(self, tag, expected):
        assert _classify_tag(tag) == expected

    @pytest.mark.parametrize(
        "tag,expected",
        [
            ("latest", "named"),
            ("alpine", "named"),
            ("bookworm-slim", "named"),
        ],
    )
    def test_named(self, tag, expected):
        assert _classify_tag(tag) == expected


# ---------------------------------------------------------------------------
# Full analyzer tests
# ---------------------------------------------------------------------------


class TestVersioningAnalyzer:
    """Test the versioning analyzer end-to-end."""

    def test_semver_dominant(self):
        tags = ["1.0.0", "1.1.0", "1.2.0", "2.0.0", "2.0.0-rc.1", "latest"]
        ctx = make_ctx(
            inspector=FakeImageInspector(tags=tags),
            repository="library/myapp",
            tag="latest",
        )
        analyzer = VersioningAnalyzer()
        report = analyzer.analyze(ctx)  # type: ignore[arg-type]
        analyzer.validate(report)

        assert report["dominant_pattern"] == "semver"
        assert report["total_tags"] == 6
        # 4 semver + 1 prerelease = 5/6 ≈ 83.3%
        assert report["semver_compliant_percentage"] == pytest.approx(83.3, abs=0.1)

    def test_named_dominant(self):
        tags = ["latest", "alpine", "bookworm", "slim"]
        ctx = make_ctx(
            inspector=FakeImageInspector(tags=tags),
            repository="library/python",
            tag="latest",
        )
        analyzer = VersioningAnalyzer()
        report = analyzer.analyze(ctx)  # type: ignore[arg-type]
        analyzer.validate(report)

        assert report["dominant_pattern"] == "named"
        assert report["semver_compliant_percentage"] == 0

    def test_mixed_patterns(self):
        tags = ["1.0.0", "1.1.0", "latest", "alpine", "2024.01", "abc1234"]
        ctx = make_ctx(
            inspector=FakeImageInspector(tags=tags),
            repository="test/app",
            tag="latest",
        )
        analyzer = VersioningAnalyzer()
        report = analyzer.analyze(ctx)  # type: ignore[arg-type]
        analyzer.validate(report)

        pattern_names = {p["pattern"] for p in report["patterns"]}
        assert "semver" in pattern_names
        assert "named" in pattern_names
        assert "calver" in pattern_names
        assert "hash" in pattern_names

    def test_empty_tags(self):
        ctx = make_ctx(
            inspector=FakeImageInspector(tags=[]),
            repository="test/empty",
            tag="latest",
        )
        analyzer = VersioningAnalyzer()
        report = analyzer.analyze(ctx)  # type: ignore[arg-type]
        analyzer.validate(report)

        assert report["total_tags"] == 0
        assert report["dominant_pattern"] == "unknown"
        assert report["patterns"] == []

    def test_variant_detection(self):
        """Test detection and counting of variants."""
        tags = [
            "1.0.0-alpine",
            "1.0.1-alpine",
            "1.0.1-alpine3.18",
            "1.0.2-slim",
            "1.0.3-slim-bookworm",
            "latest",
        ]
        ctx = make_ctx(
            inspector=FakeImageInspector(tags=tags),
            repository="library/test",
            tag="latest",
        )
        analyzer = VersioningAnalyzer()
        report = analyzer.analyze(ctx)  # type: ignore[arg-type]
        analyzer.validate(report)

        variants = report["variants"]
        assert len(variants) > 0

        v_map = {v["name"]: v["count"] for v in variants}
        assert v_map["alpine"] == 2
        assert v_map["slim"] == 2
        assert v_map["alpine3.18"] == 1
        assert v_map["bookworm"] == 1

        # Check examples
        alpine_entry = next(v for v in variants if v["name"] == "alpine")
        assert "1.0.0-alpine" in alpine_entry["examples"]

    def test_subvariant_detection(self):
        """Test detection of subvariants like cli, fpm, apache."""
        tags = [
            "8.1-fpm-alpine",
            "8.1-cli-alpine",
            "8.1-apache-buster",
            "8.1-zts-bullseye",
            "latest",
        ]
        ctx = make_ctx(
            inspector=FakeImageInspector(tags=tags),
            repository="library/php",
            tag="latest",
        )
        analyzer = VersioningAnalyzer()
        report = analyzer.analyze(ctx)  # type: ignore[arg-type]
        analyzer.validate(report)

        variants = report["variants"]
        v_map = {v["name"]: v["count"] for v in variants}

        assert v_map["fpm"] == 1
        assert v_map["cli"] == 1
        assert v_map["apache"] == 1
        assert v_map["zts"] == 1
        assert v_map["alpine"] == 2
        assert v_map["buster"] == 1
        assert v_map["bullseye"] == 1

    def test_ubi_detection(self):
        """Test detection of RedHat UBI images."""
        tags = [
            "8.5-ubi8",
            "8.5-ubi8-minimal",
            "9.0-ubi9-micro",
            "latest-ubi",
            "7-rhel",
            "8-ubi-init",
        ]
        ctx = make_ctx(
            inspector=FakeImageInspector(tags=tags),
            repository="library/redhat",
            tag="latest",
        )
        analyzer = VersioningAnalyzer()
        report = analyzer.analyze(ctx)  # type: ignore[arg-type]
        analyzer.validate(report)

        variants = report["variants"]
        v_map = {v["name"]: v["count"] for v in variants}

        assert v_map["ubi8"] == 2
        assert v_map["ubi9"] == 1
        assert v_map["ubi"] == 2
        assert v_map["minimal"] == 1
        assert v_map["micro"] == 1
        assert v_map["init"] == 1
        assert v_map["rhel"] == 1

    def test_release_line_detection_for_alias(self):
        """Test detection of release_lines and aliases for alias tags."""
        tags = ["1", "1.10", "1.10.4", "latest"]
        ctx = make_ctx(
            inspector=FakeImageInspector(tags=tags),
            repository="library/test",
            tag="1",
        )
        analyzer = VersioningAnalyzer()
        report = analyzer.analyze(ctx)  # type: ignore[arg-type]
        analyzer.validate(report)

        assert report["release_lines"] == ["1", "1.10", "1.10.4"]
        assert report["aliases"] == ["1.10", "1.10.4", "latest"]

    def test_aliases_for_semver_tag(self):
        """Aliases are detected even when the analyzed tag is a strict semver."""
        tags = ["1", "1.10", "1.10.4", "latest"]
        ctx = make_ctx(
            inspector=FakeImageInspector(tags=tags),
            repository="library/test",
            tag="1.10.4",
        )
        analyzer = VersioningAnalyzer()
        report = analyzer.analyze(ctx)  # type: ignore[arg-type]
        analyzer.validate(report)

        assert report["aliases"] == ["1", "1.10", "latest"]
        # release_lines must be empty: 1.10.4 is semver, not a floating alias
        assert report["release_lines"] == []

    def test_list_tags_failure_raises_analyzer_error(self):
        """When list_tags() raises, analyze() wraps it in AnalyzerError."""

        class FailingInspector(FakeImageInspector):
            def list_tags(self) -> list[str]:
                raise RuntimeError("network error")

        ctx = make_ctx(
            inspector=FailingInspector(), repository="test/fail", tag="latest"
        )
        with pytest.raises(AnalyzerError):
            VersioningAnalyzer().analyze(ctx)  # type: ignore[arg-type]


def test_prerelease_pattern_matches_the_same_tags_without_backtracking() -> None:
    for tag in ["alpha", "beta1", "rc.2", "RC.1.3", "alpha12.0"]:
        assert _PRERELEASE_RE.match(tag), tag
    for tag in ["alpha.", "beta..1", "rc-1", "slim", "alpha1x"]:
        assert not _PRERELEASE_RE.match(tag), tag
    start = time.monotonic()
    assert not _PRERELEASE_RE.match("alpha" + "1" * 40 + "x")
    assert time.monotonic() - start < 0.5
