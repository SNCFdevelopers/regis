"""Tests for the end-of-life analyzer."""

from datetime import date

from unittest.mock import MagicMock, patch

import pytest
import requests

from regis.core.domain.analyzers.endoflife import (
    EndOfLifeAnalyzer,
    _extract_version,
    _fetch_cycles,
    _image_to_product,
    _is_eol,
    _match_cycle,
)
from regis.core.domain.context import AnalysisContext
from regis.core.domain.declarations import PREDICATE_TYPE
from regis.core.domain.errors import ToolError
from regis.core.model.image_reference import ImageReference
from tests.fakes import FakeImageInspector, FakeToolRunner


def _statement(endoflife, attested_at="2026-12-18T10:00:00+00:00"):
    analyzers = {"endoflife": endoflife} if endoflife else {}
    return {
        "_type": "https://in-toto.io/Statement/v1",
        "predicateType": PREDICATE_TYPE,
        "subject": [{"name": "r", "digest": {"sha256": "fake"}}],
        "predicate": {"analyzers": analyzers, "attested_at": attested_at},
    }


def _eol_ctx(
    *,
    repository="library/nginx",
    tag="latest",
    metadata=None,
    labels=None,
    annotations=None,
    attestations=None,
):
    manifest = {"config": {"digest": "sha256:cfg"}}
    if annotations:
        manifest["annotations"] = annotations
    inspector = FakeImageInspector(
        manifest=manifest,
        blob={"config": {"Labels": labels or {}}},
    )
    return AnalysisContext(
        image=ImageReference(registry="docker.io", repository=repository, tag=tag),
        inspector=inspector,
        tools=FakeToolRunner(verified_attestations=attestations or []),
        metadata=metadata or {},
    )


# ---------------------------------------------------------------------------
# Unit tests
# ---------------------------------------------------------------------------


class TestImageToProduct:
    """Test Docker image → product slug mapping."""

    def test_official_nginx(self):
        assert _image_to_product("library/nginx") == "nginx"

    def test_node(self):
        assert _image_to_product("library/node") == "nodejs"

    def test_postgres(self):
        assert _image_to_product("library/postgres") == "postgresql"

    def test_unknown_image(self):
        assert _image_to_product("library/myapp") == "myapp"

    def test_user_image(self):
        assert _image_to_product("myorg/myapp") == "myapp"

    def test_golang(self):
        assert _image_to_product("library/golang") == "go"

    def test_short_name_fallback_via_org_prefix(self):
        """Short name (last path segment) resolves to a known product slug."""
        # "myorg/node" → full name not in map, short name "node" IS in map → "nodejs"
        assert _image_to_product("myorg/node") == "nodejs"


class TestExtractVersion:
    """Test version extraction from tags."""

    def test_semver(self):
        assert _extract_version("1.27.1") == "1.27"

    def test_short(self):
        assert _extract_version("1.27") == "1.27"

    def test_with_suffix(self):
        assert _extract_version("1.27-alpine") == "1.27"

    def test_v_prefix(self):
        assert _extract_version("v3.19") == "3.19"

    def test_major_only(self):
        assert _extract_version("22") == "22"

    def test_named_tag(self):
        assert _extract_version("latest") is None

    def test_alpine_tag(self):
        assert _extract_version("alpine") is None


class TestMatchCycle:
    """Test cycle matching."""

    CYCLES = [
        {"cycle": "1.27", "eol": False, "latest": "1.27.5"},
        {"cycle": "1.26", "eol": "2025-04-23", "latest": "1.26.3"},
        {"cycle": "1.25", "eol": "2024-05-29", "latest": "1.25.5"},
    ]

    def test_exact_match(self):
        result = _match_cycle("1.27", self.CYCLES)
        assert result is not None
        assert result["cycle"] == "1.27"

    def test_major_fallback(self):
        # No cycle "1" exists but shouldn't match either — major fallback
        result = _match_cycle("1", self.CYCLES)
        assert result is None

    def test_no_match(self):
        result = _match_cycle("2.0", self.CYCLES)
        assert result is None

    def test_major_version_fallback_matches(self):
        """When exact version misses, major component matches a cycle with that id."""
        cycles = [{"cycle": "1", "eol": False, "latest": "1.5.0"}]
        result = _match_cycle("1.5", cycles)
        assert result is not None
        assert result["cycle"] == "1"


# ---------------------------------------------------------------------------
# Full analyzer tests
# ---------------------------------------------------------------------------


