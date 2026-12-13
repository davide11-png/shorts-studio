"""Punto di ingresso della fabbrica di Shorts."""

import argparse
import random
from pathlib import Path
import re
import tempfile
import unicodedata
import warnings

from shortsfactory.config import load_config
from shortsfactory.scripts import load_scripts
from shortsfactory.subtitles import create_ass
from shortsfactory.video import (
    check_ffmpeg,
    choose_font,
    find_backgrounds,
    find_music,
    render_video,
)
from shortsfactory.voice import generate_voice


PROJECT = Path(__file__).resolve().parent


def _slug(text: str) -> str:
    """Crea un nome file breve e leggibile anche da Windows."""
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", ascii_text).strip("_").lower()
    return slug[:48] or "short"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Genera Shorts verticali partendo da scripts/shorts.txt."
    )
    parser.add_argument(
        "--only",
        type=int,
        metavar="N",
        help="genera solo il copione numero N, contando da 1",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="controlla configurazione e copioni senza creare video",
    )
    args = parser.parse_args()

    try:
        config = load_config(PROJECT / "config.toml")
        scripts = load_scripts(PROJECT / "scripts" / "shorts.txt")
    except ValueError as error:
        parser.error(str(error))

    if args.only is not None:
        if args.only < 1 or args.only > len(scripts):
            parser.error(
                f"--only deve essere tra 1 e {len(scripts)}."
            )
        selected = [(args.only, scripts[args.only - 1])]
    else:
        selected = list(enumerate(scripts, start=1))

    print(f"Configurazione caricata: voce {config.voice.voice}")
    print(f"Copioni validi: {len(scripts)}")
    if args.dry_run:
        for number, script in selected:
            title = script.title or script.phrases[0]
            output_name = f"{number:02d}_{_slug(title)}.mp4"
            print(
                f"{number:02d}: {output_name} "
                f"({len(script.phrases)} frasi) — nessun video creato."
            )
        return 0

    try:
        check_ffmpeg()
        visual = choose_font(config.visual)
    except (RuntimeError, OSError) as error:
        parser.error(str(error))

    output_dir = PROJECT / "output"
    temp_dir = PROJECT / "temp"
    output_dir.mkdir(parents=True, exist_ok=True)
    temp_dir.mkdir(parents=True, exist_ok=True)
    backgrounds = find_backgrounds(PROJECT)
    music_tracks = find_music(PROJECT)
    if not backgrounds:
        print(
            "Nessun video in assets/backgrounds/: userò lo sfondo nero "
            "configurato."
        )
    if not music_tracks:
        print(
            "Nessuna traccia in assets/music/: userò solo la voce narrante."
        )

    failures: list[tuple[int, str, str]] = []
    for number, script in selected:
        title = script.title or script.phrases[0]
        output_path = output_dir / f"{number:02d}_{_slug(title)}.mp4"
        print(f"\n[{number:02d}/{len(scripts):02d}] Creo {output_path.name}...")
        try:
            with tempfile.TemporaryDirectory(
                prefix=f"short_{number:02d}_",
                dir=temp_dir,
            ) as temporary:
                work = Path(temporary)
                raw_audio = work / "voice_raw.mp3"
                voice_audio = work / "voice.mp3"
                subtitles = work / "captions.ass"
                rendered_video = work / "rendered.mp4"
                voice = generate_voice(
                    script.phrases,
                    raw_audio,
                    voice_audio,
                    config.voice,
                )
                if not voice.word_timings:
                    warnings.warn(
                        "WordBoundary non disponibile per questo Short; "
                        "uso la stima dei tempi per frase.",
                        UserWarning,
                    )
                create_ass(
                    subtitles,
                    script,
                    voice.duration,
                    visual,
                    voice.word_timings,
                )
                background = (
                    random.choice(backgrounds) if backgrounds else None
                )
                music = random.choice(music_tracks) if music_tracks else None
                render_video(
                    voice_audio,
                    subtitles,
                    rendered_video,
                    work,
                    voice.duration,
                    visual,
                    background,
                    music,
                    config.music if music else None,
                )
                rendered_video.replace(output_path)
            print(f"Video salvato: {output_path}")
        except Exception as error:
            message = str(error).strip() or error.__class__.__name__
            failures.append((number, output_path.name, message))
            print(f"ERRORE in {output_path.name}: {message}")

    if failures:
        print(f"\nCompletato con {len(failures)} errore/i:")
        for number, filename, message in failures:
            print(f"- Short {number:02d} ({filename}): {message}")
        return 1
    print(f"\nCompletato: {len(selected)} Short creati in '{output_dir}'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
