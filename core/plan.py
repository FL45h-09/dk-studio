"""Plan stage: script + word timings -> timeline (plan.json).

Contract (phase 1):
  - One segment per beat; its duration comes from the beat's word timings.
  - Inside a beat, switch shots every ~2-3 s (pattern interrupt).
  - Each shot references a proxy clip from the beat's category folder.
Output: jobs/<id>/plan.json with beats[].shots[] = {clip, start, duration}.
"""
from __future__ import annotations


def build_plan(script: dict, words_by_beat: list[list[dict]]) -> dict:
    raise NotImplementedError("Phase 1")