class TestEndOfLifeAnalyzer:
    """Test the end-of-life analyzer end-to-end (mocked API)."""

    MOCK_CYCLES = [
        {
            "cycle": "1.27",
            "releaseDate": "2024-05-28",
            "eol": "2025-06-24",
            "latest": "1.27.5",
        },
        {
            "cycle": "1.26",
            "releaseDate": "2024-04-23",
            "eol": "2025-04-23",
            "latest": "1.26.3",
        },
    ]

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_known_product(self, mock_fetch):
        """Test with nginx which is known on endoflife.date."""
        mock_fetch.return_value = self.MOCK_CYCLES
        analyzer = EndOfLifeAnalyzer()
        report = analyzer.analyze(_eol_ctx(repository="library/nginx", tag="1.27"))
        analyzer.validate(report)

        assert report["analyzer"] == "endoflife"
        assert report["product"] == "nginx"
        assert report["product_found"] is True
        assert report["matched_cycle"] is not None
        assert report["matched_cycle"]["cycle"] == "1.27"

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_unknown_product(self, mock_fetch):
        """Test with a product not on endoflife.date."""
        mock_fetch.return_value = None
        analyzer = EndOfLifeAnalyzer()
        report = analyzer.analyze(
            _eol_ctx(repository="library/nonexistent-xyz", tag="latest")
        )
        analyzer.validate(report)

        assert report["product_found"] is False
        assert report["matched_cycle"] is None
        assert report["is_eol"] is None

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_named_tag_no_match(self, mock_fetch):
        """Named tags like 'latest' cannot match a cycle."""
        mock_fetch.return_value = self.MOCK_CYCLES
        analyzer = EndOfLifeAnalyzer()
        report = analyzer.analyze(_eol_ctx(repository="library/nginx", tag="latest"))
        analyzer.validate(report)

        assert report["product_found"] is True
        assert report["matched_cycle"] is None
        assert report["is_eol"] is None

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_eol_false_is_not_eol(self, mock_fetch):
        """Cycle with eol=False → is_eol is False (not None)."""
        mock_fetch.return_value = [
            {
                "cycle": "1.27",
                "releaseDate": "2024-01-01",
                "eol": False,
                "latest": "1.27.5",
            }
        ]
        analyzer = EndOfLifeAnalyzer()
        report = analyzer.analyze(_eol_ctx(repository="library/nginx", tag="1.27"))
        analyzer.validate(report)

        assert report["product_found"] is True
        assert report["matched_cycle"] is not None
        assert report["is_eol"] is False

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_eol_bool_true_is_eol(self, mock_fetch):
        """Cycle with eol=True (boolean) → is_eol is True."""
        mock_fetch.return_value = [
            {
                "cycle": "1.25",
                "releaseDate": "2023-01-01",
                "eol": True,
                "latest": "1.25.5",
            }
        ]
        analyzer = EndOfLifeAnalyzer()
        report = analyzer.analyze(_eol_ctx(repository="library/nginx", tag="1.25"))
        analyzer.validate(report)

        assert report["product_found"] is True
        assert report["matched_cycle"] is not None
        assert report["is_eol"] is True

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_lts_given_as_date_is_valid(self, mock_fetch):
        """Node.js cycles give ``lts`` as a date: the report must stay valid."""
        mock_fetch.return_value = [
            {
                "cycle": "22",
                "lts": "2024-10-29",
                "eol": "2027-04-30",
                "latest": "22.23.5",
            }
        ]
        analyzer = EndOfLifeAnalyzer()
        report = analyzer.analyze(_eol_ctx(repository="library/node", tag="22-slim"))
        analyzer.validate(report)

        assert report["matched_cycle"]["lts"] == "2024-10-29"

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_future_eol_date_is_not_eol_yet(self, mock_fetch):
        """An EOL date still ahead is a supported cycle; a passed one is EOL."""
        mock_fetch.return_value = [
            {"cycle": "24", "eol": "2999-04-30"},
            {"cycle": "22", "eol": "2999-04-30"},
            {"cycle": "18", "eol": "2025-04-30"},
            {"cycle": "16", "eol": True},
        ]
        analyzer = EndOfLifeAnalyzer()
        report = analyzer.analyze(_eol_ctx(repository="library/node", tag="22-slim"))
        analyzer.validate(report)

        assert report["is_eol"] is False
        assert report["matched_cycle"]["eol"] == "2999-04-30"
        assert report["active_cycles_count"] == 2
        assert report["eol_cycles_count"] == 2

        report = analyzer.analyze(_eol_ctx(repository="library/node", tag="18"))
        assert report["is_eol"] is True


