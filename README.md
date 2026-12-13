# Shorts Studio

Shorts Studio genera video verticali in serie a partire da copioni testuali.
Usa Python, FFmpeg e `edge-tts`, senza chiavi API o API a pagamento. I video
mantengono il fondale nero, il riquadro scuro, le linee oro e i sottotitoli
color crema in font serif; puoi aggiungere clip e musica tuoi.

## Requisiti

- Python 3.10 o successivo
- FFmpeg con FFprobe nel `PATH`
- Connessione Internet durante la generazione della voce con `edge-tts`

`edge-tts` è un client gratuito e open source, ma richiede il servizio vocale
online di Microsoft. Le condizioni del servizio possono cambiare: controllale
prima di usare le voci per contenuti commerciali.

## Installazione su Windows

1. Installa Python 3 dal [sito ufficiale](https://www.python.org/downloads/).
   Nell'installer seleziona **Add Python to PATH**.
2. Installa FFmpeg. Se hai WinGet, apri PowerShell e usa:

   ```powershell
   winget install --id Gyan.FFmpeg.Shared -e
   ```

3. Chiudi e riapri il terminale. Dalla cartella del progetto esegui:

   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   python -m pip install -r requirements.txt
   ffmpeg -version
   ffprobe -version
   ```

## Installazione su macOS

1. Installa Python 3 dal [sito ufficiale](https://www.python.org/downloads/)
   oppure con Homebrew.
2. Installa FFmpeg con Homebrew:

   ```bash
   brew install ffmpeg
   ```

3. Dalla cartella del progetto crea l'ambiente e installa i pacchetti:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ffmpeg -version
   ffprobe -version
   ```

Se `python` non è disponibile su macOS, usa `python3` al suo posto.

## Copioni

Modifica `scripts/shorts.txt`: ogni riga non vuota è una frase pronunciata;
separa i video con una riga `---`. Un titolo facoltativo si scrive all'inizio
del blocco con `# `:

```text
# Keep the promise
You do not need more motivation.
Keep one small promise today.
Then do it again tomorrow.
---
# Quiet discipline
Discipline is not loud.
It is the choice you make when nobody is watching.
```

I copioni d'esempio sono in inglese. Puoi scriverli in altre lingue e scegliere
la voce corrispondente in `config.toml`.

## Uso

Controlla i copioni e i nomi dei file senza creare video:

```bash
python factory.py --dry-run
```

Genera tutti i video:

```bash
python factory.py
```

Genera solo il secondo copione:

```bash
python factory.py --only 2
```

I video finiscono in `output/`, con nomi ordinati come
`01_keep_the_promise.mp4`. Anche `python make_short.py` inoltra alla nuova
fabbrica per mantenere compatibilità con il vecchio comando.

### Nuovo stile Remotion: fase 1

Lo stile `ui-explainer` è separato dal generatore `luxury`. Ogni video ha il
suo file `remotion/public/<ID>/scenes.json`; le parole importanti si
delimitano con asterischi, ad esempio `Start with *one habit*.` Il parser
controlla titoli, narrazione, componenti e proprietà.

Controlla il copione senza contattare il servizio vocale:

```powershell
python factory.py --style ui-explainer --video 01 --dry-run
```

Genera voce inglese e tempi reali parola-per-parola:

```powershell
python factory.py --style ui-explainer --video 01
```

Questa prima fase salva `voice.mp3` e `timings.json` accanto al copione.
Il rendering finale da Remotion verrà collegato nelle fasi successive.
Servono una connessione Internet e FFprobe; i file audio e i tempi generati
sono locali e non vengono aggiunti a Git.

## Configurazione

`config.toml` contiene lingua e nome della voce, velocità, tono, dimensioni
verticali, colori, font serif, intestazione, piè di pagina, opacità del velo,
silenzio finale e impostazioni della musica. Per passare alla voce italiana
modifica la sezione `[voice]`:

```toml
language = "it-IT"
voice = "it-IT-DiegoNeural"
```

Per tornare all'esempio inglese:

```toml
language = "en-US"
voice = "en-US-AndrewNeural"
```

La fabbrica controlla FFmpeg e FFprobe prima di generare. Se il font scelto non
è installato, avvisa e usa il font alternativo configurato.

### Filmati di sfondo e musica

- Copia clip `.mp4` autorizzate in `assets/backgrounds/`. A ogni Short ne
  verrà scelta una a caso, ritagliata in verticale e scurita in base a
  `visual.background_opacity` in `config.toml`.
- Copia tracce `.mp3`, `.wav`, `.m4a`, `.aac`, `.ogg`, `.flac` o `.opus` in
  `assets/music/`. La musica viene abbassata sotto la voce, attenuata durante
  il parlato e sfumata all'inizio e alla fine. Il volume e la durata delle
  dissolvenze si regolano in `[music]`.
- Se le cartelle sono vuote, vengono usati lo sfondo nero e la sola voce.

Usa solo filmati e musica che hai il diritto di pubblicare. Questi file non
vengono inclusi nel repository.

## Test

Con l'ambiente virtuale attivo:

```bash
python -m pytest
```

## Problemi comuni

- **`ffmpeg` o `ffprobe` non trovato:** installa FFmpeg, chiudi e riapri il
  terminale e verifica entrambi con `-version`.
- **Errore durante la voce:** controlla la connessione Internet e che la voce
  indicata in `config.toml` esista per la lingua scelta.
- **Sottotitoli stimati:** il servizio non ha restituito WordBoundary; la
  fabbrica avvisa e usa una stima proporzionale alla lunghezza delle frasi.
- **Font diverso:** installa il font configurato oppure cambia `font` e
  `fallback_font` in `config.toml`.
- **Un copione non genera:** la fabbrica passa al successivo e riporta il
  dettaglio degli errori alla fine. I file temporanei vengono rimossi anche
  quando un singolo Short fallisce.