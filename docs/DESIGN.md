# Design document

## Problem
Large, unverified images deploy slowly and carry risk. The study measures how much
multi-stage builds reduce that, and makes deployment depend on proof of origin.

## Decisions

| Decision | Why | Trade-off |
|---|---|---|
| Go uses only the standard library | static binary, can run on `distroless/static` | no framework features |
| Java uses the JDK's built-in HTTP server, not Spring Boot | no third-party dependencies to manage | not representative of a large Spring service; Java shows no dependency-cache effect |
| Python uses Flask with gunicorn (1 worker, 8 threads) | realistic Python setup; one process keeps in-memory data consistent | limited CPU parallelism |
| Distroless runtime images, non-root | no shell or package manager in production | harder to debug; use the `:debug` tags when needed |
| Syft for SBOM, Grype to scan that SBOM | the scan covers exactly what the SBOM lists | results depend on the vulnerability database on the day of the run |
| Cosign keyless signing | no private key to store or leak | relies on GitHub OIDC and the public Sigstore services |
| Sign and deploy by digest | a tag can be moved to different content | references are less readable |
| Verify the exact workflow identity | a signature from anyone else must not pass | renaming the workflow or branch needs a config change |
| Actions pinned to commit hashes | a moved tag cannot change what CI runs | updates are manual |

## Measurement method
- Base images are pulled before timing, so build times exclude base downloads.
- Cold build: `--no-cache`. Rebuild: one line of source changed, cache on. Median of 3.
- Start-up: from `docker run` to the first `200` on `/health`. Median of 7.
- Load: 3000 `GET /health` requests from 20 threads. The client is Python on the same machine,
  so it measures a floor, not the maximum throughput of each server.
- Recovery: the server process is killed; time until `/health` answers again.
- Cache study: every build uses a new BuildKit builder, with and without the imported cache.
- Image size is what `docker image inspect` reports, which depends on the storage driver
  (recorded in the report).

## Limits
- "Deploy" runs the container on the CI runner. A real target (VM or Kubernetes) would run the
  same `scripts/deploy.sh` check, or enforce it with an admission controller.
- The deploy gate protects only deployments that go through `deploy.sh`.
- The vulnerability gate blocks only critical issues that already have a fix.
- Shared CI runners are noisy; compare trends rather than small differences.