class TestIsEol:
    """The eol field of a cycle, read on a given day."""

    TODAY = date(2026, 12, 17)

    def test_values(self):
        assert _is_eol(False, self.TODAY) is False
        assert _is_eol(True, self.TODAY) is True
        assert _is_eol(None, self.TODAY) is None
        assert _is_eol("2027-04-30", self.TODAY) is False
        assert _is_eol("2026-12-17", self.TODAY) is True
        assert _is_eol("2025-04-30", self.TODAY) is True

    def test_a_string_that_is_not_a_date_stays_eol(self):
        assert _is_eol("soon", self.TODAY) is True


# ---------------------------------------------------------------------------
# _fetch_cycles HTTP error handling
# ---------------------------------------------------------------------------


class TestFetchCycles:
    """Test _fetch_cycles HTTP error handling (patches requests.get directly)."""

    @patch("regis.core.domain.analyzers.endoflife.requests.get")
    def test_200_returns_cycle_list(self, mock_get):
        """A 200 response should return the parsed JSON list."""
        cycles = [{"cycle": "1.27", "eol": False}]
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = cycles
        mock_get.return_value = mock_resp

        result = _fetch_cycles("nginx")

        assert result == cycles

    @patch("regis.core.domain.analyzers.endoflife.requests.get")
    def test_non_200_returns_none(self, mock_get):
        """A 404 response should return None."""
        mock_resp = MagicMock()
        mock_resp.status_code = 404
        mock_get.return_value = mock_resp

        result = _fetch_cycles("nonexistent-product")

        assert result is None

    @patch("regis.core.domain.analyzers.endoflife.requests.get")
    def test_request_exception_returns_none(self, mock_get):
        """A network/timeout error should return None."""
        mock_get.side_effect = requests.exceptions.ConnectionError("network error")

        result = _fetch_cycles("someproduct")

        assert result is None


