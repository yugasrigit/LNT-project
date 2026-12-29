# Design document

## Problem
Large, unverified container images slow down deployments and carry security risks.

## Choices

| Choice | Why |
|---|---|
| Built-in web servers for Go and Java, Flask for Python | keeps the code small |
| Distroless for Go, slim Python and a custom Java runtime on Ubuntu | reduce runtime contents while retaining required libraries |
| Syft for the SBOM, Grype for the scan | the scan reads the SBOM |
| Cosign keyless signing | no private key to store |
| Deploy by digest | a tag can be moved to different content, a digest cannot |

## How things are measured
- Build time: one build with `--no-cache`, after the base images are downloaded.
- Start-up: median of five runs from `docker run` to the first reply from `/health`.
- Load test: 1000 requests, 20 at a time.
- Failure test: the app process is killed and the restart is timed.
- Cache: a new builder each time, with and without saved cache, including a small code change.
- Monitoring: after deployment, 10 samples of health, response time, CPU, memory and restarts.
- The Go Dockerfile compiles the libraries it uses in a separate layer, so a code change does not repeat that work.

Startup uses five samples. Other values are single measurements, so small differences may be noise.

## Limits
- "Deploy" means running the container on the CI machine.
- Vulnerabilities are reported, but they do not stop the pipeline.
- The SBOMs are saved as report files and are not attached to the signed images.
