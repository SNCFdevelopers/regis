# Deployment View

regis deploys nothing: it is a CLI, run where its user runs it. The [`deployment` view](../model/views/deployment.mmd) of the [LikeC4 model](../model/regis.c4) shows the two ways it is delivered.

| Form | Contents | Tools |
| --- | --- | --- |
| Python package (`uv tool install`, `pip`) | the `regis` console script | must be on the `PATH`, or are fetched to the cache |
| Image `ghcr.io/sncfdevelopers/regis:<version>` (slim, the default) | Alpine, Python, regis, `regctl` | fetched on first use to `$REGIS_CACHE_DIR` or `~/.cache/regis/tools/`, checked against the sha256 in `regis/adapters/driven/tools/manifest.yaml`; `REGIS_TOOLS_MIRROR` serves an air-gapped site |
| Image `…:<version>-full` | the slim image plus every scanner | baked in at build time, checked against the same manifest |

**Release pipeline** (`release.yml`): Release Please opens the release pull request; when it merges, each variant of `.github/images.json` is built for `linux/amd64` and `linux/arm64`, pushed by digest, signed keyless with cosign, smoke-tested, and given SBOMs and, on a public repository, provenance attestations.

**CI usage**: run the image in any CI (GitLab through `regis-gitlab`, GitHub through `regis-action`), pre-warm tools with `regis bootstrap tools`, keep `report.json` as an artefact.
