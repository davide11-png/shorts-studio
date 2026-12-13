"""Creazione dei sottotitoli ASS nello stile configurato."""

from dataclasses import dataclass
from pathlib import Path
import textwrap

from shortsfactory.config import VisualConfig
from shortsfactory.scripts import ShortScript
from shortsfactory.voice import WordTiming


@dataclass(frozen=True)
class Caption:
    text: str
    start: float
    end: float


def _ass_time(seconds: float) -> str:
    centiseconds = max(0, round(seconds * 100))
    hours, centiseconds = divmod(centiseconds, 360_000)
    minutes, centiseconds = divmod(centiseconds, 6_000)
    whole_seconds, centiseconds = divmod(centiseconds, 100)
    return f"{hours}:{minutes:02}:{whole_seconds:02}.{centiseconds:02}"


def _ass_color(hex_color: str) -> str:
    """Converte #RRGGBB nel formato ASS opaco &HAABBGGRR."""
    red, green, blue = (
        hex_color[1:3],
        hex_color[3:5],
        hex_color[5:7],
    )
    return f"&H00{blue}{green}{red}".upper()


def _estimated_captions(script: ShortScript, duration: float) -> list[Caption]:
    word_counts = [len(phrase.split()) for phrase in script.phrases]
    total_words = sum(word_counts)
    elapsed = 0.0
    captions = []
    for phrase, count in zip(script.phrases, word_counts):
        start = elapsed
        elapsed += duration * count / total_words
        captions.append(Caption(phrase, start, min(elapsed, duration)))
    return captions


def _word_captions(
    word_timings: tuple[WordTiming, ...],
    duration: float,
) -> list[Caption]:
    """Raggruppa tre parole mantenendo i tempi restituiti dal servizio."""
    captions = []
    for offset in range(0, len(word_timings), 3):
        group = word_timings[offset:offset + 3]
        if not group:
            continue
        start = max(0.0, group[0].start)
        end = min(duration, max(word.end for word in group))
        if end <= start:
            end = min(duration, start + 0.25)
        captions.append(
            Caption(" ".join(word.text for word in group), start, end)
        )
    return captions


def create_ass(
    path: Path,
    script: ShortScript,
    duration: float,
    visual: VisualConfig,
    word_timings: tuple[WordTiming, ...] = (),
) -> bool:
    """Scrive sottotitoli animati; ritorna True se usa tempi reali."""
    use_word_timings = bool(word_timings)
    captions = (
        _word_captions(word_timings, duration)
        if use_word_timings
        else _estimated_captions(script, duration)
    )
    caption_font_size = max(32, round(visual.width * 0.057))
    header_font_size = max(18, round(visual.width * 0.023))
    footer_font_size = max(16, round(visual.width * 0.019))
    header = f"""[Script Info]
ScriptType: v4.00+
WrapStyle: 2
ScaledBorderAndShadow: yes
PlayResX: {visual.width}
PlayResY: {visual.height}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,{visual.font},{caption_font_size},{_ass_color(visual.text_color)},&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,120,120,0,1
Style: Header,Arial,{header_font_size},{_ass_color(visual.accent_color)},&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,0,0,8,0,0,320,1
Style: Footer,Arial,{footer_font_size},{_ass_color(visual.accent_color)},&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,0,0,2,0,0,300,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    end_time = _ass_time(duration)
    entries = [
        f"Dialogue: 0,0:00:00.00,{end_time},"
        f"Header,,0,0,0,,{_ass_escape(visual.title)}",
        f"Dialogue: 0,0:00:00.00,{end_time},"
        f"Footer,,0,0,0,,{_ass_escape(visual.footer)}",
    ]
    for caption in captions:
        wrapped = textwrap.fill(
            _ass_escape(caption.text), width=22
        ).replace("\n", r"\N")
        animation = (
            r"{\an5\pos(540,960)\fad(100,100)"
            r"\fscx96\fscy96\t(0,180,\fscx100\fscy100)}"
        )
        entries.append(
            f"Dialogue: 1,{_ass_time(caption.start)},"
            f"{_ass_time(caption.end)},Caption,,0,0,0,,"
            f"{animation}{wrapped}"
        )
    path.write_text(header + "\n".join(entries) + "\n", encoding="utf-8")
    return use_word_timings


def _ass_escape(text: str) -> str:
    """Protegge i caratteri speciali del formato ASS."""
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")
