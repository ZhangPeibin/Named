from loadtest import percentile, summarize


def test_percentile_interpolates() -> None:
    values = [10.0, 20.0, 30.0, 40.0, 50.0]
    assert percentile(values, 50) == 30.0
    assert percentile(values, 95) == 48.0
    assert percentile([], 95) == 0.0


def test_summarize_counts_errors_and_rps() -> None:
    summary = summarize(
        [10.0, 20.0, 30.0, 40.0],
        [200, 200, 500, 0],
        elapsed_seconds=2.0,
    )
    assert summary["count"] == 4
    assert summary["errors"] == 2
    assert summary["error_rate"] == 0.5
    assert summary["p50_ms"] == 25.0
    assert summary["rps"] == 2.0


def test_summarize_empty() -> None:
    summary = summarize([], [], elapsed_seconds=0.0)
    assert summary == {
        "count": 0,
        "errors": 0,
        "error_rate": 0.0,
        "mean_ms": 0.0,
        "p50_ms": 0.0,
        "p95_ms": 0.0,
        "p99_ms": 0.0,
        "min_ms": 0.0,
        "max_ms": 0.0,
        "rps": 0.0,
    }
