#!/usr/bin/env bash
# Run an image only if our pipeline signed it. Usage: deploy.sh image@sha256:...
set -e

if ! cosign verify "$1" \
  --certificate-identity "https://github.com/$GITHUB_WORKFLOW_REF" \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com >/dev/null; then
  echo "REFUSED: $1 is not signed by this pipeline"
  exit 1
fi

docker run -d --name taskapi --restart on-failure -p 8080:8080 "$1"
echo "DEPLOYED: $1"
