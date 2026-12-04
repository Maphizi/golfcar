"""Zweiter Drehknopf -> Musiklautstärke.

Läuft mpv mit --input-ipc-server=/tmp/mpv.sock (scripts/music.sh), regelt der Knopf nur den mpv-Stream. Ohne mpv
(Musik vom Handy: Spotify Connect, AirPlay, Bluetooth) regelt er den ganzen Ausgang über wpctl (Standard-Sink); die
Stimme folgt dann mit, der Stimmenknopf regelt sie relativ dazu. Der Knopf kann drei Dinge liefern, alle werden erkannt:
  - Consumer-Tasten KEY_VOLUMEUP/KEY_VOLUMEDOWN (Tastatur-Interface des PXN)
  - Dreh-Schritte REL_MISC/REL_DIAL/REL_WHEEL (relativ), wenn [music].rel = true
  - eine ABS-Achse, wenn [music].axis gesetzt ist (absolut 0..100 %)
Erscheint der Knopf als Tasten (zwei BTN-Codes), in config/keymap.toml action = "music_up" / "music_down" belegen.

Druck auf den Knopf wechselt, WAS er regelt: Musik <-> Stimme (alle Sprecher: Ansagen, HAL, KITT, BIBO). Im Stimmen-Modus
schreibt er den Faktor nach logs/voice_volume.txt (den lesen die Sprecher vor jedem Satz). Der Druck kommt als Taste aus
[music].toggle_keys (Standard KEY_MUTE, die Taste eines Lautstärkeknopfs) oder als keymap-Aktion "knob_toggle" (BTN-Code).
Jede Änderung geht an on_change(art, ziel, text) -> Launcher: Anzeige im laufenden Modus und Hörprobe der Stimme.
"""
from __future__ import annotations

import json
import logging
import select
import socket
import subprocess
import threading
import time

import evdev
from evdev import ecodes

from launcher.volume_knob import REL_CODES, VOICE_FILE, RelDecoder

log = logging.getLogger("music")
DEVICE_NAME = "PXN"


