# Operations, tracing and deployment

## Operational endpoints

- `GET /health`: process liveness; does not initialize downstream services.
- `GET /ready`: checks that the local Chroma client can be opened and queried for collection count. An empty collection is ready; it is a valid first-run state.
- `GET /metrics`: JSON snapshot of request/operation counters and latency aggregates. It is process-local and intended for local evaluation, not a multi-worker metrics backend.

The API accepts or generates `X-Request-ID`, returns request and trace IDs, and emits JSON logs. Parent-linked spans cover workflow completion, LangGraph nodes, RAG retrieval, MCP client/server calls, RDF/SPARQL and OAuth operations. The stdio MCP child process receives request, trace and parent-span identifiers through its environment for correlated logs. Spans record operation duration and success/error outcome, never query text, document content, authorization codes or access tokens.

The in-memory metrics registry resets on process restart and is not shared between workers. Supported metrics are `http_requests_total` (request count by route/status/method), `http_request_duration_seconds` (request latency samples), `operation_total` (span count by component/operation/outcome), and `operation_duration_seconds` (span latency samples). Each metric has a maximum of 128 label series by default; unknown label keys/names are rejected, dynamic values are normalized, and samples beyond the series limit are counted as dropped. Request IDs, trace IDs, user input and account identifiers are never metric labels. Before horizontal scaling, export metrics to a shared backend.

Optional OTLP/HTTP trace export is available with `pip install -e ".[observability]"`, `OTEL_ENABLED=true`, and optionally `OTEL_OTLP_ENDPOINT=http://localhost:4318/v1/traces`. For Compose, set `INSTALL_OBSERVABILITY=true` before building so the optional SDK/exporter is installed in the image; set `OTEL_ENABLED=true` and the endpoint in the runtime environment. The service name is configured with `OTEL_SERVICE_NAME`. Export is disabled by default. Missing SDK/exporter dependencies or exporter initialization failures are logged as a warning and do not prevent the API from starting. A collector that becomes unavailable after startup may cause exporter delivery failures; local JSON spans and application operation continue. No paid service is required; a local OpenTelemetry Collector can receive OTLP/HTTP.

## Reproducible load test

Run the API with mock LLM and synthetic fixture data, then set a private bearer token in the shell:

```bash
export DEMO_BEARER_TOKEN='your-local-secret'
python -m app.loadtest --profile smoke --base-url http://127.0.0.1:8000 --requests 200 --concurrency 10 --timeout 10 --output loadtest-results.json

# Time-based stress run (five minutes by default):
python -m app.loadtest --profile stress --concurrency 25 --warmup 10 --output stress-results.json
```

The workload is versioned as `synthetic_policy_document_ticket_v1` and cycles through four fixed policy/document/ticket queries. The report includes measured request count, wall-clock duration, throughput, mean/p50/p95/p99/max latency, HTTP status counts, failure count/rate, timeout and transport-error counts, and runtime metadata (Python, OS/platform, machine architecture, CPU count and CI flag). `--duration-seconds` runs a time-based profile; `--profile stress` defaults to a 300-second run. `--profile smoke` is the short request-count profile used in CI. Run the same request count, concurrency, timeout, machine, Python version and application configuration when comparing revisions. Do not compare results across different hardware or with optional hosted LLMs as if they were equivalent. The result file is generated locally and should not be committed unless it is a clearly labeled, reproducible measurement with environment metadata. CI generates a short-lived random demo bearer token at job runtime, runs a 100-request/10-concurrent smoke workload on a GitHub-hosted runner and uploads its JSON result artifact. The token is not stored in the repository or artifact. Runner measurements are not a production capacity benchmark.


## Recorded CI load-test sample

Verified run: [GitHub Actions run #180](https://github.com/Shital24650/enterprise-agentic-workflow-platform/actions/runs/52243712917), tested application commit `33d11f1bdb0f4168e77dcf20647bd36c791687ba`. The CI job ran Python 3.11.18 on a GitHub-hosted Ubuntu 26.04 runner, with the deterministic mock LLM, synthetic records, 5 warm-up requests, then 100 measured requests at concurrency 10.

| Measurement | Result |
|---|---:|
| Measured requests | 100 |
| Concurrency | 10 |
| Wall-clock duration | 0.578466 s |
| Throughput | 172.871 requests/s |
| Mean latency | 56.603 ms |
| p50 latency | 55.529 ms |
| p95 latency | 74.666 ms |
| p99 latency | 77.248 ms |
| Maximum latency | 81.188 ms |
| HTTP 200 responses | 100 |
| Failures / failure rate | 0 / 0% |

Artifact: [Download the synthetic load-test JSON](https://github.com/Shital24650/enterprise-agentic-workflow-platform/actions/runs/52243712917/artifacts/18029486803). These results are reproducible for the stated workload and runner context, but shared CI hardware is variable. They do not represent production deployment capacity, sustained soak behavior or a multi-replica benchmark.


## Container deployment

Build and start the local container:

```bash
cp .env.example .env
# Edit .env and set a unique DEMO_BEARER_TOKEN. Keep .env untracked.
sh scripts/deploy_compose.sh
docker compose ps
```

The compose file binds to loopback by default. Keep it behind a TLS-terminating reverse proxy for remote access; do not expose the demo bearer mode directly to the public internet. Persistent Chroma data uses a named volume. The image runs as a non-root user and contains no credentials.

To stop the service: `docker compose down`. This preserves the named volume. To remove synthetic persisted data too: `docker compose down -v`.

## Secrets and environment configuration

Use an untracked local `.env` file for local Compose. Compose forwards OAuth client settings, cookie settings, Gemini credentials and embedding configuration to the container. Set `DEMO_BEARER_TOKEN` only when using demo authentication; OAuth mode uses its configured client and state secrets. For hosted environments, inject secrets through the platform's secret manager or deployment environment; do not bake them into Docker build arguments, image layers, source files or logs. Rotate credentials if they are exposed. Use OAuth provider secrets only in the deployment environment and set secure cookies behind HTTPS. Use a distinct strong bearer secret for demo deployments; production authentication requires provider-specific validation and authorization hardening described in [Security](SECURITY.md).

## Verification and rollback

After deployment, verify `/health` and `/ready`, authenticate a synthetic workflow request, inspect JSON logs for a matching request ID, and run a small load-test smoke profile (for example 20 requests at concurrency 2). Record image digest, commit SHA, runtime configuration (excluding secret values), test run and load-test environment with the deployment record.

The local helper `scripts/deploy_compose.sh` records the prior local image ID, builds the new image, starts it with Compose health waiting, and verifies `/health` and `/ready`. If startup or either HTTP check fails, it retags the prior image and attempts to restart it. If no previous image exists, rollback is not possible; a build failure leaves the previous tag untouched. `scripts/test_deploy_rollback.sh` fault-injects a failed health check using mocked Docker/curl executables and asserts that the prior image is retagged and Compose restart is attempted. This verifies script branching only; it does not prove recovery of a real Docker daemon, persistent volume or live service. For remote releases, pin images by immutable digest/version and follow the hosting platform's rollback procedure. No remote production deployment or automated cloud rollback has been performed.

## Current deployment status

Container packaging, Docker image build, Compose startup/readiness and an authenticated synthetic workflow smoke test are exercised by the GitHub Actions container job on an ephemeral runner. No hosted or persistent deployment has been completed or verified. A Docker image build, successful local deployment and hosted deployment must be reported separately.
