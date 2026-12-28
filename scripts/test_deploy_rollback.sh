#!/usr/bin/env sh
# Exercise deploy_compose.sh rollback control flow without a Docker daemon.
set -eu

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
export DOCKER_CALL_LOG="$TMP_DIR/docker.log"
mkdir -p "$TMP_DIR/bin"

cat > "$TMP_DIR/bin/docker" <<'MOCK_DOCKER'
#!/usr/bin/env sh
printf '%s\n' "$*" >> "$DOCKER_CALL_LOG"
if [ "$1" = "image" ] && [ "$2" = "inspect" ]; then
  echo "sha256:previous-image"
  exit 0
fi
if [ "$1" = "compose" ] && [ "$2" = "port" ]; then
  echo "127.0.0.1:8000"
  exit 0
fi
exit 0
MOCK_DOCKER

cat > "$TMP_DIR/bin/curl" <<'MOCK_CURL'
#!/usr/bin/env sh
# Force the health/readiness verification to fail.
exit 22
MOCK_CURL

chmod +x "$TMP_DIR/bin/docker" "$TMP_DIR/bin/curl"
PATH="$TMP_DIR/bin:$PATH"
export PATH

if sh scripts/deploy_compose.sh; then
  echo "Expected deployment verification to fail." >&2
  exit 1
fi

grep -F "image tag sha256:previous-image enterprise-agentic-workflow-platform:local" \
  "$DOCKER_CALL_LOG" >/dev/null
grep -F "compose up -d --no-deps --wait --wait-timeout 90 agent-api" \
  "$DOCKER_CALL_LOG" >/dev/null
echo "Rollback control-flow test passed (Docker and health checks were mocked)."
