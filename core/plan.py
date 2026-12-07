"""Plan stage: script + beat durations -> timeline (plan.json).

Each beat becomes a run of shots (~2.6 s each, slightly jittered) so the picture changes every
2-3 seconds. A shot never runs past the end of its proxy clip. A clip reused in the same job
starts at a different offset, so repeats look different.
"""
from __future__ import annotations

from pathlib import Path

SHOT_LEN_S = 2.6
MIN_TAIL_S = 0.35


def build_plan(script: dict, beat_durations: list[float], picker, shot_len: float = SHOT_LEN_S) -> dict:
    beats = []
    t0 = 0.0
    for i, (beat, dur) in enumerate(zip(script["beats"], beat_durations)):
        shots = []
        remaining = dur
        while remaining > 1e-3:
            clip, clip_dur, uses = picker.next(beat["category"])
            target = shot_len * picker.rng.uniform(0.85, 1.15)
            take = min(target, clip_dur, remaining)
            if remaining - take < MIN_TAIL_S and clip_dur >= remaining:
                take = remaining  # absorb a tiny leftover instead of making a sliver shot
            slack = clip_dur - take
            start = round(((uses - 1) * 3.0) % slack, 2) if slack > 0.05 else 0.0
            shots.append({"clip": str(Path(clip)), "start": start, "duration": round(take, 3)})
            remaining -= take
        beats.append({"index": i, "type": beat["type"], "start": round(t0, 3),
                      "duration": round(dur, 3), "shots": shots})
        t0 += dur
    return {"total_duration": round(t0, 3), "beats": beats}
