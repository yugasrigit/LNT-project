# Container Image Optimisation and Supply-Chain Security Study

Capstone, Statement 11 (Level 2). One Task REST API written in Go, Python and Java, each built
with a single-stage and a multi-stage Dockerfile, then measured, inventoried, scanned, signed
and deployed only if the signature verifies.

## Architecture

```mermaid
flowchart LR
  push[git push] --> bench[benchmark: build 6 images, test, SBOM, scan, cache study, report]
  bench --> build[build and push 3 images with cache]
  build --> sign[Cosign sign]
  sign --> verify{signature valid?}
  verify -->|yes| run[deploy, test and monitor]
  verify -->|no| stop[refuse]
```

## API

| Method and path | Result |
|---|---|
| `GET /health` | `200 {"status":"ok"}` |
| `GET /api/tasks` | `200` list of tasks |
| `POST /api/tasks` `{"title":"..."}` | `201` task; `400` if the title is missing or invalid |
| `GET /api/tasks/{id}` | `200` task or `404` |
| `DELETE /api/tasks/{id}` | `204` or `404` |

Data is held in memory and is lost on restart.

## Run it

**On GitHub (produces the real results):**

1. Create a repository and push this folder to its `main` branch.
2. Open the **Actions** tab and watch the `pipeline` run.
3. Read the report in the run summary, and download the `benchmark-results` artifact for the
   charts, SBOMs and scan files.

**Locally** (needs Docker with buildx, Python 3, [Syft](https://github.com/anchore/syft) and
[Grype](https://github.com/anchore/grype); Linux, because the crash test signals a container process):

```bash
python3 scripts/benchmark.py
python3 scripts/cache_study.py
pip install matplotlib && python3 scripts/report.py
```

**One image by hand:**

```bash
docker build -t taskapi-go apps/go
docker run --rm -p 8080:8080 taskapi-go
python3 tests/contract.py               # in a second terminal
```

## Layout

| Path | Contents |
|---|---|
| `apps/<lang>/` | source, `Dockerfile.single`, `Dockerfile`, `.dockerignore` |
| `tests/contract.py` | the same API test for all three |
| `scripts/` | benchmark, cache study, report, verified deploy |
| `.github/workflows/pipeline.yml` | CI pipeline |
| `docs/` | design decisions and Dockerfile guide |

## Verifying a published image yourself

```bash
cosign verify \
  --certificate-identity "https://github.com/OWNER/REPO/.github/workflows/pipeline.yml@refs/heads/main" \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  ghcr.io/owner/repo/taskapi-go@sha256:DIGEST
```

Keyless signing writes the workflow identity (including the repository name) to Sigstore's
public transparency log, even when the repository is private.

## Monitoring

`scripts/monitor.py` checks a running container every 2 seconds and records health, response time,
CPU, memory and restart count in `monitoring.csv`. It fails if a health check fails.
Docker restarts the deployed container if the app crashes.

```bash
docker run -d --name taskapi --restart on-failure -p 8080:8080 taskapi-go
python3 scripts/monitor.py taskapi 30
```
