"""Local webview desktop shell for Suno Referans. No browser or web server."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import threading
from datetime import datetime
from pathlib import Path

import numpy as np

import craft_options
from audio_engine import RHYTHMS, SAMPLE_RATE, analyze, make_drums, parse_steps, read_audio, render_reference, save_wav, resample_audio
from arrangement_engine import build_creative_plan
from creative_assistant import expand_brief
from music_direction import (forbidden_instruments, parse_instrument_choice, excluded_for_choice,
                             apply_instrument_choice, instrument_catalog_public, is_blocked)
from music_direction import resolve_input_defaults
from prompts import build_prompts, suggest_gear

BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
UI = BASE / "ui" / "index.html"
DATA = (Path(os.environ.get("LOCALAPPDATA", Path.home())) / "SunoReferans") if getattr(sys, "frozen", False) else BASE
OUTPUT = DATA / "ciktilar"
PRESETS = DATA / "ritimler.json"
MAX_FILE_BYTES = 100 * 1024 * 1024
MAX_AUDIO_SECONDS = 8 * 60


def _sounddevice():
    import sounddevice
    return sounddevice


def compose_genre(primary, fusion="", ratio=None):
    primary = str(primary or "").strip() or "contemporary pop"
    fusion = str(fusion or "").strip()
    if not fusion or fusion.casefold() in primary.casefold():
        return primary
    return craft_options.fusion_genre(primary, fusion, ratio)


def load_presets() -> dict:
    defaults = {key: list(value) for key, value in RHYTHMS.items()}
    if PRESETS.exists():
        try:
            data = json.loads(PRESETS.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data:
                for key, value in data.items():
                    if isinstance(value, list) and len(value) >= 4:
                        defaults[key] = value[:5] if len(value) >= 5 else [*value[:4], 16]
        except (OSError, ValueError):
            pass
    return defaults


class ReferenceAPI:
    def __init__(self, output_dir=None):
        self.output_dir = Path(output_dir) if output_dir is not None else OUTPUT
        self.window = None
        self.presets = load_presets()
        self.audio = None
        self.sample_rate = None
        self.source_name = ""
        self.source_origin = None
        self.source_path = None
        self.last_reference_path = None
        self.stream = None
        self.chunks = []
        self.playback_audio = None
        self.recording_with_rhythm = False
        self.recording_bpm = None
        self.detected_bpm = None
        self.lock = threading.RLock()

    def bind(self, window):
        self.window = window

    def bootstrap(self):
        return {"ok": True, "presets": self.presets, "output_dir": str(self.output_dir),
                "instrument_groups": instrument_catalog_public(), "craft": craft_options.public_catalog()}

    def choose_audio(self):
        try:
            import webview
            with self.lock:
                self._stop_recording()
                self._stop_playback()
            paths = self.window.create_file_dialog(
                webview.FileDialog.OPEN,
                allow_multiple=False,
                file_types=("Ses Dosyaları (*.wav;*.mp3;*.flac;*.ogg;*.m4a)",),
            )
            if not paths:
                return {"ok": False, "cancelled": True}
            path = Path(paths[0])
            if path.stat().st_size > MAX_FILE_BYTES:
                raise ValueError("Ses dosyası 100 MB sınırını aşıyor.")
            samples, rate = read_audio(path, max_duration=MAX_AUDIO_SECONDS)
            with self.lock:
                self._stop_recording()
                self.audio, self.sample_rate = samples, rate
                self.source_name = path.name
                self.source_origin = "upload"
                self.source_path = path
            info = analyze(samples[: min(len(samples), 30 * rate)], rate)
            info["duration"] = round(len(samples) / rate, 1)
            self.detected_bpm = info.get("bpm")
            return {"ok": True, "name": path.name, "analysis": info, "origin": "upload",
                    "source_bpm": self.detected_bpm, "bpm_exact": False}
        except Exception as exc:
            return {"ok": False, "message": str(exc)}


    def _rhythm_values(self, data):
        bpm = int(data.get("target_bpm", 100))
        swing = int(data.get("swing", 0))
        level = float(data.get("drums_level", 24)) / 100
        if not 40 <= bpm <= 240:
            raise ValueError("Hedef BPM 40–240 arasında olmalı.")
        if not 0 <= swing <= 45 or not 0 <= level <= .5:
            raise ValueError("Swing veya davul seviyesi geçersiz.")
        pattern_steps = int(data.get("pattern_steps", 16))
        if not 4 <= pattern_steps <= 32:
            raise ValueError("Ölçü adımı 4–32 arasında olmalı.")
        return (bpm, swing, level, pattern_steps,
                parse_steps(str(data.get("kick", "")), pattern_steps),
                parse_steps(str(data.get("snare", "")), pattern_steps),
                parse_steps(str(data.get("hat", "")), pattern_steps))

    def start_recording(self, data=None, with_rhythm=False):
        try:
            sd = _sounddevice()
            with self.lock:
                if self.stream is not None:
                    return {"ok": False, "message": "Kayıt zaten sürüyor."}
                self._stop_playback()
                self.chunks = []
                self.recording_with_rhythm = bool(with_rhythm)
                self.recording_bpm = None
                if with_rhythm:
                    recording_data = dict(data or {})
                    recording_data["target_bpm"] = recording_data.get("record_bpm", recording_data.get("target_bpm", 100))
                    bpm, swing, level, pattern_steps, kick, snare, hat = self._rhythm_values(recording_data)
                    self.recording_bpm = bpm
                    bars = 8
                    duration = bars * pattern_steps * (60 / bpm / 4)
                    rhythm = make_drums(duration, bpm, kick, snare, hat, swing, pattern_steps,
                                        str(recording_data.get("rhythm", ""))) * max(.3, level * 1.8)
                    position = 0

                    def duplex_callback(indata, outdata, frames, time_info, status):
                        nonlocal position
                        self.chunks.append(indata[:, 0].copy())
                        indexes = (np.arange(frames) + position) % len(rhythm)
                        outdata[:, 0] = rhythm[indexes]
                        position = (position + frames) % len(rhythm)

                    self.stream = sd.Stream(samplerate=SAMPLE_RATE, channels=(1, 1), dtype="float32", callback=duplex_callback)
                else:
                    def callback(indata, frames, time_info, status):
                        self.chunks.append(indata[:, 0].copy())

                    self.stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32", callback=callback)
                self.stream.start()
            return {"ok": True, "with_rhythm": bool(with_rhythm)}
        except Exception as exc:
            self.stream = None
            return {"ok": False, "message": str(exc)}

    def stop_recording(self):
        try:
            with self.lock:
                if self.stream is None:
                    return {"ok": False, "message": "Aktif kayıt yok."}
                self._stop_recording()
                if not self.chunks:
                    raise ValueError("Mikrofondan ses alınamadı.")
                samples = np.concatenate(self.chunks).astype(np.float32)
                if len(samples) / SAMPLE_RATE > MAX_AUDIO_SECONDS:
                    raise ValueError("Kayıt en fazla 8 dakika olabilir.")
                self.audio, self.sample_rate = samples, SAMPLE_RATE
                self.source_name = "Ritimle mikrofon kaydı" if self.recording_with_rhythm else "Mikrofon kaydı"
                self.source_origin = "recording"
                self.source_path = None
                exact_bpm = self.recording_bpm
                self.recording_with_rhythm = False
                self.recording_bpm = None
            info = analyze(samples[: min(len(samples), 30 * SAMPLE_RATE)], SAMPLE_RATE)
            info["duration"] = round(len(samples) / SAMPLE_RATE, 1)
            self.detected_bpm = exact_bpm or info.get("bpm")
            return {"ok": True, "name": self.source_name, "analysis": info, "origin": "recording",
                    "source_bpm": self.detected_bpm, "bpm_exact": exact_bpm is not None}
        except Exception as exc:
            return {"ok": False, "message": str(exc)}

    def _stop_recording(self):
        if self.stream is not None:
            self.stream.stop()
            self.stream.close()
            self.stream = None

    def _stop_playback(self):
        try:
            _sounddevice().stop()
        except Exception:
            pass
        self.playback_audio = None

    def preview_rhythm(self, data):
        try:
            sd = _sounddevice()
            with self.lock:
                if self.stream is not None:
                    raise ValueError("Kayıt sürerken önizleme başlatılamaz.")
                self._stop_playback()
                bpm, swing, level, pattern_steps, kick, snare, hat = self._rhythm_values(data)
                duration = 8 * pattern_steps * (60 / bpm / 4)
                audio = make_drums(duration, bpm, kick, snare, hat, swing, pattern_steps,
                                   str(data.get("rhythm", ""))) * max(.3, level * 1.8)
                self.playback_audio = audio.astype(np.float32)
                sd.play(self.playback_audio, SAMPLE_RATE, blocking=False)
            return {"ok": True, "duration": round(duration, 1)}
        except Exception as exc:
            return {"ok": False, "message": str(exc)}

    def preview_reference(self, data):
        try:
            sd = _sounddevice()
            with self.lock:
                if self.stream is not None:
                    raise ValueError("Kayıt sürerken önizleme başlatılamaz.")
                if self.audio is None:
                    raise ValueError("Önce bir ses dosyası seçin veya kayıt yapın.")
                self._stop_playback()
                bpm, swing, level, pattern_steps, kick, snare, hat = self._rhythm_values(data)
                source_bpm = int(data.get("source_bpm", bpm))
                audio = render_reference(
                    self.audio.copy(), self.sample_rate, source_bpm, bpm,
                    str(data.get("kick", "")), str(data.get("snare", "")),
                    str(data.get("hat", "")), swing, level, pattern_steps, str(data.get("rhythm", "")),
                )
                self.playback_audio = audio
                sd.play(self.playback_audio, SAMPLE_RATE, blocking=False)
            return {"ok": True, "duration": round(len(audio) / SAMPLE_RATE, 1)}
        except Exception as exc:
            return {"ok": False, "message": str(exc)}

    def preview_source(self):
        try:
            sd = _sounddevice()
            with self.lock:
                if self.stream is not None:
                    raise ValueError("Kayıt sürerken önizleme başlatılamaz.")
                if self.audio is None:
                    raise ValueError("Önce bir ses dosyası seçin veya kayıt yapın.")
                self._stop_playback()
                self.playback_audio = self.audio.copy().astype(np.float32)
                sd.play(self.playback_audio, self.sample_rate, blocking=False)
                duration = len(self.playback_audio) / self.sample_rate
            return {"ok": True, "duration": round(duration, 1)}
        except Exception as exc:
            return {"ok": False, "message": str(exc)}

    def stop_playback(self):
        with self.lock:
            self._stop_playback()
        return {"ok": True}

    def clear_audio(self):
        with self.lock:
            self._stop_recording()
            self._stop_playback()
            self.audio = None
            self.sample_rate = None
            self.source_name = ""
            self.source_origin = None
            self.source_path = None
            self.last_reference_path = None
            self.chunks = []
            self.recording_with_rhythm = False
            self.recording_bpm = None
            self.detected_bpm = None
        return {"ok": True}

    def suggest_gear(self, instruments, vocals):
        return {"ok": True, "gear": suggest_gear(str(instruments), str(vocals))}

    def creative_options(self, data):
        try:
            data = resolve_input_defaults(data)
            bpm = int(data.get("target_bpm", 100))
            rhythm = str(data.get("rhythm", ""))
            profile_bpm = int(RHYTHMS.get(rhythm, (bpm,))[0])
            use, avoid, only = parse_instrument_choice(data)
            notes = []
            if bool(data.get("auto_technical", True)):
                resolved = expand_brief(str(data.get("brief", "")), rhythm, bpm, genre_hint=str(data.get("genre", "")),
                                        has_lyrics=bool(data.get("lyrics")), use=use, avoid=avoid, only=only)
                genre = resolved["genre"]
                instruments = resolved["instruments"]
                mood = resolved["mood"]
                notes = resolved.get("instrument_notes", [])
            else:
                genre = str(data.get("genre", ""))
                instruments = str(data.get("instruments", ""))
                mood = str(data.get("mood", ""))
                if use or avoid:
                    instruments, notes = apply_instrument_choice(
                        instruments, use, only, excluded_for_choice(str(data.get("brief", "")), use, avoid, only))
            if str(data.get("genre", "")).strip():
                genre = compose_genre(data.get("genre"), data.get("fusion_genre"), craft_options.normalize(data)["fusion_ratio"])
            lyrics = str(data.get("lyrics", ""))
            source_bpm = self.detected_bpm if self.audio is not None else None
            if source_bpm is None and self.audio is not None:
                try:
                    source_bpm = int(data.get("source_bpm"))
                except (TypeError, ValueError):
                    source_bpm = None
            # Elle kalmış bir tempo öneriye bağlanmaz; öneri ritmin kendi temposundan türetilir.
            plan_bpm = bpm if data.get("auto_tempo") else profile_bpm
            plan = build_creative_plan(genre, instruments, mood, rhythm, plan_bpm, lyrics, source_bpm=source_bpm,
                                       excluded=excluded_for_choice(str(data.get("brief", "")), use, avoid, only),
                                       only_selected=only)
            plan['applied'] = {'target_bpm': bpm, 'rhythm': rhythm, 'genre': genre}
            plan['instruments'] = instruments
            plan['instrument_notes'] = notes
            return {'ok': True, 'plan': plan}
        except Exception as exc:
            return {"ok": False, "message": str(exc)}

    def save_preset(self, name, bpm, kick, snare, hat, pattern_steps=16):
        try:
            name = str(name).strip()
            if not name or len(name) > 60:
                raise ValueError("Ritim adı 1–60 karakter olmalı.")
            bpm = int(bpm)
            if not 40 <= bpm <= 240:
                raise ValueError("BPM 40–240 arasında olmalı.")
            pattern_steps = int(pattern_steps)
            if not 4 <= pattern_steps <= 32:
                raise ValueError("Ölçü adımı 4–32 arasında olmalı.")
            for steps in (kick, snare, hat):
                parse_steps(str(steps), pattern_steps)
            self.presets[name] = [bpm, str(kick), str(snare), str(hat), pattern_steps]
            PRESETS.parent.mkdir(parents=True, exist_ok=True)
            PRESETS.write_text(json.dumps(self.presets, ensure_ascii=False, indent=2), encoding="utf-8")
            return {"ok": True, "presets": self.presets}
        except Exception as exc:
            return {"ok": False, "message": str(exc)}

    def generate(self, data):
        try:
            data = resolve_input_defaults(data)
            with self.lock:
                if self.stream is not None:
                    raise ValueError("Önce mikrofon kaydını durdurun.")
                samples = self.audio.copy() if self.audio is not None else None
                rate = self.sample_rate
            target_bpm = int(data.get("target_bpm", 100))
            if not 40 <= target_bpm <= 240:
                raise ValueError("Hedef BPM 40–240 arasında olmalı.")
            automatic = bool(data.get("auto_technical", True))
            brief = str(data.get("brief", ""))
            rhythm = str(data.get("rhythm", ""))
            pattern_steps = int(data.get("pattern_steps", 16))
            rhythm_reference = samples is None and pattern_steps != 16
            use, avoid, only = parse_instrument_choice(data)
            excluded = excluded_for_choice(brief, use, avoid, only)
            resolved = expand_brief(brief, rhythm, target_bpm, genre_hint=str(data.get("genre", "")),
                                    has_lyrics=bool(data.get("lyrics")), use=use, avoid=avoid, only=only) if automatic else {}
            if not automatic and (use or avoid):
                listed, resolved["instrument_notes"] = apply_instrument_choice(str(data.get("instruments", "")), use, only, excluded)
                resolved["instruments"] = listed
            craft = craft_options.normalize(data)
            if str(data.get("genre", "")).strip():
                resolved["genre"] = compose_genre(data.get("genre"), data.get("fusion_genre"), craft["fusion_ratio"])

            vocal_choice = str(data.get("vocal_choice", ""))
            vocal_map = {"Kadın vokal": "expressive female lead vocal", "Erkek vokal": "warm expressive male lead vocal", "Enstrümantal": "instrumental, no vocals"}
            if vocal_choice in vocal_map:
                resolved["vocals"] = vocal_map[vocal_choice]
                if vocal_choice == "Enstrümantal":
                    resolved["vocal_character"] = "instrumental lead phrasing"
                    resolved["vocal_delivery"] = "no sung vocals"
            resolved["vocals"] = craft_options.vocals_with_design(str(resolved.get("vocals", data.get("vocals", ""))), craft)

            selected_arrangement = str(data.get("arrangement_plan", "")).strip()
            selected_traffic = str(data.get("song_traffic", "")).strip()
            additions = [] if only else [item.strip() for item in str(data.get("instrument_additions", "")).split(",") if item.strip()
                                         and not is_blocked(item.strip(), excluded)]
            if selected_arrangement:
                resolved["arrangement"] = selected_arrangement
            if additions:
                base_instruments = str(resolved.get("instruments", data.get("instruments", ""))).strip()
                existing = {item.strip().casefold() for item in base_instruments.split(",")}
                new_items = [item for item in additions if item.casefold() not in existing]
                resolved["instruments"] = ", ".join(item for item in (base_instruments, *new_items) if item)
                resolved["gear"] = suggest_gear(resolved["instruments"], str(resolved.get("vocals", data.get("vocals", ""))))

            def field(name, default=""):
                return str(resolved.get(name, data.get(name, default)))

            values = build_prompts(
                field("genre"), rhythm, target_bpm,
                field("instruments"), field("mood"), field("vocals"), field("production"),
                field("extra"), str(data.get("preserve", "Dengeli")),
                lyrics=str(data.get("lyrics", "")), vocal_character=field("vocal_character"),
                vocal_delivery=field("vocal_delivery"), gear=field("gear"),
                arrangement=field("arrangement"), line_cues=bool(data.get("line_cues", True)),
                has_audio=samples is not None or rhythm_reference, mix_chain=field("mix_chain"),
                creativity=str(data.get("creativity", "Talimatlara sadık")),
                rhythm_reference=rhythm_reference, song_traffic=selected_traffic,
                meter_override=str(data.get("selected_meter", "")) if samples is not None else "",
                brief=brief, include_gear=bool(data.get("include_gear", False)),
                excluded=excluded, only_selected=only,
                tradition=craft_options.tradition_text(craft), section_energy=craft["section_energy"] or None,
            )
            resolved.update(target_bpm=target_bpm, rhythm=rhythm)
            wav = None
            rendered = None
            reference_kind = None
            self.last_reference_path = None
            if samples is not None and self.source_origin != "upload":
                source_bpm = int(data.get("source_bpm", target_bpm))
                swing = int(data.get("swing", 0))
                drums_level = float(data.get("drums_level", 24)) / 100
                if not 0 <= swing <= 45 or not 0 <= drums_level <= .5:
                    raise ValueError("Swing veya davul seviyesi geçersiz.")
                rendered = render_reference(
                    samples, rate, source_bpm, target_bpm,
                    str(data.get("kick", "")), str(data.get("snare", "")),
                    str(data.get("hat", "")), swing, drums_level, pattern_steps, rhythm,
                )
                reference_kind = "source"
            elif samples is not None and self.source_origin == "upload":
                rendered = resample_audio(samples, rate, SAMPLE_RATE)
                reference_kind = "uploaded"
            elif rhythm_reference:
                swing = int(data.get("swing", 0))
                if not 0 <= swing <= 45:
                    raise ValueError("Swing değeri geçersiz.")
                bar_duration = pattern_steps * 60 / target_bpm / 4
                duration = max(8.0, 8 * bar_duration)
                rendered = make_drums(
                    duration, target_bpm,
                    parse_steps(str(data.get("kick", "")), pattern_steps),
                    parse_steps(str(data.get("snare", "")), pattern_steps),
                    parse_steps(str(data.get("hat", "")), pattern_steps),
                    swing, pattern_steps, rhythm,
                )
                fade = min(len(rendered), int(.08 * SAMPLE_RATE))
                rendered[-fade:] *= np.linspace(1, 0, fade)
                reference_kind = "rhythm"
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            if rendered is not None:
                self.output_dir.mkdir(parents=True, exist_ok=True)
                prefix = "suno_ritim_referans" if reference_kind == "rhythm" else "suno_referans"
                wav = self.output_dir / f"{prefix}_{stamp}.wav"
                save_wav(wav, rendered)
                self.last_reference_path = wav
            return {"ok": True, **values, "resolved": resolved, "instrument_notes": resolved.get("instrument_notes", []),
                    "wav_path": str(wav) if wav else None,
                    "reference_available": wav is not None,
                    "reference_kind": reference_kind,
                    "output_dir": str(self.output_dir)}
        except Exception as exc:
            return {"ok": False, "message": str(exc)}

    def save_reference_as(self):
        try:
            import webview
            if self.last_reference_path is None or not self.last_reference_path.exists():
                raise ValueError("Kaydedilecek oluşturulmuş referans dosyası bulunamadı.")
            paths = self.window.create_file_dialog(
                webview.FileDialog.SAVE,
                save_filename=self.last_reference_path.name,
                file_types=("WAV Ses Dosyası (*.wav)",),
            )
            if not paths:
                return {"ok": False, "cancelled": True}
            destination = Path(paths[0] if isinstance(paths, (list, tuple)) else paths)
            if destination.suffix.casefold() != ".wav":
                destination = destination.with_suffix(".wav")
            if destination.resolve() != self.last_reference_path.resolve():
                shutil.copy2(self.last_reference_path, destination)
            return {"ok": True, "path": str(destination)}
        except Exception as exc:
            return {"ok": False, "message": str(exc)}

    def open_output(self):
        self.output_dir.mkdir(parents=True, exist_ok=True)
        try:
            if hasattr(os, "startfile"):
                os.startfile(self.output_dir)
            else:
                webbrowser.open(self.output_dir.as_uri())
            return {"ok": True, "output_dir": str(self.output_dir)}
        except Exception as exc:
            return {"ok": False, "message": str(exc), "output_dir": str(self.output_dir)}

    def shutdown(self, *_args):
        with self.lock:
            self._stop_recording()
            self._stop_playback()


class BrowserAPI:
    """Expose only UI actions to JavaScript."""

    def __init__(self, backend: ReferenceAPI):
        for name in (
            "bootstrap", "choose_audio", "start_recording", "stop_recording",
            "clear_audio", "preview_rhythm", "preview_reference", "preview_source", "stop_playback",
            "suggest_gear", "creative_options", "save_preset", "generate", "save_reference_as", "open_output",
        ):
            setattr(self, name, getattr(backend, name))


def main(smoke_ui=False):
    import webview
    api = ReferenceAPI()
    window = webview.create_window(
        "Suno Referans · Müzik Üretim Stüdyosu", url=str(UI), js_api=BrowserAPI(api),
        width=1440, height=920, min_size=(1000, 700), resizable=True,
        background_color="#080c12", text_select=True,
    )
    api.bind(window)
    window.events.closing += api.shutdown
    if smoke_ui:
        checked = []

        def verify_ui():
            try:
                checked.append(bool(window.evaluate_js("""
                    (() => {
                      document.getElementById('workflow-mode').value = 'recording';
                      updateWorkflowUI();
                      const recordingModeVisible = !document.getElementById('recording').hidden &&
                        document.getElementById('reference').hidden && document.getElementById('rhythm').hidden &&
                        document.getElementById('preview-recording-mix').hidden;
                      document.getElementById('workflow-mode').value = 'lyrics';
                      updateWorkflowUI();
                      const lyricsModeVisible = !document.getElementById('rhythm').hidden &&
                        document.getElementById('recording').hidden && document.getElementById('reference').hidden;
                      document.getElementById('workflow-mode').value = 'upload';
                      updateWorkflowUI();
                      showAudio({name: 'test.wav', source_bpm: null, origin: 'upload', analysis: {
                        duration: 4, bpm: 95, bpm_confidence: 'yüksek', brightness: 'dengeli', level_db: -12
                      }});
                      const autoBpmApplied = document.getElementById('source-bpm').value === '95' &&
                        document.getElementById('target-bpm').value === '95';
                      const audioModeApplied = document.getElementById('rhythm').hidden &&
                        !document.getElementById('preview-source').hidden &&
                        document.querySelector('.nav-link[href="#rhythm"]').hidden;
                      const controlsBound = document.body.dataset.controlsBound === 'true';
                      document.querySelector('.tab[data-tab="sliders"]').click();
                      const tabClickWorked = document.querySelector('.tab[data-tab="sliders"]').classList.contains('active');
                      const testPlan = {arrangements: [{id:'test', title:'Test aranje', description:'Test',
                        arrangement:'test arrangement', song_traffic:'Intro 4 bars > Verse 8 bars'},
                        {id:'second', title:'İkinci aranje', description:'Test 2',
                        arrangement:'second arrangement', song_traffic:'Intro 2 bars > Chorus 8 bars'}],
                        compatible:[{name:'cello', reason:'Türkçe açıklama', prompt:'cello'}], surprise:[],
                        tempo_meter:{analysis:'Söz yoğunluğu analizi', suggestions:[{label:'Ana öneri', bpm:84,
                          rhythm:'Zeybek / 9-8 (2+2+2+3)', reason:'Türkçe tempo açıklaması'},
                          {label:'Alternatif', bpm:110, rhythm:'Rock / 4-4', reason:'İkinci açıklama'}]}};
                      renderCreativePlan(testPlan);
                      document.querySelector('.option-use').click();
                      document.querySelector('.instrument-chip').click();
                      resetCreativePlan(false);
                      const resetWorked = document.getElementById('arrangement-plan').value === '' &&
                        document.getElementById('song-traffic').value === '' &&
                        document.getElementById('instrument-additions').value === '';
                      renderCreativePlan(testPlan);
                      document.querySelectorAll('.option-use')[0].click();
                      document.querySelectorAll('.option-use')[1].click();
                      const chip = document.querySelector('.instrument-chip');
                      chip.click();
                      const chipSelected = chip.classList.contains('selected') && chip.getAttribute('aria-pressed') === 'true';
                      chip.click();
                      const chipRemoved = document.getElementById('instrument-additions').value === '' &&
                        !chip.classList.contains('selected') && chip.getAttribute('aria-pressed') === 'false';
                      chip.click();
                      document.querySelectorAll('.tempo-use')[0].click();
                      document.querySelectorAll('.tempo-use')[1].click();
                      return document.querySelectorAll('#rhythm-preset option').length >= 36 &&
                        document.querySelectorAll('#record-rhythm-preset option').length >= 36 &&
                        document.querySelectorAll('.workflow-option').length === 3 &&
                        document.getElementById('genre').options.length >= 60 &&
                        document.getElementById('fusion-genre').options.length === document.getElementById('genre').options.length + 1 &&
                        recordingModeVisible && lyricsModeVisible && controlsBound && tabClickWorked &&
                        document.getElementById('brief') !== null &&
                        document.getElementById('creative-options') !== null &&
                        document.getElementById('song-traffic') !== null &&
                        document.getElementById('song-traffic').value.includes('Chorus 8 bars') &&
                        document.getElementById('arrangement-plan').value === 'second arrangement' &&
                        document.getElementById('instrument-additions').value === 'cello' &&
                        chipSelected && chipRemoved &&
                        autoBpmApplied &&
                        audioModeApplied &&
                        resetWorked &&
                        document.querySelectorAll('.tempo-option').length === 2 &&
                        document.getElementById('auto-technical').checked &&
                        document.getElementById('source-bpm').value === '95' &&
                        document.getElementById('target-bpm').value === '110' &&
                        document.getElementById('selected-meter').value === '4/4' &&
                        document.getElementById('fusion-genre') !== null &&
                        document.getElementById('take-reference') !== null &&
                        document.getElementById('recording') !== null &&
                        document.getElementById('record-bpm').value === '100' &&
                        document.getElementById('preview-recording-mix').hidden &&
                        document.getElementById('rhythm-preset').value === 'Rock / 4-4';
                    })()
                """)))
            finally:
                window.destroy()

        window.events.loaded += lambda: threading.Timer(2, verify_ui).start()
        fallback = threading.Timer(25, window.destroy)
        fallback.start()
    webview.start(debug=False, private_mode=True)
    if smoke_ui:
        fallback.cancel()
        if not checked or not checked[0]:
            raise RuntimeError("Yerel arayüz ritimleri yükleyemedi.")


def self_test():
    assert UI.exists(), "Arayüz dosyası pakette yok."
    api = ReferenceAPI()
    old_output = globals()["OUTPUT"]
    try:
        globals()["OUTPUT"] = Path(tempfile.mkdtemp(prefix="suno_ref_selftest_"))
        result = api.generate({
            "brief": "Hüzünlü ama güçlü bir soft rock şarkısı, kadın vokal",
            "auto_technical": True, "rhythm": "Soft Rock / 4-4", "target_bpm": 88,
            "lyrics": "[Verse]\nDeneme",
        })
        assert result["ok"] and "prompt_path" not in result, result
        assert "soft rock" in result["style"].lower() and "female lead vocal" in result["style"].lower()
        assert len(result["style"]) <= 1000 and len(result["lyrics"]) <= 5000
        assert result["style"].startswith("soft rock") and "Neumann" not in result["style"]
        assert "Dynamic drop to -6 dB" not in result["lyrics"] and "[End Track]" in result["lyrics"]
        ideas = api.creative_options({
            "brief": "Hüzünlü ama güçlü soft rock, kadın vokal, sıcak gitarlar",
            "auto_technical": True, "rhythm": "Soft Rock / 4-4", "target_bpm": 88,
            "lyrics": "Yine akşam oldu sensiz\nİçimde uzun bir sessizlik\nDön desem sesimi duyar mısın",
        })
        assert ideas["ok"] and len(ideas["plan"]["arrangements"]) == 3
        assert ideas["plan"]["compatible"] and ideas["plan"]["surprise"]
        assert len(ideas["plan"]["tempo_meter"]["suggestions"]) == 3
        assert ideas["plan"]["tempo_meter"]["suggestions"][0]["rhythm"] == "Soft Rock / 4-4"
        assert all(any(letter in item["reason"] for letter in "çğıöşü")
                   for item in ideas["plan"]["compatible"][:1])

        rock_ideas = api.creative_options({
            "brief": "", "auto_technical": True, "rhythm": "Rock / 4-4", "target_bpm": 73,
            "lyrics": "Yol uzun ve gece yakın\nSesimi duy ve bana bak",
        })
        rock_primary = rock_ideas["plan"]["tempo_meter"]["suggestions"][0]
        assert rock_primary["rhythm"] == "Rock / 4-4", rock_primary
        assert rock_primary["bpm"] != 73, "Öneri elle kalmış hedef BPM'e bağlanmamalı."

        source_plan = build_creative_plan(
            "contemporary rock", "electric guitar, bass, drums", "energetic",
            "Rock / 4-4", 110, "Bu gece yeniden başlar\nKalbimde ateş var", source_bpm=148,
        )
        source_suggestions = source_plan["tempo_meter"]["suggestions"]
        assert "Kaynak ses 148 BPM" in source_plan["tempo_meter"]["analysis"]
        assert len({_meter["rhythm"].split(" / ")[-1] for _meter in source_suggestions}) == 3
        assert len({_meter["bpm"] for _meter in source_suggestions}) == 3

        planned = api.generate({
            "brief": "Hüzünlü soft rock, kadın vokal", "auto_technical": True,
            "rhythm": "Soft Rock / 4-4", "target_bpm": 88,
            "arrangement_plan": ideas["plan"]["arrangements"][2]["arrangement"],
            "song_traffic": ideas["plan"]["arrangements"][2]["song_traffic"],
            "instrument_additions": "muted trumpet", "lyrics": "[Verse]\nDeneme",
        })
        assert planned["ok"] and "muted trumpet" in planned["resolved"]["instruments"]
        assert "SONG FORM:" in planned["lyrics"]

        roman = api.generate({
            "brief": "eğlenceli roman havası; asma davul, zurna, akustik gitar, elektro gitar, "
                     "darbuka, bateri ve perdesiz bass olsun",
            "auto_technical": True, "rhythm": "Roman / Karşılama / 9-8 (2+2+2+3)",
            "target_bpm": 132, "pattern_steps": 18, "kick": "0,4,8,12,16",
            "snare": "4,12", "hat": "0,2,4,6,8,10,12,14,16",
            "lyrics": "[Verse]\nArtık gitmiş kendi yoluna",
        })
        assert roman["ok"], roman
        for term in ("Turkish Roman", "Turkish double-headed davul", "zurna", "acoustic guitar", "electric guitar",
                     "darbuka", "drum kit", "fretless bass"):
            assert term.casefold() in roman["style"].casefold(), term
        for copied in ("USER PRIORITIES", "Listener brief", "bass olsun", "eğlenceli roman havası"):
            assert copied.casefold() not in roman["style"].casefold(), copied
        assert roman["reference_kind"] == "rhythm" and Path(roman["wav_path"]).exists()
        assert "STRICT 9/8 TIME SIGNATURE" in roman["style"] and "METER LOCK: 9/8" in roman["lyrics"]

        # Referans ses akışı: kaynak BPM hedefe temel olur; tarz ve ölçü birbirinden bağımsız kalır.
        api.audio = (np.sin(2 * np.pi * 220 * np.arange(SAMPLE_RATE) / SAMPLE_RATE) * .08).astype(np.float32)
        api.sample_rate = SAMPLE_RATE
        api.detected_bpm = 96
        api.source_origin = "recording"
        fusion_ideas = api.creative_options({
            "brief": "Hüzünlü, sıcak ve giderek büyüyen bir şarkı",
            "auto_technical": True, "genre": "soft rock, adult contemporary", "fusion_genre": "jazz",
            "rhythm": "Pop / 4-4", "target_bpm": 96,
            "lyrics": "Gece yine sessiz kaldı\nİçimde adın yankılandı",
        })
        assert fusion_ideas["ok"]
        assert "soft rock" in fusion_ideas["plan"]["context"].casefold()
        assert "jazz" in fusion_ideas["plan"]["context"].casefold()
        assert all(item.get("meter") for item in fusion_ideas["plan"]["tempo_meter"]["suggestions"])
        assert all("Bu şarkının" in item["reason"] for item in fusion_ideas["plan"]["compatible"])

        audio_result = api.generate({
            "brief": "Hüzünlü, sıcak ve giderek büyüyen bir şarkı", "auto_technical": True,
            "genre": "soft rock, adult contemporary", "fusion_genre": "jazz",
            "rhythm": "Pop / 4-4", "selected_meter": "6/8", "target_bpm": 96, "source_bpm": 96,
            "pattern_steps": 16, "kick": "0,8", "snare": "4,12", "hat": "0,2,4,6,8,10,12,14",
            "swing": 0, "drums_level": 0, "lyrics": "[Verse]\nGece yine sessiz kaldı",
        })
        assert audio_result["ok"], audio_result
        assert "soft rock" in audio_result["style"].casefold() and "jazz" in audio_result["style"].casefold()
        assert "STRICT 6/8 TIME SIGNATURE" in audio_result["style"]
        assert "steady 4/4 pop groove" not in audio_result["style"]
        assert audio_result["reference_kind"] == "source" and Path(audio_result["wav_path"]).exists()
        assert audio_result["reference_available"] and api.last_reference_path is not None

        # Kullanıcının yüklediği dosya ritim eklenmeden, yalnızca Suno'ya uygun örnekleme hızına çevrilerek referans olur.
        api.source_origin = "upload"
        uploaded_result = api.generate({
            "brief": "Hüzünlü soft rock", "auto_technical": True,
            "genre": "soft rock, adult contemporary", "fusion_genre": "",
            "rhythm": "Pop / 4-4", "selected_meter": "4/4", "target_bpm": 96, "source_bpm": 96,
            "pattern_steps": 16, "kick": "0,8", "snare": "4,12", "hat": "0,2,4,6,8,10,12,14",
            "swing": 0, "drums_level": 24, "lyrics": "[Verse]\nDeneme",
        })
        assert uploaded_result["ok"], uploaded_result
        assert uploaded_result["reference_kind"] == "uploaded"
        assert uploaded_result["reference_available"] and Path(uploaded_result["wav_path"]).exists()
        assert api.last_reference_path is not None
    finally:
        globals()["OUTPUT"] = old_output


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        main(smoke_ui="--self-test-ui" in sys.argv)
