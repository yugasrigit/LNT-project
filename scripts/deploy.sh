#!/usr/bin/env bash
# Deploy an image only if it carries a valid signature from our pipeline.
# Usage: CERT_IDENTITY=... deploy.sh ghcr.io/owner/name@sha256:...
# Exit codes: 0 deployed, 2 bad usage, 3 refused (verification failed).
set -euo pipefail

IMAGE="${1:?usage: deploy.sh image@sha256:digest}"
: "${CERT_IDENTITY:?set CERT_IDENTITY to the workflow identity allowed to sign}"
ISSUER="https://token.actions.githubusercontent.com"

# A tag can be moved after verification; a digest cannot.
[[ "$IMAGE" == *@sha256:* ]] || { echo "REFUSED: reference must be pinned by digest"; exit 3; }

verify=(--certificate-identity "$CERT_IDENTITY" --certificate-oidc-issuer "$ISSUER")
cosign verify "${verify[@]}" "$IMAGE" >/dev/null ||
  { echo "REFUSED: no valid signature on $IMAGE"; exit 3; }
cosign verify-attestation --type spdxjson "${verify[@]}" "$IMAGE" >/dev/null ||
  { echo "REFUSED: no signed SBOM for $IMAGE"; exit 3; }

echo "Signature and SBOM attestation verified."
docker rm -f taskapi >/dev/null 2>&1 || true
docker run -d --name taskapi --restart unless-stopped -p 127.0.0.1:8080:8080 \
  --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges "$IMAGE"
