# Design document

## Problem
Large, unverified container images slow down deployments and carry security risks.

## Choices

| Choice | Why |
|---|---|
| Built-in web servers for Go and Java, Flask for Python | keeps the code small |
| Distroless runtime images | small, with no shell or package manager |
| Syft for the SBOM, Grype for the scan | the scan reads the SBOM |
| Cosign keyless signing | no private key to store |
| Deploy by digest | a tag can be moved to different content, a digest cannot |

## How things are measured
- Build time: one build with `--no-cache`, after the base images are downloaded.
- Start-up: from `docker run` to the first reply from `/health`.
- Load test: 1000 requests, 20 at a time.
- Failure test: the app process is killed and the restart is timed.
- Cache: a new builder each time; a build without cache against a build with a saved cache after a small code change.

Each value is a single measurement, so small differences may be noise.

## Limits
- "Deploy" means running the container on the CI machine.
- Vulnerabilities are reported, but they do not stop the pipeline.
- The SBOMs are saved as report files and are not attached to the signed images.
