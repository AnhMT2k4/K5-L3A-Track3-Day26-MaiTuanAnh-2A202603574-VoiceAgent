"""Đo độ trễ lượt nói tự động (Bài nâng cao C).

Ghi nhận khoảng thời gian từ ``UserStoppedSpeakingFrame`` đến ``BotStartedSpeakingFrame``
và lưu vào file transcript JSONL dưới dạng bản ghi ``role="latency"``.
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable
from pathlib import Path

from .transcript import TranscriptLogger, read_transcript


class LatencyTracker:
    """Theo dõi thời điểm người dùng ngừng nói và bot bắt đầu nói để tính latency."""

    def __init__(
        self,
        transcript: TranscriptLogger,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._transcript = transcript
        self._clock = clock
        self._user_stopped_at: float | None = None

    def on_user_stopped_speaking(self) -> None:
        self._user_stopped_at = self._clock()

    def on_bot_started_speaking(self) -> float | None:
        if self._user_stopped_at is None:
            return None
        latency_s = round(max(0.0, self._clock() - self._user_stopped_at), 3)
        self._user_stopped_at = None
        self._transcript.write("latency", f"{latency_s:.3f}s", latency_s=latency_s)
        return latency_s


def make_latency_observer(
    transcript: TranscriptLogger,
    clock: Callable[[], float] = time.monotonic,
):
    """Tạo Pipecat ``BaseObserver`` ghi độ trễ vào ``transcript``."""
    from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
    from pipecat.observers.base_observer import BaseObserver, FramePushed

    tracker = LatencyTracker(transcript, clock=clock)

    class TurnLatencyObserver(BaseObserver):
        def __init__(self) -> None:
            super().__init__(observe_every_push=False)

        async def on_push_frame(self, data: FramePushed) -> None:
            if isinstance(data.frame, UserStoppedSpeakingFrame):
                tracker.on_user_stopped_speaking()
            elif isinstance(data.frame, BotStartedSpeakingFrame):
                tracker.on_bot_started_speaking()

    return TurnLatencyObserver()


def extract_latencies(paths: list[Path]) -> list[float]:
    """Đọc tất cả giá trị ``latency_s`` từ danh sách file transcript JSONL."""
    values: list[float] = []
    for path in paths:
        if not path.is_file():
            continue
        for row in read_transcript(path):
            if row.get("role") == "latency" and "latency_s" in row:
                values.append(float(row["latency_s"]))
    return values


def summarize_latencies(latencies: list[float]) -> dict[str, float | int]:
    """Tính count, avg, p90, min, max (giây) từ danh sách độ trễ."""
    if not latencies:
        return {"count": 0, "avg": 0.0, "p90": 0.0, "min": 0.0, "max": 0.0}
    ordered = sorted(latencies)
    n = len(ordered)
    p90_idx = max(0, min(n - 1, math.ceil(0.9 * n) - 1))
    return {
        "count": n,
        "avg": round(sum(ordered) / n, 3),
        "p90": round(ordered[p90_idx], 3),
        "min": round(ordered[0], 3),
        "max": round(ordered[-1], 3),
    }
