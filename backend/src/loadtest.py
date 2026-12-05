from __future__ import annotations

from statistics import mean


def percentile(values: list[float], percent: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * (percent / 100)
    lower = int(rank)
    upper = min(lower + 1, len(ordered) - 1)
    weight = rank - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def summarize(
    latencies_ms: list[float],
    status_codes: list[int],
    *,
    elapsed_seconds: float,
) -> dict[str, float | int]:
    errors = sum(1 for code in status_codes if code < 200 or code >= 400)
    count = len(latencies_ms)
    return {
        "count": count,
        "errors": errors,
        "error_rate": (errors / count) if count else 0.0,
        "mean_ms": mean(latencies_ms) if latencies_ms else 0.0,
        "p50_ms": percentile(latencies_ms, 50),
        "p95_ms": percentile(latencies_ms, 95),
        "p99_ms": percentile(latencies_ms, 99),
        "min_ms": min(latencies_ms) if latencies_ms else 0.0,
        "max_ms": max(latencies_ms) if latencies_ms else 0.0,
        "rps": (count / elapsed_seconds) if elapsed_seconds > 0 else 0.0,
    }
