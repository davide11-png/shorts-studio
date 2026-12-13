import asyncio
import subprocess
import textwrap
from pathlib import Path

import edge_tts


PROJECT = Path(__file__).resolve().parent
VOICE = "en-US-AndrewNeural"
RATE = "+0%"
PITCH = "-8Hz"

PHRASES = [
    "You do not need more motivation.",
    "Stop negotiating with the promises you made to yourself.",
    "Start before you feel ready.",
    "Keep one small promise today.",
    "Then do it again tomorrow.",
    "Confidence is not something you wait for.",
    "It is something you build.",
]

RAW_AUDIO = PROJECT / "voice_raw.mp3"
VOICE_AUDIO = PROJECT / "voice_close.mp3"
CAPTIONS = PROJECT / "captions.ass"
OUTPUT = PROJECT / "mindset_short.mp4"


def run(command):
    subprocess.run(command, cwd=PROJECT, check=True)


async def create_voice():
    communicate = edge_tts.Communicate(
        " ".join(PHRASES),
        VOICE,
        rate=RATE,
        pitch=PITCH,
    )
    await communicate.save(str(RAW_AUDIO))


def get_duration(path):
    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        cwd=PROJECT,
        check=True,
        capture_output=True,
        text=True,
    )
    return float(result.stdout.strip())


def ass_timestamp(seconds):
    centiseconds = round(seconds * 100)
    hours, centiseconds = divmod(centiseconds, 360_000)
    minutes, centiseconds = divmod(centiseconds, 6_000)
    whole_seconds, centiseconds = divmod(centiseconds, 100)
    return (
        f"{hours}:{minutes:02}:{whole_seconds:02}."
        f"{centiseconds:02}"
    )


def create_captions(duration):
    header = """[Script Info]
ScriptType: v4.00+
WrapStyle: 2
ScaledBorderAndShadow: yes
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Georgia,62,&H00E8F0F3,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,140,140,0,1
Style: Header,Arial,25,&H005B9AB9,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,0,0,8,0,0,320,1
Style: Footer,Arial,20,&H005B9AB9,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,0,0,2,0,0,300,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    total_words = sum(len(phrase.split()) for phrase in PHRASES)
    elapsed = 0.0
    entries = [
        f"Dialogue: 0,0:00:00.00,{ass_timestamp(duration)},"
        "Header,,0,0,0,,THE MINDSET EDIT",
        f"Dialogue: 0,0:00:00.00,{ass_timestamp(duration)},"
        "Footer,,0,0,0,,DISCIPLINE / DAILY",
    ]

    for phrase in PHRASES:
        word_count = len(phrase.split())
        start = elapsed
        elapsed += duration * word_count / total_words
        end = min(elapsed, duration)
        caption = textwrap.fill(phrase, width=22).replace("\n", r"\N")
        animation = (
            r"{\an5\pos(540,960)\fad(220,160)"
            r"\fscx94\fscy94\t(0,220,\fscx100\fscy100)}"
        )
        entries.append(
            f"Dialogue: 1,{ass_timestamp(start)},{ass_timestamp(end)},"
            f"Caption,,0,0,0,,{animation}{caption}"
        )

    CAPTIONS.write_text(header + "\n".join(entries) + "\n", encoding="utf-8")


asyncio.run(create_voice())

run([
    "ffmpeg", "-y",
    "-i", RAW_AUDIO.name,
    "-af",
    "highpass=f=70,"
    "equalizer=f=120:t=q:w=1:g=2,"
    "acompressor=threshold=-20dB:ratio=2.5:attack=10:release=120:makeup=2,"
    "alimiter=limit=0.95",
    VOICE_AUDIO.name,
])

audio_duration = get_duration(VOICE_AUDIO)
create_captions(audio_duration)

video_filter = (
    "drawbox=x=70:y=260:w=940:h=1400:color=0x17181C:t=fill,"
    "drawbox=x=70:y=260:w=940:h=3:color=0xB99A5B:t=fill,"
    "drawbox=x=70:y=1657:w=940:h=3:color=0xB99A5B:t=fill,"
    "zoompan=z='1+0.00003*on':"
    "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
    "d=1:s=1080x1920:fps=30,"
    "ass=captions.ass"
)

run([
    "ffmpeg", "-y",
    "-f", "lavfi",
    "-i", f"color=c=0x0D0E11:s=1080x1920:r=30:d={audio_duration + 0.5:.2f}",
    "-i", VOICE_AUDIO.name,
    "-vf", video_filter,
    "-c:v", "libx264",
    "-preset", "veryfast",
    "-crf", "23",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac",
    "-b:a", "192k",
    "-shortest",
    "-movflags", "+faststart",
    OUTPUT.name,
])

print(f"Video creato: {OUTPUT}")