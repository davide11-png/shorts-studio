"""Composizione del video verticale con FFmpeg."""

from dataclasses import replace
import os
from pathlib import Path
import platform
import shutil
import subprocess
import warnings

from shortsfactory.config import MusicConfig, VisualConfig


def check_ffmpeg() -> None:
    """Verifica all'inizio che FFmpeg e FFprobe siano disponibili."""
    missing = [
        tool for tool in ("ffmpeg", "ffprobe")
        if shutil.which(tool) is None
    ]
    if missing:
        names = " e ".join(missing)
        raise RuntimeError(
            f"Non trovo {names}. Installa FFmpeg dal sito ffmpeg.org, "
            "riavvia il terminale e riprova."
        )


def _font_exists(font_name: str) -> bool:
    """Cerca il font con fontconfig o nelle cartelle standard del sistema."""
    matcher = shutil.which("fc-match")
    if matcher:
        result = subprocess.run(
            [matcher, "-f", "%{family}", font_name],
            check=False,
            capture_output=True,
            text=True,
        )
        matched = result.stdout.split(",")[0].strip().casefold()
        return result.returncode == 0 and matched == font_name.casefold()

    system = platform.system()
    if system == "Windows":
        windir = Path(os.environ.get("WINDIR", "C:/Windows"))
        directories = [
            windir / "Fonts",
            Path.home() / "AppData/Local/Microsoft/Windows/Fonts",
        ]
    elif system == "Darwin":
        directories = [
            Path("/System/Library/Fonts"),
            Path("/Library/Fonts"),
            Path.home() / "Library/Fonts",
        ]
    else:
        directories = [Path("/usr/share/fonts"), Path.home() / ".fonts"]

    wanted = font_name.casefold().replace(" ", "")
    return any(
        wanted in file.stem.casefold().replace(" ", "")
        for directory in directories if directory.exists()
        for file in directory.rglob("*")
        if file.is_file()
    )


def choose_font(visual: VisualConfig) -> VisualConfig:
    """Mantiene il font richiesto oppure passa al font alternativo."""
    if _font_exists(visual.font):
        return visual
    warnings.warn(
        f"Il font '{visual.font}' non risulta installato; userò "
        f"'{visual.fallback_font}'.",
        UserWarning,
    )
    return replace(visual, font=visual.fallback_font)


def find_backgrounds(project: Path) -> list[Path]:
    folder = project / "assets" / "backgrounds"
    return sorted(
        path for path in folder.glob("*")
        if path.is_file() and path.suffix.casefold() == ".mp4"
    )


def find_music(project: Path) -> list[Path]:
    folder = project / "assets" / "music"
    audio_formats = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".opus"}
    return sorted(
        path for path in folder.glob("*")
        if path.is_file() and path.suffix.casefold() in audio_formats
    )


def _color(value: str) -> str:
    return "0x" + value.removeprefix("#")


def _run_ffmpeg(command: list[str], working_dir: Path) -> None:
    result = subprocess.run(
        command,
        cwd=working_dir,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        details = "\n".join(result.stderr.strip().splitlines()[-12:])
        raise RuntimeError(
            "FFmpeg non è riuscito a creare il video. "
            f"Dettagli:\n{details}"
        )


def render_video(
    audio_path: Path,
    captions_path: Path,
    output_path: Path,
    working_dir: Path,
    duration: float,
    visual: VisualConfig,
    background_path: Path | None = None,
    music_path: Path | None = None,
    music_config: MusicConfig | None = None,
) -> None:
    """Crea un MP4 9:16 con fondo nero o filmato attenuato."""
    total_duration = duration + visual.final_silence
    if background_path:
        input_args = ["-stream_loop", "-1", "-i", str(background_path)]
        veil = (
            f"drawbox=x=0:y=0:w=iw:h=ih:"
            f"color=black@{visual.background_opacity}:t=fill,"
        )
    else:
        source = (
            f"color=c={_color(visual.background_color)}:"
            f"s={visual.width}x{visual.height}:r={visual.fps}:"
            f"d={total_duration:.3f}"
        )
        input_args = ["-f", "lavfi", "-i", source]
        veil = ""

    filter_graph = (
        f"{veil}"
        f"scale={visual.width}:{visual.height}:"
        "force_original_aspect_ratio=increase,"
        f"crop={visual.width}:{visual.height},setsar=1,"
        f"drawbox=x=70:y=260:w={visual.width - 140}:"
        f"h={visual.height - 520}:color={_color(visual.panel_color)}:t=fill,"
        f"drawbox=x=70:y=260:w={visual.width - 140}:h=3:"
        f"color={_color(visual.accent_color)}:t=fill,"
        f"drawbox=x=70:y={visual.height - 263}:"
        f"w={visual.width - 140}:h=3:"
        f"color={_color(visual.accent_color)}:t=fill,"
        "zoompan=z='1+0.00003*on':"
        "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d=1:s={visual.width}x{visual.height}:fps={visual.fps},"
        f"ass={captions_path.name}"
    )
    command = [
        "ffmpeg", "-y",
        *input_args,
        "-i", str(audio_path),
    ]
    if music_path and music_config:
        command.extend(["-stream_loop", "-1", "-i", str(music_path)])
        music_filter = (
            f"[2:a]atrim=duration={total_duration:.3f},"
            f"volume={music_config.volume}[music];"
            f"[music][1:a]sidechaincompress="
            f"threshold={music_config.duck_threshold}:"
            f"ratio={music_config.duck_ratio}:attack=20:release=250[ducked];"
        )
        fades = music_config.fade_seconds
        if fades > 0:
            fade_length = min(fades, total_duration / 2)
            fade_start = max(0.0, total_duration - fade_length)
            music_filter += (
                f"[ducked]afade=t=in:st=0:d={fade_length:.3f},"
                f"afade=t=out:st={fade_start:.3f}:"
                f"d={fade_length:.3f}[musicout];"
            )
        else:
            music_filter += "[ducked]anull[musicout];"
        music_filter += (
            f"[1:a]apad=pad_dur={visual.final_silence},"
            f"atrim=duration={total_duration:.3f}[voice];"
            "[voice][musicout]amix=inputs=2:duration=first[aout]"
        )
        command.extend([
            "-filter_complex", music_filter,
            "-map", "0:v:0",
            "-map", "[aout]",
        ])
    else:
        command.extend([
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-af", f"apad=pad_dur={visual.final_silence}",
        ])
    command.extend([
        "-vf", filter_graph,
        "-t", f"{total_duration:.3f}",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        str(output_path),
    ])
    _run_ffmpeg(command, working_dir)
