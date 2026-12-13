"""Preparazione della voce e dei tempi per lo stile Remotion."""

import asyncio
from dataclasses import dataclass
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unicodedata

import edge_tts

from shortsfactory.config import VoiceConfig


COMPONENTS = {
    "GridBackground",
    "CaptionTrack",
    "Timeline",
    "FolderTree",
    "HubDiagram",
    "Checklist",
    "CodeBox",
    "PolaroidBoard",
    "LayeredCards",
    "ProfileCTA",
    "UICard",
    "SegmentedControl",
    "ProgressBar",
    "Badge",
    "Cursor",
}

_TOKEN_PATTERN = re.compile(r"\*([^*]+)\*([,.;:!?]+)?|([^\s*]+)")
_WORD_PATTERN = re.compile(r"[^\W_]+(?:['’][^\W_]+)*", re.UNICODE)
_SENTENCE_END = re.compile(r"""[.!?]["'’)\]]*$""")


@dataclass(frozen=True)
class Scene:
    """Un capitolo del video, letto dal file scenes.json."""

    title: str
    narration: str
    component: str
    props: dict


@dataclass(frozen=True)
class NarrationWord:
    """Parola pronunciata e metadati associati alla sua scena."""

    text: str
    key: bool
    chapter: int
    sentence: int


def parse_scenes(text: str) -> list[Scene]:
    """Controlla il JSON e restituisce capitoli utilizzabili dalla voce."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Il file scenes.json non è JSON valido: {error}"
        ) from error

    if not isinstance(data, list) or not data:
        raise ValueError(
            "scenes.json deve contenere una lista non vuota di capitoli."
        )

    scenes = []
    for index, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Il capitolo {index} deve essere un oggetto JSON.")
        title = item.get("title")
        narration = item.get("narration")
        component = item.get("component")
        if "props" not in item:
            raise ValueError(f"Il capitolo {index} deve includere props.")
        props = item["props"]
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f"Il capitolo {index} deve avere un titolo.")
        if not isinstance(narration, str) or not narration.strip():
            raise ValueError(
                f"Il capitolo {index} deve avere il testo narration."
            )
        if not isinstance(component, str) or component not in COMPONENTS:
            allowed = ", ".join(sorted(COMPONENTS))
            raise ValueError(
                f"Componente non valido nel capitolo {index}. "
                f"Valori ammessi: {allowed}."
            )
        if not isinstance(props, dict):
            raise ValueError(
                f"props nel capitolo {index} deve essere un oggetto JSON."
            )
        if narration.count("*") % 2:
            raise ValueError(
                f"Il capitolo {index} contiene un asterisco senza "
                "corrispondenza; racchiudi le parole chiave tra *asterischi*."
            )
        if not _narration_words(narration):
            raise ValueError(
                f"Il capitolo {index} non contiene parole da pronunciare."
            )
        scenes.append(
            Scene(
                title=title.strip(),
                narration=narration.strip(),
                component=component,
                props=props,
            )
        )
    return scenes


def load_scenes(path: Path) -> list[Scene]:
    """Legge scenes.json e indica in italiano come correggere gli errori."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise ValueError(
            f"Non trovo '{path}'. Crea il file scenes.json nella cartella "
            "del video e riprova."
        ) from error
    return parse_scenes(text)


def _narration_words(text: str) -> list[tuple[str, bool, int]]:
    """Rimuove gli asterischi e conserva frase e parole evidenziate."""
    words: list[tuple[str, bool, int]] = []
    sentence = 1
    for match in _TOKEN_PATTERN.finditer(text):
        emphasized = match.group(1) is not None
        segment = match.group(1) if emphasized else match.group(3)
        trailing_punctuation = match.group(2) or ""
        if segment is None:
            continue
        segment_words = []
        for word_match in _WORD_PATTERN.finditer(segment):
            word = word_match.group(0)
            # Include la punteggiatura finale della parola nel testo visuale.
            following = segment[word_match.end():]
            punctuation = re.match(r"""^[,.;:!?]+""", following)
            if punctuation:
                word += punctuation.group(0)
            segment_words.append(word)
        if segment_words and trailing_punctuation:
            segment_words[-1] += trailing_punctuation
        for word in segment_words:
            words.append((word, emphasized, sentence))
            if _SENTENCE_END.search(word):
                sentence += 1
    return words


