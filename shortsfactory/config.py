"""Lettura e controlli della configurazione TOML."""

from dataclasses import dataclass
from pathlib import Path
import sys

if sys.version_info >= (3, 11):
    import tomllib
else:  # Python 3.10
    import tomli as tomllib


@dataclass(frozen=True)
class VoiceConfig:
    language: str
    voice: str
    rate: str
    pitch: str


@dataclass(frozen=True)
class VisualConfig:
    width: int
    height: int
    fps: int
    background_color: str
    panel_color: str
    accent_color: str
    text_color: str
    font: str
    fallback_font: str
    title: str
    footer: str
    background_opacity: float
    final_silence: float


@dataclass(frozen=True)
class MusicConfig:
    volume: float
    fade_seconds: float
    duck_threshold: float
    duck_ratio: float


@dataclass(frozen=True)
class UiExplainerConfig:
    min_duration_seconds: float
    max_duration_seconds: float


@dataclass(frozen=True)
class FactoryConfig:
    voice: VoiceConfig
    visual: VisualConfig
    music: MusicConfig
    ui_explainer: UiExplainerConfig


def load_config(path: Path) -> FactoryConfig:
    """Carica la configurazione e segnala campi o valori non validi."""
    try:
        with path.open("rb") as file:
            data = tomllib.load(file)
        voice = VoiceConfig(**data["voice"])
        visual = VisualConfig(**data["visual"])
        music = MusicConfig(**data["music"])
        ui_explainer = UiExplainerConfig(**data["ui_explainer"])
    except (OSError, KeyError, TypeError, ValueError) as error:
        raise ValueError(
            f"Configurazione non valida in '{path}': {error}. "
            "Controlla che il file config.toml contenga tutte le sezioni."
        ) from error

    for name in (
        "background_color",
        "panel_color",
        "accent_color",
        "text_color",
    ):
        color = getattr(visual, name)
        if len(color) != 7 or not color.startswith("#"):
            raise ValueError(
                f"Il colore visual.{name} deve essere nel formato #RRGGBB."
            )
        try:
            int(color[1:], 16)
        except ValueError as error:
            raise ValueError(
                f"Il colore visual.{name} non è un esadecimale valido."
            ) from error

    if visual.width <= 0 or visual.height <= 0 or visual.fps <= 0:
        raise ValueError("Larghezza, altezza e FPS devono essere positivi.")
    if not voice.language or not voice.voice.startswith(voice.language + "-"):
        raise ValueError(
            "voice.voice deve iniziare con il codice impostato in "
            "voice.language, per esempio en-US-AndrewNeural."
        )
    if not 0 <= visual.background_opacity <= 1:
        raise ValueError("visual.background_opacity deve essere tra 0 e 1.")
    if visual.final_silence < 0:
        raise ValueError("visual.final_silence non può essere negativa.")
    if not 0 <= music.volume <= 1:
        raise ValueError("music.volume deve essere tra 0 e 1.")
    if music.fade_seconds < 0:
        raise ValueError("music.fade_seconds non può essere negativa.")
    if music.duck_threshold <= 0 or music.duck_ratio < 1:
        raise ValueError(
            "music.duck_threshold deve essere positivo e music.duck_ratio "
            "almeno 1."
        )
    if (
        ui_explainer.min_duration_seconds <= 0
        or ui_explainer.max_duration_seconds
        < ui_explainer.min_duration_seconds
    ):
        raise ValueError(
            "La durata massima UI Explainer deve essere maggiore o uguale "
            "alla durata minima, entrambe positive."
        )
    return FactoryConfig(
        voice=voice,
        visual=visual,
        music=music,
        ui_explainer=ui_explainer,
    )
