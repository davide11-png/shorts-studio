"""Parser semplice per i copioni salvati in scripts/shorts.txt."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ShortScript:
    title: str
    phrases: tuple[str, ...]


def parse_scripts(text: str) -> list[ShortScript]:
    """Legge blocchi separati da --- e accetta un titolo # facoltativo."""
    scripts: list[ShortScript] = []
    blocks: list[list[str]] = [[]]

    for line in text.splitlines():
        if line.strip() == "---":
            blocks.append([])
        elif line.strip():
            blocks[-1].append(line.strip())

    for block_number, lines in enumerate(blocks, start=1):
        if not lines:
            continue
        title = ""
        if lines[0].startswith("# "):
            title = lines.pop(0)[2:].strip()
        phrases = tuple(line for line in lines if line)
        if not phrases:
            raise ValueError(
                f"Blocco {block_number}: inserisci almeno una frase "
                "dopo il titolo."
            )
        scripts.append(ShortScript(title=title, phrases=phrases))

    if not scripts:
        raise ValueError("Il file degli script non contiene nessun copione.")
    return scripts


def load_scripts(path: Path) -> list[ShortScript]:
    """Legge il file degli script in UTF-8."""
    try:
        return parse_scripts(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise ValueError(
            f"Non riesco a leggere '{path}'. Verifica che il file esista "
            "e che sia salvato in UTF-8."
        ) from error
