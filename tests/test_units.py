import json
import random
from pathlib import Path

import pytest

from core import brand as brand_mod
from core.captions import ass_color, ass_time, build_ass, chunk_words
from core.config import ROOT, load_brand, load_json
from core.plan import build_plan
from core.script import generate_script, validate_script
from core.sfx import build_cues, mix_filter
from core.voice import estimate_words

EXAMPLE = load_json(ROOT / "examples" / "script.example.json")


class FakePicker:
    """Stands in for ClipPicker: one 10 s clip per category, no ffmpeg."""

    def __init__(self):
        self.rng = random.Random(1)
        self.n = 0

    def next(self, category):
        self.n += 1
        return Path(f"/clips/{category}.mp4"), 10.0, self.n


def test_plan_shots_cover_each_beat_exactly():
    durations = [4.6, 6.2, 4.6, 2.9]
    plan = build_plan(EXAMPLE, durations, FakePicker())
    for beat, want in zip(plan["beats"], durations):
        assert sum(s["duration"] for s in beat["shots"]) == pytest.approx(want, abs=0.01)
        assert all(s["duration"] >= 0.3 for s in beat["shots"])
    assert plan["total_duration"] == pytest.approx(sum(durations), abs=0.01)
    assert [b["start"] for b in plan["beats"]][1] == pytest.approx(4.6)


def test_plan_shot_never_runs_past_clip_end():
    plan = build_plan(EXAMPLE, [9.0, 9.0, 9.0, 9.0], FakePicker())
    for beat in plan["beats"]:
        for s in beat["shots"]:
            assert s["start"] + s["duration"] <= 10.0 + 1e-6


def test_ass_helpers():
    assert ass_color("#1D4ED8") == "&H00D84E1D"
    assert ass_time(3661.5) == "1:01:01.50"


def test_chunking_and_ass_events():
    words = estimate_words("Chhota balcony hai? Phir bhi yahan poora garden ban sakta hai.", 6.0)
    chunks = chunk_words(words)
    assert all(len(c) <= 3 for c in chunks)
    colors, _ = brand_mod.resolve_colors(load_brand("tue"))
    ass = build_ass(words, colors, load_brand("tue")["safe_zones_px"]["reels"])
    assert ass.count("Dialogue:") == len(words)  # one event per active word
    assert "PlayResY: 1920" in ass


def test_brand_todo_colors_fall_back_with_warnings():
    colors, warnings = brand_mod.resolve_colors(load_brand("tue"))
    assert colors["background"].startswith("#") and colors["text"].startswith("#")
    assert colors["caption_highlight"] != colors["accent"]  # light tint, readable over footage
    assert warnings


def test_sfx_cues_follow_beats():
    plan = {"beats": [
        {"index": 0, "type": "hook", "start": 0.0, "duration": 5.0, "shots": [{"duration": 2.5}, {"duration": 2.5}]},
        {"index": 1, "type": "stat", "start": 5.0, "duration": 3.0, "shots": [{"duration": 3.0}]},
    ]}
    cues = build_cues(plan)
    roles = [c["role"] for c in cues]
    assert roles.count("whoosh") == 1  # only between beats, not before the first
    assert roles.count("hit") == 1 and roles.count("pop") == 1
    assert roles.count("tick") == 1  # one inner shot change
    whoosh = next(c for c in cues if c["role"] == "whoosh")
    assert whoosh["peak_at"] == 5.0


def test_sfx_mix_skips_missing_roles_and_aligns_peak():
    cues = [{"role": "whoosh", "peak_at": 5.0}, {"role": "pop", "at": 0.15}]
    sounds = {"whoosh": {"path": Path("w.wav"), "peak_s": 0.35, "duration": 0.7}}
    graph, inputs = mix_filter(cues, sounds)
    assert inputs == [Path("w.wav")]
    assert "adelay=4650|4650" in graph  # 5.0 s cut minus 0.35 s peak offset
    assert "pop" not in graph and "amix=inputs=2" in graph


def _valid(topic="t"):
    s = json.loads(json.dumps(EXAMPLE))
    s["topic"] = topic
    return s


def test_generate_script_retries_until_valid():
    answers = ["not json at all", json.dumps({"topic": "x", "language": "hinglish", "beats": []}),
               json.dumps(_valid("x"))]
    calls = []

    def llm(prompt):
        calls.append(prompt)
        return answers[len(calls) - 1]

    script = generate_script("x", categories=["garden", "interiors", "architecture"], llm=llm)
    assert validate_script(script) == [] and len(calls) == 3
    assert "previous answer was invalid" in calls[1]


def test_generate_script_rejects_unknown_categories():
    with pytest.raises(RuntimeError):
        generate_script("x", categories=["garden"], llm=lambda p: json.dumps(_valid()), max_attempts=2)
