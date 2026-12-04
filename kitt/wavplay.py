"""WAV-Datei mit eigener Lautstärke abspielen (Ansagen, Hupe, Effekte), nicht-blockierend über pw-play oder aplay.

Die Lautstärke wird in die Samples gerechnet (skalierte Kopie im Arbeitsspeicher-Dateisystem), nicht dem Abspielprogramm
überlassen: `pw-play -P media.volume=...` hat nie gewirkt (pw-cat kennt die Eigenschaft nicht), deshalb liefen alle
Ansagen mit voller Lautstärke, egal was in settings.toml [volume] stand. aplay hat gar keinen Lautstärkeschalter.
"""
from __future__ import annotations

import logging
import os
import shutil
import subprocess
import tempfile
import time
import wave
from pathlib import Path

import numpy as np

log = logging.getLogger("wavplay")
_TMP: Path | None = None
KEEP_S = 120.0          # skalierte Kopien bleiben so lange liegen (länger als jede Ansage)


def _tmp_dir() -> Path:
    global _TMP
    if _TMP is None:
        base = Path("/dev/shm") if os.access("/dev/shm", os.W_OK) else Path(tempfile.gettempdir())
        _TMP = base / f"kitt-wav-{os.getuid()}"
        _TMP.mkdir(parents=True, exist_ok=True)
    return _TMP


def _cleanup(d: Path) -> None:
    now = time.time()
    for f in d.glob("*.wav"):
        try:
            if now - f.stat().st_mtime > KEEP_S:
                f.unlink()
        except OSError:
            pass


def scaled_copy(path: Path, vol: float) -> Path:
    """Kopie der WAV-Datei mit Lautstärke vol (0..2); bei vol ~ 1 oder unbekanntem Format die Datei selbst."""
    vol = min(2.0, max(0.0, float(vol)))
    if abs(vol - 1.0) < 0.02:
        return path
    try:
        with wave.open(str(path), "rb") as w:
            params = w.getparams()
            raw = w.readframes(params.nframes)
        if params.sampwidth != 2:                       # nur 16 Bit (alles, was Piper und sfx_build schreiben)
            return path
        pcm = np.frombuffer(raw, dtype="<i2").astype(np.float32) * vol
        out = np.clip(pcm, -32768, 32767).astype("<i2").tobytes()
        d = _tmp_dir()
        _cleanup(d)
        dst = d / f"{path.stem}_{int(vol * 100):03d}_{os.getpid()}_{int(time.monotonic() * 1000) % 100000}.wav"
        with wave.open(str(dst), "wb") as w:
            w.setparams(params)
            w.writeframes(out)
        return dst
    except Exception as exc:
        log.warning("Lautstärke für %s nicht gesetzt (%s), spiele unverändert", path.name, exc)
        return path


def popen(path: Path, vol: float = 1.0, target: str = "") -> subprocess.Popen | None:
    """Spielt die Datei mit Lautstärke vol ab; None, wenn kein Abspielprogramm da ist."""
    if vol <= 0.005:
        return None                                     # stumm: gar nicht erst starten
    p = scaled_copy(Path(path), vol)
    if shutil.which("pw-play"):
        cmd = ["pw-play"] + (["--target", target] if target else []) + [str(p)]
    elif shutil.which("aplay"):
        cmd = ["aplay", "-q", str(p)]
    else:
        log.warning("Kein Abspielprogramm (pw-play/aplay)")
        return None
    return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
