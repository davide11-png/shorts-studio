"""Generazione e pulizia della voce narrante."""

import asyncio
from dataclasses import dataclass
from pathlib import Path
import subprocess
import warnings

import aiohttp
import edge_tts

from shortsfactory.config import VoiceConfig


@dataclass(frozen=True)
class WordTiming:
    text: str
    start: float
    end: float


@dataclass(frozen=True)
class VoiceResult:
    path: Path
    duration: float
    word_timings: tuple[WordTiming, ...]


async def _create_speech(
    text: str,
    raw_path: Path,
    config: VoiceConfig,
    boundary: str,
) -> tuple[WordTiming, ...]:
    """Salva l'audio e, se richiesto, raccoglie gli eventi WordBoundary."""
    communicate = edge_tts.Communicate(
        text,
        config.voice,
        rate=config.rate,
        pitch=config.pitch,
        boundary=boundary,
    )
    timings: list[WordTiming] = []
    with raw_path.open("wb") as audio_file:
        async for message in communicate.stream():
            if message["type"] == "audio":
                audio_file.write(message["data"])
            elif message["type"] == "WordBoundary":
                start = int(message["offset"]) / 10_000_000
                end = start + int(message["duration"]) / 10_000_000
                word = str(message["text"]).strip()
                if word:
                    timings.append(WordTiming(word, start, end))
    return tuple(timings)


async def _create_speech_with_fallback(
    text: str,
    raw_path: Path,
    config: VoiceConfig,
) -> tuple[WordTiming, ...]:
    try:
        return await _create_speech(
            text, raw_path, config, boundary="WordBoundary"
        )
    except (aiohttp.ClientConnectionError, asyncio.TimeoutError) as error:
        raise RuntimeError(
            "Non riesco a raggiungere il servizio vocale online. "
            "Controlla la connessione Internet e riprova."
        ) from error
    except Exception as error:
        warnings.warn(
            "edge-tts non ha fornito WordBoundary; riprovo l'audio senza "
            f"sincronizzazione parola per parola ({error}).",
            UserWarning,
        )
        return await _create_speech(
            text, raw_path, config, boundary="SentenceBoundary"
        )


def _audio_duration(path: Path) -> float:
    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return float(result.stdout.strip())


def generate_voice(
    phrases: tuple[str, ...],
    raw_path: Path,
    clean_path: Path,
    config: VoiceConfig,
) -> VoiceResult:
    """Crea MP3 con edge-tts e applica la pulizia audio già usata."""
    timings = asyncio.run(
        _create_speech_with_fallback(
            " ".join(phrases), raw_path, config
        )
    )
    result = subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(raw_path),
            "-af",
            "highpass=f=70,"
            "equalizer=f=120:t=q:w=1:g=2,"
            "acompressor=threshold=-20dB:ratio=2.5:"
            "attack=10:release=120:makeup=2,"
            "alimiter=limit=0.95",
            str(clean_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        details = "\n".join(result.stderr.strip().splitlines()[-10:])
        raise RuntimeError(
            "FFmpeg non è riuscito a pulire la traccia vocale. "
            f"Dettagli:\n{details}"
        )
    return VoiceResult(
        path=clean_path,
        duration=_audio_duration(clean_path),
        word_timings=timings,
    )
