from __future__ import annotations

import types

from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
from pipecat.observers.base_observer import FramePushed
from pipecat.processors.frame_processor import FrameDirection

from voice_agent.cli import main as cli_main
from voice_agent.latency import (
    LatencyTracker,
    extract_latencies,
    make_latency_observer,
    summarize_latencies,
)
from voice_agent.transcript import TranscriptLogger, read_transcript


def test_latency_tracker_records_turn(tmp_path):
    ticks = iter([10.0, 11.425, 20.0, 20.85])
    log = TranscriptLogger("lat1", log_dir=tmp_path)
    tracker = LatencyTracker(log, clock=lambda: next(ticks))

    assert tracker.on_bot_started_speaking() is None  # chưa có user_stopped
    tracker.on_user_stopped_speaking()
    assert tracker.on_bot_started_speaking() == 1.425
    tracker.on_user_stopped_speaking()
    assert tracker.on_bot_started_speaking() == 0.85

    rows = read_transcript(log.path)
    assert [r["role"] for r in rows] == ["latency", "latency"]
    assert [r["latency_s"] for r in rows] == [1.425, 0.85]


def test_summarize_latencies_calculates_avg_and_p90():
    empty = summarize_latencies([])
    assert empty == {"count": 0, "avg": 0.0, "p90": 0.0, "min": 0.0, "max": 0.0}

    stats = summarize_latencies([1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4, 2.6, 3.0])
    assert stats["count"] == 10
    assert stats["avg"] == 1.92
    assert stats["p90"] == 2.6
    assert stats["min"] == 1.0
    assert stats["max"] == 3.0


async def test_turn_latency_observer_handles_frames(tmp_path):
    ticks = iter([5.0, 6.25])
    log = TranscriptLogger("obs1", log_dir=tmp_path)
    observer = make_latency_observer(log, clock=lambda: next(ticks))
    dummy_proc = types.SimpleNamespace(name="dummy")

    await observer.on_push_frame(
        FramePushed(
            source=dummy_proc,
            destination=dummy_proc,
            frame=UserStoppedSpeakingFrame(),
            direction=FrameDirection.DOWNSTREAM,
            timestamp=0,
        )
    )
    await observer.on_push_frame(
        FramePushed(
            source=dummy_proc,
            destination=dummy_proc,
            frame=BotStartedSpeakingFrame(),
            direction=FrameDirection.DOWNSTREAM,
            timestamp=1,
        )
    )
    assert extract_latencies([log.path]) == [1.25]


def test_cli_latency_command(tmp_path, capsys):
    log = TranscriptLogger("cli1", log_dir=tmp_path)
    log.write("latency", "1.100s", latency_s=1.1)
    log.write("latency", "2.300s", latency_s=2.3)

    code = cli_main(["latency", str(tmp_path / "transcript-*.jsonl")])
    out = capsys.readouterr().out
    assert code == 0
    assert "Turns: 2" in out
    assert "Avg: 1.700s" in out
    assert "P90: 2.300s" in out


def test_cli_latency_returns_nonzero_when_missing(tmp_path, capsys):
    code = cli_main(["latency", str(tmp_path / "missing-*.jsonl")])
    assert code == 1
    assert "Chưa có dữ liệu latency" in capsys.readouterr().out
