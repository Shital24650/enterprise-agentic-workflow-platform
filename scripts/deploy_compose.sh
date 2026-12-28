#!/usr/bin/env sh
set -eu

IMAGE_REF="enterprise-agentic-workflow-platform:local"
PREVIOUS_IMAGE="$(docker image inspect --format '{{.Id}}' "$IMAGE_REF" 2>/dev/null || true)"

docker compose build agent-api
if docker compose up -d --wait --wait-timeout 90 agent-api \
  && HOST_PORT="$(docker compose port agent-api 8000 | awk -F: '{print $NF}')" \
  && curl --fail --silent --show-error "http://127.0.0.1:${HOST_PORT}/health" >/dev/null \
  && curl --fail --silent --show-error "http://127.0.0.1:${HOST_PORT}/ready" >/dev/null; then
  echo "Deployment verified: health and readiness checks passed."
  exit 0
fi

echo "Deployment verification failed; attempting rollback." >&2
if [ -n "$PREVIOUS_IMAGE" ]; then
  docker image tag "$PREVIOUS_IMAGE" "$IMAGE_REF"
  docker compose up -d --no-deps --wait --wait-timeout 90 agent-api || true
  echo "Previous local image restored. Verify service health manually." >&2
else
  echo "No previous local image exists; automatic rollback was not possible." >&2
fi
exit 1
