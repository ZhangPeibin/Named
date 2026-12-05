#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import asyncio
import json
import time

import httpx

from loadtest import summarize


async def run(args: argparse.Namespace) -> int:
    headers: dict[str, str] = {}
    for raw in args.header:
        name, _, value = raw.partition(":")
        if not name or not value:
            print(f"Invalid header: {raw}", file=sys.stderr)
            return 2
        headers[name.strip()] = value.strip()

    body = None
    if args.json is not None:
        try:
            body = json.loads(args.json)
        except json.JSONDecodeError as exc:
            print(f"Invalid --json: {exc}", file=sys.stderr)
            return 2

    semaphore = asyncio.Semaphore(args.concurrency)
    latencies: list[float] = []
    status_codes: list[int] = []

    async with httpx.AsyncClient(timeout=args.timeout) as client:

        async def one() -> None:
            async with semaphore:
                started = time.perf_counter()
                try:
                    response = await client.request(
                        args.method,
                        args.url,
                        headers=headers,
                        json=body,
                    )
                    status_codes.append(response.status_code)
                except Exception:
                    status_codes.append(0)
                finally:
                    latencies.append((time.perf_counter() - started) * 1000)

        started = time.perf_counter()
        await asyncio.gather(*(one() for _ in range(args.requests)))
        elapsed = time.perf_counter() - started

    summary = summarize(latencies, status_codes, elapsed_seconds=elapsed)
    print(
        f"requests={summary['count']} errors={summary['errors']} "
        f"error_rate={summary['error_rate']:.3f}"
    )
    print(
        "latency_ms "
        f"p50={summary['p50_ms']:.1f} "
        f"p95={summary['p95_ms']:.1f} "
        f"p99={summary['p99_ms']:.1f} "
        f"min={summary['min_ms']:.1f} "
        f"max={summary['max_ms']:.1f} "
        f"rps={summary['rps']:.1f}"
    )
    if args.fail_on_error and summary["errors"]:
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Simple HTTP load test.")
    parser.add_argument("--url", default="http://127.0.0.1:8000/health/live")
    parser.add_argument("--method", default="GET")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--header", action="append", default=[])
    parser.add_argument("--json", default=None, help="JSON request body.")
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--fail-on-error", action="store_true")
    args = parser.parse_args()
    if args.requests < 1 or args.concurrency < 1:
        print("--requests and --concurrency must be positive", file=sys.stderr)
        return 2
    return asyncio.run(run(args))


if __name__ == "__main__":
    raise SystemExit(main())