def _canonical_word(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return "".join(character for character in normalized if character.isalnum())


def build_timing_data(
    scenes: list[Scene],
    boundaries: list[dict],
    duration: float,
    video_id: str,
    voice: str,
    language: str,
) -> dict:
    """Abbina ogni WordBoundary alla parola e alla scena del copione."""
    expected: list[NarrationWord] = []
    chapter_ranges: list[tuple[int, int]] = []
    for chapter, scene in enumerate(scenes, start=1):
        start = len(expected)
        expected.extend(
            NarrationWord(word, key, chapter, sentence)
            for word, key, sentence in _narration_words(scene.narration)
        )
        chapter_ranges.append((start, len(expected)))

    word_events = [
        event for event in boundaries
        if event.get("type") == "WordBoundary"
    ]
    if len(word_events) != len(expected):
        raise ValueError(
            "edge-tts ha restituito un numero di WordBoundary diverso "
            f"dal copione ({len(word_events)} eventi, {len(expected)} parole). "
            "Controlla che il testo non contenga abbreviazioni o simboli "
            "non pronunciati."
        )

    words = []
    for index, (source, event) in enumerate(zip(expected, word_events)):
        if not isinstance(event.get("text"), str):
            raise ValueError("Un evento WordBoundary non contiene il testo.")
        if _canonical_word(event["text"]) != _canonical_word(source.text):
            raise ValueError(
                "Non riesco ad allineare la voce al copione alla parola "
                f"{index + 1}: attesa '{source.text}', ricevuta "
                f"'{event['text']}'."
            )
        try:
            start = int(event["offset"]) / 10_000_000
            end = (
                int(event["offset"]) + int(event["duration"])
            ) / 10_000_000
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(
                "edge-tts ha restituito tempi WordBoundary non validi."
            ) from error
        words.append(
            {
                "text": source.text,
                "start": round(start, 4),
                "end": round(end, 4),
                "chapter": source.chapter,
                "sentence": source.sentence,
                "key": source.key,
            }
        )

    chapters = []
    for index, (scene, (start, end)) in enumerate(
        zip(scenes, chapter_ranges), start=1
    ):
        chapters.append(
            {
                "index": index,
                "title": scene.title,
                "component": scene.component,
                "start": words[start]["start"],
                "end": words[end - 1]["end"],
            }
        )

    return {
        "format_version": 1,
        "video": video_id,
        "voice": voice,
        "language": language,
        "duration": round(duration, 4),
        "chapters": chapters,
        "words": words,
    }


async def _stream_voice(
    scenes: list[Scene],
    output: Path,
    voice: VoiceConfig,
) -> list[dict]:
    narration = " ".join(
        " ".join(word for word, _, _ in _narration_words(scene.narration))
        for scene in scenes
    )
    communicate = edge_tts.Communicate(
        narration,
        voice.voice,
        rate=voice.rate,
        pitch=voice.pitch,
        boundary="WordBoundary",
    )
    boundaries = []
    try:
        with output.open("wb") as audio_file:
            async for message in communicate.stream():
                if message["type"] == "audio":
                    audio_file.write(message["data"])
                elif message["type"] == "WordBoundary":
                    boundaries.append(message)
    except Exception as error:
        raise RuntimeError(
            "Non riesco a generare la voce con edge-tts. Controlla la "
            "connessione Internet e riprova. Dettaglio: "
            f"{error}"
        ) from error
    if not boundaries:
        raise RuntimeError(
            "edge-tts non ha restituito eventi WordBoundary. Aggiorna "
            "edge-tts con 'python -m pip install --upgrade edge-tts' "
            "e riprova."
        )
    return boundaries


def _probe_duration(path: Path) -> float:
    if shutil.which("ffprobe") is None:
        raise RuntimeError(
            "FFprobe non è installato o non è nel PATH. Installa FFmpeg, "
            "riapri il terminale e riprova."
        )
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        return float(result.stdout.strip())
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        raise RuntimeError(
            f"Non riesco a leggere la durata dell'audio '{path}'. "
            "Verifica l'installazione di FFprobe."
        ) from error


def prepare_video_assets(
    video_id: str,
    project: Path,
    voice: VoiceConfig,
    min_duration: float,
    max_duration: float,
) -> dict:
    """Genera voice.mp3 e timings.json per un video Remotion."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", video_id):
        raise ValueError(
            "L'ID video può contenere solo lettere, numeri, trattini "
            "e underscore."
        )
    public_dir = project / "remotion" / "public" / video_id
    scenes_path = public_dir / "scenes.json"
    scenes = load_scenes(scenes_path)
    if shutil.which("ffprobe") is None:
        raise RuntimeError(
            "FFprobe non è installato o non è nel PATH. Installa FFmpeg, "
            "riapri il terminale e riprova."
        )

    temp_root = project / "temp"
    temp_root.mkdir(parents=True, exist_ok=True)
    public_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix=f"ui_{video_id}_",
        dir=temp_root,
    ) as temporary:
        temp_dir = Path(temporary)
        audio_temp = temp_dir / "voice.mp3"
        boundaries = asyncio.run(_stream_voice(scenes, audio_temp, voice))
        duration = _probe_duration(audio_temp)
        if not min_duration <= duration <= max_duration:
            raise ValueError(
                f"La voce dura {duration:.1f} secondi; per questo stile "
                f"il video deve durare tra {min_duration:g} e "
                f"{max_duration:g} secondi. Modifica il copione e riprova."
            )
        timings = build_timing_data(
            scenes,
            boundaries,
            duration,
            video_id,
            voice.voice,
            voice.language,
        )
        timings_temp = temp_dir / "timings.json"
        timings_temp.write_text(
            json.dumps(timings, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        audio_temp.replace(public_dir / "voice.mp3")
        timings_temp.replace(public_dir / "timings.json")
    return timings
