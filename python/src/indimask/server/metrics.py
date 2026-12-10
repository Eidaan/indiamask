"""Tiny Prometheus text exporter (no extra dependency). Counts only, never values."""

from __future__ import annotations

import threading
from collections import defaultdict

_BUCKETS = (0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, float("inf"))


class Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.requests: dict[tuple[str, str, int], int] = defaultdict(int)
        self.entities: dict[str, int] = defaultdict(int)
        self.chars: int = 0
        self._hist: dict[str, list[int]] = defaultdict(lambda: [0] * len(_BUCKETS))
        self._sum: dict[str, float] = defaultdict(float)
        self._count: dict[str, int] = defaultdict(int)

    def observe(self, method: str, route: str, status: int, seconds: float) -> None:
        with self._lock:
            self.requests[(method, route, status)] += 1
            h = self._hist[route]
            for i, b in enumerate(_BUCKETS):
                if seconds <= b:
                    h[i] += 1
            self._sum[route] += seconds
            self._count[route] += 1

    def found(self, counts: dict[str, int], chars: int) -> None:
        with self._lock:
            for t, n in counts.items():
                self.entities[t] += n
            self.chars += chars

    def render(self) -> str:
        with self._lock:
            out = [
                "# HELP indimask_requests_total HTTP requests by route and status.",
                "# TYPE indimask_requests_total counter",
            ]
            for (m, r, s), n in sorted(self.requests.items()):
                out.append(f'indimask_requests_total{{method="{m}",route="{r}",status="{s}"}} {n}')
            out += [
                "# HELP indimask_entities_total PII entities found, by type.",
                "# TYPE indimask_entities_total counter",
            ]
            for t, n in sorted(self.entities.items()):
                out.append(f'indimask_entities_total{{type="{t}"}} {n}')
            out += [
                "# HELP indimask_chars_total Characters scanned.",
                "# TYPE indimask_chars_total counter",
                f"indimask_chars_total {self.chars}",
                "# HELP indimask_request_seconds Request latency.",
                "# TYPE indimask_request_seconds histogram",
            ]
            for r, h in sorted(self._hist.items()):
                for b, n in zip(_BUCKETS, h, strict=True):
                    le = "+Inf" if b == float("inf") else repr(b)
                    out.append(f'indimask_request_seconds_bucket{{route="{r}",le="{le}"}} {n}')
                out.append(f'indimask_request_seconds_sum{{route="{r}"}} {self._sum[r]:.6f}')
                out.append(f'indimask_request_seconds_count{{route="{r}"}} {self._count[r]}')
            return "\n".join(out) + "\n"