class TestDeclaredInputs:
    """--meta analyzers.endoflife.* (operator) over io.regis.endoflife.* (producer) over the guess."""

    CYCLES = [
        {
            "cycle": "22",
            "releaseDate": "2024-04-24",
            "eol": "2027-04-30",
            "latest": "22.12.0",
        },
        {
            "cycle": "18",
            "releaseDate": "2022-04-19",
            "eol": "2025-04-30",
            "latest": "18.20.8",
        },
    ]

    def _run(self, mock_fetch, **kwargs):
        mock_fetch.return_value = self.CYCLES
        analyzer = EndOfLifeAnalyzer()
        report = analyzer.analyze(_eol_ctx(**kwargs))
        analyzer.validate(report)
        return report

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_guess_is_reported_as_such(self, mock_fetch):
        report = self._run(mock_fetch, repository="library/node", tag="22-alpine")
        assert (report["product"], report["product_source"]) == ("nodejs", "guess")
        assert (report["version"], report["version_source"]) == ("22", "guess")

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_no_version_at_all(self, mock_fetch):
        report = self._run(mock_fetch, repository="library/node", tag="latest")
        assert (report["version"], report["version_source"]) == (None, None)
        assert report["matched_cycle"] is None

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_meta_names_what_the_image_name_hides(self, mock_fetch):
        meta = {"analyzers": {"endoflife": {"product": "nodejs", "version": "18"}}}
        report = self._run(
            mock_fetch, repository="myorg/api", tag="2.4.1", metadata=meta
        )
        mock_fetch.assert_called_once_with("nodejs")
        assert (report["product"], report["product_source"]) == ("nodejs", "meta")
        assert (report["version"], report["version_source"]) == ("18", "meta")
        assert report["matched_cycle"]["cycle"] == "18"
        assert report["is_eol"] is True

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_label_declares_when_meta_is_silent(self, mock_fetch):
        labels = {
            "io.regis.endoflife.product": "nodejs",
            "io.regis.endoflife.version": "22",
        }
        report = self._run(
            mock_fetch, repository="myorg/api", tag="2.4.1", labels=labels
        )
        assert (report["product"], report["product_source"]) == ("nodejs", "label")
        assert (report["version"], report["version_source"]) == ("22", "label")
        assert report["matched_cycle"]["cycle"] == "22"

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_meta_wins_over_label(self, mock_fetch):
        meta = {"analyzers": {"endoflife": {"product": "nodejs"}}}
        labels = {
            "io.regis.endoflife.product": "python",
            "io.regis.endoflife.version": "22",
        }
        report = self._run(
            mock_fetch, repository="myorg/api", metadata=meta, labels=labels
        )
        assert (report["product"], report["product_source"]) == ("nodejs", "meta")
        assert (report["version"], report["version_source"]) == ("22", "label")

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_malformed_label_is_ignored(self, mock_fetch):
        labels = {"io.regis.endoflife.product": "Node JS!"}
        report = self._run(
            mock_fetch, repository="library/node", tag="22", labels=labels
        )
        assert (report["product"], report["product_source"]) == ("nodejs", "guess")

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_labels_not_read_when_meta_declares_everything(self, mock_fetch):
        meta = {"analyzers": {"endoflife": {"product": "nodejs", "version": "22"}}}
        mock_fetch.return_value = self.CYCLES
        ctx = _eol_ctx(repository="myorg/api", metadata=meta)
        ctx.inspector.get_manifest = MagicMock(
            side_effect=AssertionError("labels read")
        )
        report = EndOfLifeAnalyzer().analyze(ctx)
        assert report["product_source"] == "meta"

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_unknown_product_keeps_its_source(self, mock_fetch):
        mock_fetch.return_value = None
        labels = {"io.regis.endoflife.product": "unknown-thing"}
        report = EndOfLifeAnalyzer().analyze(
            _eol_ctx(repository="myorg/api", labels=labels)
        )
        EndOfLifeAnalyzer().validate(report)
        assert report["product_found"] is False
        assert report["product_source"] == "label"

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_annotation_wins_over_label(self, mock_fetch):
        annotations = {"io.regis.endoflife.product": "nodejs"}
        labels = {
            "io.regis.endoflife.product": "python",
            "io.regis.endoflife.version": "22",
        }
        report = self._run(
            mock_fetch, repository="myorg/api", annotations=annotations, labels=labels
        )
        assert (report["product"], report["product_source"]) == ("nodejs", "annotation")
        assert (report["version"], report["version_source"]) == ("22", "label")

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_meta_wins_over_annotation(self, mock_fetch):
        meta = {"analyzers": {"endoflife": {"product": "nodejs"}}}
        annotations = {"io.regis.endoflife.product": "python"}
        report = self._run(
            mock_fetch, repository="myorg/api", metadata=meta, annotations=annotations
        )
        assert report["product_source"] == "meta"

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_malformed_annotation_falls_through_to_label(self, mock_fetch):
        annotations = {"io.regis.endoflife.product": "Node JS!"}
        labels = {"io.regis.endoflife.product": "nodejs"}
        report = self._run(
            mock_fetch, repository="myorg/api", annotations=annotations, labels=labels
        )
        assert (report["product"], report["product_source"]) == ("nodejs", "label")

    def test_input_schema_is_declared_under_its_namespace(self):
        schema = EndOfLifeAnalyzer.meta_schema()
        fields = schema["properties"]["analyzers"]["properties"]["endoflife"][
            "properties"
        ]
        assert set(fields) == {"product", "version"}

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_attestation_wins_over_annotation_and_label(self, mock_fetch):
        report = self._run(
            mock_fetch,
            repository="myorg/api",
            annotations={"io.regis.endoflife.product": "python"},
            labels={"io.regis.endoflife.version": "18"},
            attestations=[_statement({"product": "nodejs", "version": "22"})],
        )
        assert (report["product"], report["product_source"]) == (
            "nodejs",
            "attestation",
        )
        assert (report["version"], report["version_source"]) == ("22", "attestation")

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_meta_wins_over_attestation(self, mock_fetch):
        meta = {"analyzers": {"endoflife": {"product": "nodejs"}}}
        report = self._run(
            mock_fetch,
            repository="myorg/api",
            metadata=meta,
            attestations=[_statement({"product": "python", "version": "22"})],
        )
        assert report["product_source"] == "meta"
        assert report["version_source"] == "attestation"

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_attestation_not_read_when_meta_declares_everything(self, mock_fetch):
        meta = {"analyzers": {"endoflife": {"product": "nodejs", "version": "22"}}}
        report = self._run(
            mock_fetch,
            repository="myorg/api",
            metadata=meta,
            attestations=RuntimeError("attestation read"),
        )
        assert report["product_source"] == "meta"

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_latest_attestation_wins_even_when_it_retracts(self, mock_fetch):
        report = self._run(
            mock_fetch,
            repository="library/node",
            tag="18",
            attestations=[
                _statement({}, attested_at="2026-12-18T13:05:25.123456+00:00"),
                _statement(
                    {"product": "python"}, attested_at="2026-12-18T09:00:00+00:00"
                ),
            ],
        )
        assert (report["product"], report["product_source"]) == ("nodejs", "guess")

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_unverifiable_attestation_is_a_gap_not_an_error(self, mock_fetch):
        report = self._run(
            mock_fetch,
            repository="myorg/api",
            labels={"io.regis.endoflife.product": "nodejs"},
            attestations=ToolError("rekor unreachable"),
        )
        assert report["product_source"] == "label"
        assert report["declaration_gaps"] == [
            "declarations attestation verification failed: rekor unreachable"
        ]

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_invalid_values_are_rejected_and_reported(self, mock_fetch):
        # A --meta value ends up in the endoflife.date URL: never used unchecked.
        meta = {"analyzers": {"endoflife": {"product": "../nodejs?x"}}}
        report = self._run(
            mock_fetch,
            repository="library/node",
            tag="22",
            metadata=meta,
            attestations=[_statement({"version": "22 LTS"})],
        )
        mock_fetch.assert_called_once_with("nodejs")
        assert report["product_source"] == "guess"
        assert report["version_source"] == "guess"
        assert [(r["source"], r["field"]) for r in report["rejected_inputs"]] == [
            ("meta", "product"),
            ("attestation", "version"),
        ]

    @pytest.mark.parametrize(
        ("slug", "key"),
        [
            ("product-not-self-declared", "product_source"),
            ("version-not-self-declared", "version_source"),
        ],
    )
    def test_default_criteria_flag_what_the_image_declares(self, slug, key):
        from regis.core.domain.rules import cel

        criteria = {c["slug"]: c for c in EndOfLifeAnalyzer.default_criteria()}
        criterion = criteria[slug]

        def holds(source):
            data = {"results": {"endoflife": {key: source}}}
            return cel.evaluate(criterion["condition"], data).status

        assert holds("meta") == holds("attestation") == holds("guess") == "passed"
        # An unknown source is not a verdict: the rule is incomplete.
        assert holds(None) == "incomplete"
        # ADR local/0023: an annotation is the producer's word, like a label.
        assert holds("label") == "failed"
        assert holds("annotation") == "failed"


