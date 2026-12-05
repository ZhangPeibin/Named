from agents import metrics


def test_counter_and_summary_render() -> None:
    metrics.reset()
    metrics.counter("agent_runs_total", {"agent": "talk"}, 2)
    metrics.observe("agent_latency_ms", 100, {"agent": "talk"})
    metrics.observe("agent_latency_ms", 300, {"agent": "talk"})

    output = metrics.render()

    assert "# TYPE agent_runs_total counter" in output
    assert 'agent_runs_total{agent="talk"} 2.0' in output
    assert "# TYPE agent_latency_ms summary" in output
    assert 'agent_latency_ms_sum{agent="talk"} 400.0' in output
    assert 'agent_latency_ms_count{agent="talk"} 2' in output


def test_labels_are_escaped() -> None:
    metrics.reset()
    metrics.counter("agent_errors_total", {"error": 'bad "quote"\\line'})

    output = metrics.render()

    assert 'error="bad \\"quote\\"\\\\line"' in output


def test_reset_clears_metrics() -> None:
    metrics.reset()
    metrics.counter("agent_runs_total")
    metrics.reset()

    assert metrics.render() == ""
