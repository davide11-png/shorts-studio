from shortsfactory.config import VisualConfig
from shortsfactory.scripts import ShortScript
from shortsfactory.subtitles import create_ass
from shortsfactory.voice import WordTiming


def visual_config():
    return VisualConfig(
        width=1080,
        height=1920,
        fps=30,
        background_color="#0D0E11",
        panel_color="#17181C",
        accent_color="#B99A5B",
        text_color="#E8F0F3",
        font="Georgia",
        fallback_font="DejaVu Serif",
        title="THE MINDSET EDIT",
        footer="DISCIPLINE / DAILY",
        background_opacity=0.45,
        final_silence=0.5,
    )


def test_ass_uses_real_word_timings_and_preserves_style(tmp_path):
    output = tmp_path / "captions.ass"
    script = ShortScript("Title", ("A sentence for this short.",))
    timings = (
        WordTiming("A", 0.1, 0.2),
        WordTiming("sentence", 0.21, 0.6),
        WordTiming("for", 0.61, 0.75),
        WordTiming("this", 0.76, 0.9),
        WordTiming("short.", 0.91, 1.2),
    )

    used_real_timings = create_ass(
        output, script, 2.0, visual_config(), timings
    )
    result = output.read_text(encoding="utf-8")

    assert used_real_timings is True
    assert "Style: Caption,Georgia" in result
    assert "&H005B9AB9" in result
    assert "0:00:00.10,0:00:00.75" in result
    assert "A sentence for" in result
    assert "0:00:00.76,0:00:01.20" in result


def test_ass_falls_back_to_estimated_phrase_timing(tmp_path):
    output = tmp_path / "captions.ass"
    script = ShortScript("", ("First phrase.", "Second phrase."))

    used_real_timings = create_ass(
        output, script, 4.0, visual_config()
    )
    result = output.read_text(encoding="utf-8")

    assert used_real_timings is False
    assert "First phrase." in result
    assert "Second phrase." in result
