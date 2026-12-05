from __future__ import annotations

import threading
from collections import defaultdict
from collections.abc import Iterable

_LOCK = threading.Lock()
_COUNTERS: dict[tuple[str, tuple[tuple[str, str], ...]], float] = defaultdict(float)
_SUMMARIES: dict[tuple[str, tuple[tuple[str, str], ...]], tuple[float, int]] = defaultdict(
    lambda: (0.0, 0)
)


def _labels(labels: dict[str, str] | None) -> tuple[tuple[str, str], ...]:
    if not labels:
        return ()
    return tuple(sorted((str(key), str(value)) for key, value in labels.items()))


def counter(name: str, labels: dict[str, str] | None = None, amount: float = 1.0) -> None:
    with _LOCK:
        _COUNTERS[(name, _labels(labels))] += amount


def observe(name: str, value: float, labels: dict[str, str] | None = None) -> None:
    key = (name, _labels(labels))
    with _LOCK:
        total, count = _SUMMARIES[key]
        _SUMMARIES[key] = (total + value, count + 1)


def reset() -> None:
    with _LOCK:
        _COUNTERS.clear()
        _SUMMARIES.clear()


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')


def _format_labels(labels: tuple[tuple[str, str], ...]) -> str:
    if not labels:
        return ""
    body = ",".join(f'{key}="{_escape(value)}"' for key, value in labels)
    return "{" + body + "}"


def _lines(
    name: str,
    kind: str,
    values: Iterable[tuple[tuple[tuple[str, str], ...], float]],
) -> list[str]:
    rows = list(values)
    if not rows:
        return []
    lines = [f"# TYPE {name} {kind}"]
    for labels, value in rows:
        lines.append(f"{name}{_format_labels(labels)} {value}")
    return lines


def render() -> str:
    with _LOCK:
        counters = dict(_COUNTERS)
        summaries = dict(_SUMMARIES)

    lines: list[str] = []
    by_counter: dict[str, list[tuple[tuple[tuple[str, str], ...], float]]] = defaultdict(list)
    for (name, labels), value in counters.items():
        by_counter[name].append((labels, value))
    for name, values in sorted(by_counter.items()):
        lines.extend(_lines(name, "counter", values))

    by_summary: dict[str, list[tuple[tuple[tuple[str, str], ...], float, int]]] = defaultdict(list)
    for (name, labels), (total, count) in summaries.items():
        by_summary[name].append((labels, total, count))
    for name, values in sorted(by_summary.items()):
        lines.append(f"# TYPE {name} summary")
        for labels, total, count in values:
            formatted = _format_labels(labels)
            lines.append(f"{name}_sum{formatted} {total}")
            lines.append(f"{name}_count{formatted} {count}")

    return "\n".join(lines) + ("\n" if lines else "")