class MusicKnob(threading.Thread):
    def __init__(self, cfg: dict | None = None):
        super().__init__(name="music-knob", daemon=True)
        cfg = cfg or {}
        self._stop = threading.Event()
        self.sock_path = str(cfg.get("socket", "/tmp/mpv.sock"))
        self.step = int(cfg.get("step", 5))
        self.use_rel = bool(cfg.get("rel", False))
        self.axis = ecodes.ecodes.get(str(cfg.get("axis", "")), None)
        self.max_pct = int(cfg.get("max_percent", 100))
        self.last_abs = -1
        self.last_abs_t = 0.0
        self.sent = 0
        # Druck auf den Knopf: Musik <-> Stimme
        self.target = "music"
        self.toggle_keys = {ecodes.ecodes[k] for k in cfg.get("toggle_keys", ["KEY_MUTE"]) if k in ecodes.ecodes}
        self.voice_step = int(cfg.get("voice_step", 10))
        self.voice_max = int(cfg.get("voice_max_percent", 200))
        self.voice_timeout = float(cfg.get("voice_timeout", 0))      # s ohne Drehen, dann zurück zur Musik (0 = bleibt)
        self.voice_pct = self._read_voice()
        self.voice_last = 0.0
        self.on_change = None                    # Callback(art "toggle"|"step", ziel "music"|"voice", Anzeigetext)
        self._unknown: set[int] = set()
        self._lock = threading.Lock()

    def stop(self) -> None:
        self._stop.set()

    def run(self) -> None:
        try:
            while not self._stop.is_set():
                devs = self._find()
                if not devs:
                    time.sleep(3)
                    continue
                log.info("Musikknopf: lese %s", ", ".join(d.name for d in devs))
                self._loop(devs)
                for d in devs:
                    d.close()
        except Exception as exc:
            log.warning("Musikknopf beendet: %s", exc)

    def _find(self) -> list[evdev.InputDevice]:
        out = []
        for path in evdev.list_devices():
            try:
                d = evdev.InputDevice(path)
                caps = d.capabilities()
                keys = caps.get(ecodes.EV_KEY, [])
                has_vol = ecodes.KEY_VOLUMEUP in keys or ecodes.KEY_VOLUMEDOWN in keys or bool(self.toggle_keys & set(keys))
                has_rel = self.use_rel and bool(REL_CODES & set(caps.get(ecodes.EV_REL, [])))
                has_abs = self.axis is not None and any(c == self.axis for c, _ in caps.get(ecodes.EV_ABS, []))
                if DEVICE_NAME in d.name and (has_vol or has_rel or has_abs):
                    out.append(d)
                else:
                    d.close()
            except Exception:
                pass
        return out

    def _loop(self, devs: list[evdev.InputDevice]) -> None:
        info = {}
        dec = RelDecoder("Musikknopf")
        for d in devs:
            for code, ai in d.capabilities(absinfo=True).get(ecodes.EV_ABS, []):
                if isinstance(ai, evdev.AbsInfo):
                    info[code] = ai
        while not self._stop.is_set():
            r, _, _ = select.select([d.fd for d in devs], [], [], 0.3)
            for d in devs:
                if d.fd not in r:
                    continue
                try:
                    for ev in d.read():
                        if ev.type == ecodes.EV_KEY and ev.value == 1:
                            if ev.code == ecodes.KEY_VOLUMEUP:
                                self.nudge(1)
                            elif ev.code == ecodes.KEY_VOLUMEDOWN:
                                self.nudge(-1)
                            elif ev.code in self.toggle_keys:
                                self.toggle(from_mute=ev.code == ecodes.KEY_MUTE)
                            elif ev.code not in self._unknown and len(self._unknown) < 40 and \
                                    ev.code not in (ecodes.KEY_NEXTSONG, ecodes.KEY_PREVIOUSSONG):
                                self._unknown.add(ev.code)        # einmal je Code: so findet man die Taste des Knopfdrucks
                                log.info("Musikknopf: Taste %s (code %d) auf %s ohne Funktion (Umschalter Musik/Stimme: "
                                         "[music].toggle_keys)", ecodes.KEY.get(ev.code, "?"), ev.code, d.name)
                        elif ev.type == ecodes.EV_REL and ev.code in REL_CODES and self.use_rel:
                            n = dec.step(ev.value)
                            if n:
                                self.nudge(n)
                        elif ev.type == ecodes.EV_ABS and self.axis is not None and ev.code == self.axis:
                            ai = info.get(ev.code)
                            lo, hi = (ai.min, ai.max) if ai and ai.max > ai.min else (0, 255)
                            pct = int(round(min(1.0, max(0.0, (ev.value - lo) / float(hi - lo))) * self.max_pct))
                            now = time.monotonic()
                            if pct != self.last_abs and now - self.last_abs_t >= 0.1:
                                self.last_abs, self.last_abs_t = pct, now
                                self._send(["set_property", "volume", pct])
                except OSError:
                    return
            if self.target == "voice" and self.voice_timeout > 0 and time.monotonic() - self.voice_last > self.voice_timeout:
                self.target = "music"
                log.info("Musikknopf: %.0f s nicht gedreht, regelt wieder die Musik", self.voice_timeout)
                self._notify("toggle", "REGLER: MUSIK")

    # -- Musik <-> Stimme ---------------------------------------------------
    def _read_voice(self) -> int:
        try:
            return max(0, min(self.voice_max, int(round(float(VOICE_FILE.read_text().strip()) * 100))))
        except (OSError, ValueError):
            return 100

    def _notify(self, kind: str, text: str) -> None:
        cb = self.on_change
        if cb:
            try:
                cb(kind, self.target, text)
            except Exception as exc:
                log.debug("Musikknopf-Anzeige: %s", exc)

    def toggle(self, from_mute: bool = False) -> None:
        """Druck auf den Knopf: regelt ab jetzt die Stimme bzw. wieder die Musik."""
        with self._lock:
            self.target = "voice" if self.target == "music" else "music"
            self.voice_last = time.monotonic()
            if self.target == "voice":
                self.voice_pct = self._read_voice()
        log.info("Musikknopf: regelt jetzt %s", "die STIMME (%d%%)" % self.voice_pct if self.target == "voice" else "die MUSIK")
        if from_mute:                            # der Desktop schaltet bei KEY_MUTE selbst stumm: gleich wieder aufheben
            threading.Thread(target=self._unmute, name="knob-unmute", daemon=True).start()
        self._notify("toggle", "REGLER: STIMME %d %%" % self.voice_pct if self.target == "voice" else "REGLER: MUSIK")

    def _unmute(self) -> None:
        for delay in (0.15, 0.6):
            time.sleep(delay)
            try:
                subprocess.run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"], check=False,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2)
            except (OSError, subprocess.TimeoutExpired):
                return

    def nudge_voice(self, steps: int) -> None:
        """Stimme um steps x voice_step Prozent lauter/leiser -> logs/voice_volume.txt."""
        with self._lock:
            self.voice_pct = max(0, min(self.voice_max, self.voice_pct + self.voice_step * steps))
            self.voice_last = time.monotonic()
            pct = self.voice_pct
        try:
            VOICE_FILE.parent.mkdir(parents=True, exist_ok=True)
            VOICE_FILE.write_text(f"{pct / 100.0:.2f}")
            self._log("Stimme %d%% -> %s", pct, VOICE_FILE.name)
        except OSError as exc:
            log.warning("voice_volume.txt: %s", exc)
        self._notify("step", "STIMME %d %%" % pct if pct else "STIMME AUS")

    def _sink_percent(self) -> int | None:
        try:
            r = subprocess.run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"], capture_output=True, text=True, timeout=2)
            return int(round(float(r.stdout.split()[1]) * 100))
        except (OSError, subprocess.TimeoutExpired, ValueError, IndexError):
            return None

    def nudge(self, steps: int) -> None:
        """Knopf um steps Raster gedreht: Musik (oder im Stimmen-Modus die Stimme) lauter (>0) oder leiser (<0)."""
        if self.target == "voice":
            self.nudge_voice(steps)
            return
        self.nudge_music(steps)

    def nudge_music(self, steps: int) -> None:
        """Musik um steps x step Prozent lauter/leiser; auch von Tasten (keymap music_up/music_down)."""
        via = self._send(["add", "volume", self.step * steps])
        pct = self._sink_percent() if via == "wpctl" else None
        self._notify("step", "MUSIK %d %%" % pct if pct is not None else ("MUSIK LAUTER" if steps > 0 else "MUSIK LEISER"))

    def _send(self, command: list) -> str:
        """Schickt den Befehl an mpv, sonst an den Ausgang (wpctl); gibt zurück, wer ihn bekam ("mpv", "wpctl", "")."""
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                s.settimeout(0.5)
                s.connect(self.sock_path)
                s.sendall((json.dumps({"command": command}) + "\n").encode())
            self._log("mpv %s", command)
            return "mpv"
        except OSError as exc:
            log.debug("mpv nicht erreichbar (%s): %s", self.sock_path, exc)
        # kein mpv: Musik kommt vom Handy -> ganzen Ausgang regeln
        try:
            if command[:2] == ["add", "volume"]:
                d = int(command[2])
                arg = f"{abs(d)}%{'+' if d > 0 else '-'}"
            else:
                arg = f"{int(command[2])}%"
            subprocess.run(["wpctl", "set-volume", "-l", f"{self.max_pct / 100.0:.2f}", "@DEFAULT_AUDIO_SINK@", arg],
                           check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2)
            self._log("Ausgang (wpctl) %s", arg)
            return "wpctl"
        except (OSError, subprocess.TimeoutExpired, ValueError, IndexError) as exc:
            log.warning("Musikknopf: weder mpv noch wpctl: %s", exc)
        return ""

    def _log(self, fmt: str, *args) -> None:
        self.sent += 1
        (log.info if self.sent <= 20 or self.sent % 50 == 0 else log.debug)("Musikknopf: " + fmt, *args)
