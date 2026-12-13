import json
from pathlib import Path

import pytest

from shortsfactory.ui_explainer import (
    build_timing_data,
    load_scenes,
    parse_scenes,
)


PROJECT = Path(__file__).resolve().parents[1]


def test_loads_the_six_mindset_chapters_and_cta():
    scenes = load_scenes(
        PROJECT / "remotion" / "public" / "01" / "scenes.json"
    )

    assert len(scenes) == 7
    assert scenes[0].component == "FolderTree"
    assert scenes[-1].component == "ProfileCTA"
    assert "one habit" in scenes[0].narration


def test_parser_rejects_unpaired_keyword_marker():
    scenes = [
        {
            "title": "Title",
            "narration": "A *keyword without a closing marker.",
            "component": "Checklist",
            "props": {},
        }
    ]

    with pytest.raises(ValueError, match="asterisco senza corrispondenza"):
        parse_scenes(json.dumps(scenes))


def test_parser_requires_props_object():
    scenes = [
        {
            "title": "Title",
            "narration": "A complete sentence.",
            "component": "Checklist",
        }
    ]

    with pytest.raises(ValueError, match="deve includere props"):
        parse_scenes(json.dumps(scenes))


def test_word_boundaries_keep_sentence_and_keyword_metadata():
    scenes = parse_scenes(
        json.dumps(
            [
                {
                    "title": "First",
                    "narration": "Start with *one habit*. Then repeat.",
                    "component": "Checklist",
                    "props": {"items": ["one"]},
                },
                {
                    "title": "Second",
                    "narration": "Keep going.",
                    "component": "ProfileCTA",
                    "props": {},
                },
            ]
        )
    )
    source_words = [
        "Start", "with", "one", "habit.", "Then", "repeat.", "Keep", "going."
    ]
    boundaries = [
        {
            "type": "WordBoundary",
            "text": word,
            "offset": index * 10_000_000,
            "duration": 5_000_000,
        }
        for index, word in enumerate(source_words)
    ]

    timings = build_timing_data(
        scenes, boundaries, 8.0, "01", "en-US-AndrewNeural", "en-US"
    )

    assert timings["chapters"][0]["start"] == 0
    assert timings["chapters"][0]["end"] == 5.5
    assert timings["chapters"][1]["start"] == 6
    assert timings["words"][2]["key"] is True
    assert timings["words"][3]["key"] is True
    assert timings["words"][4]["sentence"] == 2
    assert timings["words"][6]["chapter"] == 2


def test_word_boundary_mismatch_is_reported():
    scenes = parse_scenes(
        json.dumps(
            [
                {
                    "title": "First",
                    "narration": "Stay focused.",
                    "component": "Checklist",
                    "props": {},
                }
            ]
        )
    )

    with pytest.raises(ValueError, match="Non riesco ad allineare"):
        build_timing_data(
            scenes,
            [
                {
                    "type": "WordBoundary",
                    "text": "Remain",
                    "offset": 0,
                    "duration": 1_000_000,
                },
                {
                    "type": "WordBoundary",
                    "text": "focused.",
                    "offset": 1_000_000,
                    "duration": 1_000_000,
                },
            ],
            2,
            "01",
            "en-US-AndrewNeural",
            "en-US",
        )
