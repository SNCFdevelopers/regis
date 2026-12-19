"""Tests for the freshness analyzer — edge cases."""

from regis.core.domain.analyzers.freshness import FreshnessAnalyzer, _get_created_date

from .fakes import FakeImageInspector, make_ctx


class TestFreshnessAnalyzer:
    def test_get_created_date_happy_path(self):
        """_get_created_date returns the created field from the config blob."""
        inspector = FakeImageInspector(
            manifest={"mediaType": "single", "config": {"digest": "sha256:c"}},
            blob={"created": "2024-01-01T00:00:00Z"},
        )
        date = _get_created_date(inspector, "repo:tag")
        assert date == "2024-01-01T00:00:00Z"

    def test_get_created_date_failure(self):
        """_get_created_date returns None when the manifest has no config digest."""
        # A manifest with no config → get_image_config raises RegistryError → None
        inspector = FakeImageInspector(
            manifest={"mediaType": "single"},  # no "config" key
        )
        date = _get_created_date(inspector, "repo:tag")
        assert date is None

    def test_get_created_date_without_amd64(self):
        """A single-platform arm64 build still has a creation date: any real platform carries it."""
        inspector = FakeImageInspector(
            manifests={
                "repo:tag": {
                    "mediaType": "application/vnd.oci.image.index.v1+json",
                    "manifests": [
                        {
                            "digest": "sha256:att",
                            "platform": {"architecture": "unknown", "os": "unknown"},
                        },
                        {
                            "digest": "sha256:arm",
                            "platform": {"architecture": "arm64", "os": "linux"},
                        },
                    ],
                },
                "sha256:arm": {"mediaType": "single", "config": {"digest": "sha256:c"}},
            },
            blobs={"sha256:c": {"created": "2026-10-10T15:55:03Z"}},
        )
        assert _get_created_date(inspector, "repo:tag") == "2026-10-10T15:55:03Z"

    def test_get_created_date_index_without_any_platform(self):
        """An index that only holds attestation entries has no creation date to read."""
        inspector = FakeImageInspector(
            manifest={
                "mediaType": "application/vnd.oci.image.index.v1+json",
                "manifests": [
                    {
                        "digest": "sha256:att",
                        "platform": {"architecture": "unknown", "os": "unknown"},
                    }
                ],
            },
        )
        assert _get_created_date(inspector, "repo:tag") is None

    def test_analyze_datetime_errors(self):
        """Age computation is skipped when the created value is not a valid ISO timestamp."""
        # tag "tag" → invalid date; "latest" → valid date
        inspector = FakeImageInspector(
            manifests={
                "tag": {"mediaType": "single", "config": {"digest": "sha256:t"}},
                "latest": {"mediaType": "single", "config": {"digest": "sha256:l"}},
            },
            blobs={
                "sha256:t": {"created": "invalid-date"},
                "sha256:l": {"created": "2024-01-01T00:00:00Z"},
            },
        )
        ctx = make_ctx(inspector=inspector, repository="repo", tag="tag")
        analyzer = FreshnessAnalyzer()
        report = analyzer.analyze(ctx)
        assert report["age_days"] is None
        assert report["behind_latest_days"] is None

    def test_analyze_negative_behind(self):
        """behind_latest_days is clamped to 0 when the tag is newer than latest."""
        inspector = FakeImageInspector(
            manifests={
                "tag": {"mediaType": "single", "config": {"digest": "sha256:t"}},
                "latest": {"mediaType": "single", "config": {"digest": "sha256:l"}},
            },
            blobs={
                "sha256:t": {"created": "2024-02-01T00:00:00Z"},
                "sha256:l": {"created": "2024-01-01T00:00:00Z"},
            },
        )
        ctx = make_ctx(inspector=inspector, repository="repo", tag="tag")
        analyzer = FreshnessAnalyzer()
        report = analyzer.analyze(ctx)
        assert report["behind_latest_days"] == 0
        assert report["is_latest"] is True


class TestReproducibleBuild:
    def _run(self, created):
        inspector = FakeImageInspector(
            manifest={"mediaType": "single", "config": {"digest": "sha256:t"}},
            blob={"created": created},
        )
        return FreshnessAnalyzer().analyze(
            make_ctx(inspector=inspector, repository="repo", tag="latest")
        )

    def test_epoch_created_is_reproducible_not_old(self):
        report = self._run("1970-01-01T00:00:00Z")
        assert report["reproducible_build"] is True
        assert report["age_days"] is None

    def test_real_date_is_not_reproducible(self):
        report = self._run("2024-01-01T00:00:00Z")
        assert report["reproducible_build"] is False
        assert report["age_days"] > 0

    def test_age_rule_passes_for_reproducible_and_fails_for_stale(self):
        from regis.core.domain.rules import cel

        cond = FreshnessAnalyzer.default_criteria()[0]["condition"]

        def ok(results):
            return cel.evaluate(
                cond,
                {
                    "results": {"freshness": results},
                    "criterion": {"params": {"max_days": 90}},
                },
            ).passed

        assert ok({"reproducible_build": True, "age_days": None})
        assert ok({"reproducible_build": False, "age_days": 1})
        assert not ok({"reproducible_build": False, "age_days": 500})
        assert not ok({"reproducible_build": False, "age_days": None})
