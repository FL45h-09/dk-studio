import copy
from pathlib import Path

from core.config import ROOT, load_json
from core.script import validate_script

EXAMPLE = ROOT / "examples" / "script.example.json"


def test_example_is_valid():
    assert validate_script(load_json(EXAMPLE)) == []


def test_stat_beat_requires_hero_stat():
    script = copy.deepcopy(load_json(EXAMPLE))
    for beat in script["beats"]:
        if beat["type"] == "stat":
            del beat["hero_stat"]
    assert validate_script(script)


def test_word_beat_requires_hero_word():
    script = copy.deepcopy(load_json(EXAMPLE))
    for beat in script["beats"]:
        if beat["type"] == "word":
            del beat["hero_word"]
    assert validate_script(script)


def test_too_few_beats_rejected():
    script = copy.deepcopy(load_json(EXAMPLE))
    script["beats"] = script["beats"][:2]
    assert validate_script(script)


def test_unknown_beat_field_rejected():
    script = copy.deepcopy(load_json(EXAMPLE))
    script["beats"][0]["bogus"] = 1
    assert validate_script(script)
