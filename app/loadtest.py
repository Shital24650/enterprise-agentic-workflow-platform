"""Reproducible standard-library HTTP load test for the synthetic workflow API."""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import os
import statistics
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

WORKLOAD = (
    "What is the remote work policy?",
    "Find the annual leave policy.",
    "Search the incident response playbook.",
    "Show me the VPN support ticket.",
)


def percentile(values: list[float], fraction: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, math.ceil(fraction * len(ordered)) - 1)]


def request_once(base_url: str, token: str, query: str, timeout: float) -> tuple[float, int]:
    payload = json.dumps({"query": query}).encode("utf-8")
    request = urllib.request.Request(
        f"{base_url.rstrip('/')}/api/v1/workflow",
        data=payload,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    started = time.perf_counter()
    status = 0
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = response.status
            response.read()
    except urllib.error.HTTPError as exc:
        status = exc.code
    except (urllib.error.URLError, TimeoutError, OSError):
        status = 0
    return time.perf_counter() - started, status


def run_load_test(
    base_url: str,
    token: str,
    requests: int = 100,
    concurrency: int = 10,
    timeout: float = 10.0,
    warmup: int = 5,
) -> dict[str, object]:
    if requests < 1 or concurrency < 1 or timeout <= 0 or warmup < 0:
        raise ValueError(
            "requests, concurrency and timeout must be positive; warmup cannot be negative"
        )
    warmup_statuses = [
        request_once(base_url, token, WORKLOAD[index % len(WORKLOAD)], timeout)[1]
        for index in range(warmup)
    ]
    latencies: list[float] = []
    statuses: Counter[str] = Counter()
    started = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = [
            pool.submit(
                request_once, base_url, token, WORKLOAD[index % len(WORKLOAD)], timeout
            )
            for index in range(requests)
        ]
        for future in concurrent.futures.as_completed(futures):
            elapsed, status = future.result()
            latencies.append(elapsed)
            statuses[str(status)] += 1
    duration = time.perf_counter() - started
    failures = sum(count for code, count in statuses.items() if not code.startswith("2"))
    return {
        "workload": "synthetic_policy_document_ticket_v1",
        "warmup_requests": warmup,
        "warmup_http_status_counts": dict(sorted(Counter(map(str, warmup_statuses)).items())),
        "requests": requests,
        "concurrency": concurrency,
        "duration_seconds": round(duration, 6),
        "throughput_requests_per_second": round(requests / duration, 3) if duration else 0.0,
        "latency_ms": {
            "mean": round(statistics.fmean(latencies) * 1000, 3),
            "p50": round(percentile(latencies, 0.50) * 1000, 3),
            "p95": round(percentile(latencies, 0.95) * 1000, 3),
            "p99": round(percentile(latencies, 0.99) * 1000, 3),
            "max": round(max(latencies, default=0.0) * 1000, 3),
        },
        "failure_count": failures,
        "failure_rate": round(failures / requests, 6),
        "http_status_counts": dict(sorted(statuses.items())),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-url",
        default=os.getenv("LOADTEST_BASE_URL", "http://127.0.0.1:8000"),
    )
    parser.add_argument("--token", default=os.getenv("DEMO_BEARER_TOKEN", ""))
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--warmup", type=int, default=5)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not args.token:
        parser.error("provide --token or set DEMO_BEARER_TOKEN in the environment")
    result = run_load_test(
        args.base_url, args.token, args.requests, args.concurrency, args.timeout, args.warmup
    )
    rendered = json.dumps(result, indent=2)
    print(rendered)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