class TestUpstreamGuess:
    """A mirror's product is guessed from its upstream before the mirror path (#991)."""

    CYCLES = [{"cycle": "7.2", "eol": "2099-01-01", "latest": "7.2.4"}]

    def _ctx(self, metadata, tools=None):
        from regis.core.domain.upstream import UpstreamLookup

        image = ImageReference(
            registry="harbor.example", repository="hub/mirror-of-redis", tag="7.2"
        )
        inspector = FakeImageInspector(
            manifest={"config": {"digest": "sha256:cfg"}},
            blob={"config": {"Labels": {}}},
        )
        tools = tools or FakeToolRunner()
        return AnalysisContext(
            image,
            inspector,
            tools,
            metadata,
            UpstreamLookup(image, inspector, tools, metadata),
        )

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_upstream_names_the_product(self, mock_fetch):
        mock_fetch.return_value = self.CYCLES
        analyzer = EndOfLifeAnalyzer()
        report = analyzer.analyze(self._ctx({"upstream": "docker.io/library/node"}))
        analyzer.validate(report)
        mock_fetch.assert_called_once_with("nodejs")
        assert (report["product"], report["product_source"]) == ("nodejs", "upstream")
        assert report["upstream"] == "docker.io/library/node"
        assert report["upstream_source"] == "meta"

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_a_declared_product_wins_over_the_upstream(self, mock_fetch):
        mock_fetch.return_value = self.CYCLES
        meta = {
            "upstream": "docker.io/library/node",
            "analyzers": {"endoflife": {"product": "redis"}},
        }
        report = EndOfLifeAnalyzer().analyze(self._ctx(meta))
        assert (report["product"], report["product_source"]) == ("redis", "meta")
        assert "upstream" not in report

    @patch("regis.core.domain.analyzers.endoflife._fetch_cycles")
    def test_without_upstream_the_mirror_path_is_guessed_and_gaps_kept(
        self, mock_fetch
    ):
        from regis.core.domain.errors import ToolError

        mock_fetch.return_value = None
        tools = FakeToolRunner(verified_attestations=ToolError("cosign missing"))
        analyzer = EndOfLifeAnalyzer()
        report = analyzer.analyze(self._ctx({}, tools))
        analyzer.validate(report)
        assert (report["product"], report["product_source"]) == (
            "mirror-of-redis",
            "guess",
        )
        assert report["upstream_gaps"] == [
            "lineage attestation verification failed: cosign missing",
            "lineage attestation verification failed: cosign missing",
        ]
