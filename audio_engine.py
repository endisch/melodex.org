"""Local audio analysis and reference rendering for Suno Referans."""

from __future__ import annotations

import math
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf


@lru_cache(maxsize=1)
def _signal_module():
    """Load SciPy only when audio work starts so the desktop window opens quickly."""
    from scipy import signal
    return signal

SAMPLE_RATE = 22050

# Tuple: BPM, kick, snare, hi-hat, sixteenth-note steps per bar.
RHYTHMS = {
    "Pop / 4-4": (100, "0,8", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Rock / 4-4": (110, "0,7,8,10", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Soft Rock / 4-4": (88, "0,7,8", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Rock Ballad / 4-4": (72, "0,8,11", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Indie Rock / 4-4": (104, "0,6,8,14", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Acoustic Pop / 4-4": (94, "0,8", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Turkish Pop / 4-4": (106, "0,6,8,13", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Arabesk / 4-4": (78, "0,7,8,14", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Fantezi / 4-4": (74, "0,8,11", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Elektronik / House / 4-4": (124, "0,4,8,12", "4,12", "2,6,10,14", 16),
    "Disco / Funk / 4-4": (116, "0,4,8,12", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Hip-hop / Boom bap / 4-4": (88, "0,6,8,14", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Trap / Half-time / 4-4": (140, "0,7,10", "8", "0,2,4,6,8,10,12,14", 16),
    "R&B / Soul / 4-4": (82, "0,7,10", "4,12", "0,3,6,8,11,14", 16),
    "Jazz / Swing / 4-4": (112, "0,8", "4,12", "0,3,6,8,11,14", 16),
    "Reggae / 4-4": (76, "4,12", "4,12", "2,6,10,14", 16),
    "Latin / Bossa Nova / 4-4": (118, "0,6,10", "4,12", "0,3,6,9,12,15", 16),
    "Vals / 3-4": (90, "0,8", "4", "0,4,8", 12),
    "Slow / 6-8": (72, "0,6", "6", "0,2,4,6,8,10", 12),
    "Blues Shuffle / 12-8": (84, "0,12", "6,18", "0,4,8,12,16,20", 24),
    "Türkü / Düz 4-4": (92, "0,8", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Anadolu Rock / 4-4": (108, "0,7,8", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Türk Aksağı / 5-8 (2+3)": (108, "0,4", "4", "0,2,4,6,8", 10),
    "Devr-i Hindi / 7-8 (3+2+2)": (112, "0,6,10", "6,10", "0,2,4,6,8,10,12", 14),
    "Aksak / 9-8 (2+2+2+3)": (116, "0,4,8,12", "4,12", "0,2,4,6,8,10,12,14,16", 18),
    "Roman / Karşılama / 9-8 (2+2+2+3)": (132, "0,4,8,12,16", "4,12", "0,2,4,6,8,10,12,14,16", 18),
    "Zeybek / 9-8 (2+2+2+3)": (84, "0,4,8,12", "4,12", "0,4,8,12,16", 18),
    "Curcuna / 10-8 (3+2+2+3)": (104, "0,6,10,14", "6,14", "0,2,4,6,8,10,12,14,16,18", 20),
    "Semai / 6-8 (3+3)": (88, "0,6", "6", "0,2,4,6,8,10", 12),
    "Düyek / 8-8": (96, "0,6,8,14", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Halay / 2-4": (118, "0,4", "2,6", "0,2,4,6", 8),
    "Oyun Havası / 4-4": (124, "0,4,8,12", "2,6,10,14", "0,2,4,6,8,10,12,14", 16),
    "Lo-fi / 4-4": (76, "0,7,10", "4,12", "0,3,6,8,11,14", 16),
    "Synthwave / 4-4": (110, "0,4,8,12", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Drum & Bass / 4-4": (174, "0,6,10", "4,12", "0,2,4,6,8,10,12,14", 16),
    "Ambient / Serbest": (70, "0", "", "0,8", 16),
}


def read_audio(path: str | Path, max_duration: float | None = None) -> tuple[np.ndarray, int]:
    """Read WAV/FLAC/OGG directly and MP3 or other ffmpeg formats as fallback."""
    path = Path(path)
    try:
        if max_duration is not None and sf.info(path).duration > max_duration:
            raise ValueError(f"Ses en fazla {max_duration:g} saniye olabilir.")
        samples, rate = sf.read(path, dtype="float32", always_2d=True)
        return samples.mean(axis=1), rate
    except (sf.LibsndfileError, RuntimeError):
        try:
            import imageio_ffmpeg

            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError as exc:
            raise RuntimeError("Bu dosya için imageio-ffmpeg gerekli.") from exc
        command = [ffmpeg, "-v", "error", "-i", str(path)]
        if max_duration is not None:
            command += ["-t", str(max_duration + 1)]
        command += ["-f", "f32le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-"]
        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.decode("utf-8", "replace") or "Ses dosyası açılamadı.")
        audio = np.frombuffer(result.stdout, dtype="<f4").copy()
        if max_duration is not None and len(audio) / SAMPLE_RATE > max_duration:
            raise ValueError(f"Ses en fazla {max_duration:g} saniye olabilir.")
        return audio, SAMPLE_RATE


def resample_audio(samples: np.ndarray, source_rate: int, target_rate: int = SAMPLE_RATE) -> np.ndarray:
    if source_rate == target_rate:
        return np.asarray(samples, dtype=np.float32)
    divisor = math.gcd(source_rate, target_rate)
    return _signal_module().resample_poly(samples, target_rate // divisor, source_rate // divisor).astype(np.float32)


def trim_silence(samples: np.ndarray, rate: int, threshold_db: float = -38) -> np.ndarray:
    if len(samples) == 0:
        raise ValueError("Ses dosyası boş.")
    frame = max(1, int(rate * .02))
    rms = np.sqrt(np.convolve(samples.astype(np.float64) ** 2, np.ones(frame) / frame, mode="same"))
    threshold = max(float(np.max(rms)) * 10 ** (threshold_db / 20), .0003)
    active = np.flatnonzero(rms >= threshold)
    if len(active) == 0:
        raise ValueError("Kayıtta belirgin bir ses bulunamadı.")
    pad = int(.08 * rate)
    return samples[max(0, active[0] - pad):min(len(samples), active[-1] + pad + 1)]


def analyze(samples: np.ndarray, rate: int) -> dict:
    """Return useful measurements; BPM is explicitly a low-confidence estimate for humming."""
    signal = _signal_module()
    mono = resample_audio(samples, rate)
    duration = len(mono) / SAMPLE_RATE
    if duration < .3:
        raise ValueError("Analiz için en az 0,3 saniyelik ses gerekli.")
    hop = 256
    _, _, spectrum = signal.stft(mono, SAMPLE_RATE, nperseg=1024, noverlap=1024-hop)
    magnitude = np.abs(spectrum)
    spectral_novelty = np.maximum(0, np.diff(magnitude, axis=1, prepend=magnitude[:, :1])).sum(axis=0)
    frame_rms = np.sqrt(np.mean(magnitude * magnitude, axis=0))
    energy_novelty = np.maximum(0, np.diff(frame_rms, prepend=frame_rms[0]))
    if np.max(spectral_novelty) > 0:
        spectral_novelty /= np.max(spectral_novelty)
    if np.max(energy_novelty) > 0:
        energy_novelty /= np.max(energy_novelty)
    novelty = spectral_novelty + .65 * energy_novelty
    novelty -= novelty.mean() if len(novelty) else 0
    candidates = []
    energy = float(np.dot(novelty, novelty)) + 1e-9
    for bpm in range(45, 221):
        lag = round(60 * SAMPLE_RATE / (bpm * hop))
        if lag < len(novelty):
            score = float(np.dot(novelty[:-lag], novelty[lag:]) / energy)
            if 70 <= bpm <= 160:
                score *= 1.04
            candidates.append((score, bpm))
    has_rhythmic_change = bool(len(novelty)) and float(np.max(np.abs(novelty))) > 1e-6
    best_score, bpm_estimate = max(candidates) if candidates and duration >= .8 and has_rhythmic_change else (0, None)
    # Beat trackers often lock to every eighth note and report exactly double the
    # perceived song tempo. Present the musically useful half-time value.
    if bpm_estimate and bpm_estimate > 180:
        bpm_estimate = round(bpm_estimate / 2)
    confidence = "yüksek" if best_score >= .22 else "orta" if best_score >= .10 else "düşük"
    frequencies = np.fft.rfftfreq(1024, 1 / SAMPLE_RATE)
    centroid = float(np.sum(frequencies[:, None] * magnitude) / max(np.sum(magnitude), 1e-9))
    rms = float(np.sqrt(np.mean(mono.astype(np.float64) ** 2)))
    return {
        "duration": round(duration, 1),
        "bpm": bpm_estimate,
        "bpm_confidence": confidence if bpm_estimate else "belirsiz",
        "brightness": "parlak" if centroid > 1500 else "yumuşak" if centroid < 650 else "dengeli",
        "level_db": round(20 * math.log10(max(rms, 1e-9)), 1),
    }


def stretch_pitch_preserving(samples: np.ndarray, speed: float) -> np.ndarray:
    """Phase vocoder time stretch: speed > 1 makes the phrase shorter."""
    if not .5 <= speed <= 2:
        raise ValueError("Tempo dönüşümü 0,5–2 kat aralığında olmalı.")
    if abs(speed - 1) < .005:
        return samples.copy()
    signal = _signal_module()
    n_fft, hop = 2048, 512
    _, _, stft = signal.stft(samples, SAMPLE_RATE, nperseg=n_fft, noverlap=n_fft-hop, boundary="zeros")
    time_steps = np.arange(0, max(1, stft.shape[1]-1), speed)
    phase_advance = 2 * np.pi * hop * np.arange(stft.shape[0]) / n_fft
    phase = np.angle(stft[:, 0]).copy()
    output = np.empty((stft.shape[0], len(time_steps)), dtype=np.complex64)
    for index, step in enumerate(time_steps):
        left = int(step)
        fraction = step - left
        a, b = stft[:, left], stft[:, min(left + 1, stft.shape[1]-1)]
        output[:, index] = ((1-fraction)*np.abs(a) + fraction*np.abs(b)) * np.exp(1j*phase)
        delta = np.angle(b) - np.angle(a) - phase_advance
        delta -= 2*np.pi*np.round(delta/(2*np.pi))
        phase += phase_advance + delta
    _, stretched = signal.istft(output, SAMPLE_RATE, nperseg=n_fft, noverlap=n_fft-hop)
    target = max(1, round(len(samples) / speed))
    return np.pad(stretched[:target], (0, max(0, target-len(stretched)))).astype(np.float32)


def parse_steps(text: str, max_steps: int = 16) -> set[int]:
    steps = set()
    for item in text.split(","):
        if item.strip():
            number = int(item.strip())
            if not 0 <= number < max_steps:
                raise ValueError(f"Ritim adımları 0–{max_steps - 1} arasında olmalı.")
            steps.add(number)
    return steps


def percussion_profile(rhythm_name: str = "") -> str:
    """Choose an acoustic percussion family without adding electronic timbre cues."""
    name = rhythm_name.casefold()
    if any(word in name for word in (
        "aksak", "karşılama", "karsilama", "roman", "zeybek", "curcuna", "semai",
        "düyek", "duyek", "halay", "oyun havası", "oyun havasi", "türkü", "turku",
        "arabesk", "fantezi", "devir", "devr-i", "türk aksağı", "turk aksagi",
    )):
        return "turkish"
    if any(word in name for word in (
        "acoustic", "akustik", "soft rock", "ballad", "balad", "jazz", "swing",
        "lo-fi", "lofi", "ambient", "bossa", "vals", "slow",
    )):
        return "brush"
    return "kit"


@lru_cache(maxsize=3)
def _drum_samples(profile: str = "kit") -> tuple[tuple[np.ndarray, ...], tuple[np.ndarray, ...], tuple[np.ndarray, ...]]:
    """Create clean, reusable physical-model style acoustic percussion variants."""
    signal = _signal_module()
    seed = {"kit": 20260922, "turkish": 20260923, "brush": 20260924}[profile]
    rng = np.random.default_rng(seed)

    def filtered_noise(length, low=None, high=None):
        noise = rng.standard_normal(length)
        if low and high:
            sos = signal.butter(2, [low, high], btype="bandpass", fs=SAMPLE_RATE, output="sos")
        elif low:
            sos = signal.butter(2, low, btype="highpass", fs=SAMPLE_RATE, output="sos")
        else:
            sos = signal.butter(2, high, btype="lowpass", fs=SAMPLE_RATE, output="sos")
        return signal.sosfilt(sos, noise)

    lows, mids, highs = [], [], []
    for variant in range(4):
        detune = 1 + (variant - 1.5) * .012
        if profile == "turkish":
            t = np.arange(int(.48 * SAMPLE_RATE)) / SAMPLE_RATE
            low = (.64 * np.sin(2*np.pi*72*detune*t) * np.exp(-9.2*t)
                   + .25 * np.sin(2*np.pi*108*detune*t) * np.exp(-13*t)
                   + .08 * filtered_noise(len(t), high=1100) * np.exp(-42*t))
            t = np.arange(int(.22 * SAMPLE_RATE)) / SAMPLE_RATE
            mid = (.32 * np.sin(2*np.pi*510*detune*t) * np.exp(-24*t)
                   + .17 * np.sin(2*np.pi*810*detune*t) * np.exp(-31*t)
                   + .15 * filtered_noise(len(t), 850, 6500) * np.exp(-35*t))
            t = np.arange(int(.14 * SAMPLE_RATE)) / SAMPLE_RATE
            jingles = sum(np.sin(2*np.pi*f*detune*t) for f in (3200, 4570, 6180, 7930)) / 4
            high = (.11 * filtered_noise(len(t), low=3800) + .055*jingles) * np.exp(-30*t)
        elif profile == "brush":
            t = np.arange(int(.34 * SAMPLE_RATE)) / SAMPLE_RATE
            low = (.48*np.sin(2*np.pi*82*detune*t)*np.exp(-13*t)
                   + .12*filtered_noise(len(t), high=900)*np.exp(-38*t))
            t = np.arange(int(.25 * SAMPLE_RATE)) / SAMPLE_RATE
            brush = filtered_noise(len(t), 700, 7200)
            mid = .22*brush*np.exp(-12*t) + .12*np.sin(2*np.pi*190*detune*t)*np.exp(-25*t)
            t = np.arange(int(.12 * SAMPLE_RATE)) / SAMPLE_RATE
            high = .10*filtered_noise(len(t), low=4300)*np.exp(-34*t)
        else:
            t = np.arange(int(.38 * SAMPLE_RATE)) / SAMPLE_RATE
            low = (.62*np.sin(2*np.pi*64*detune*t)*np.exp(-12*t)
                   + .20*np.sin(2*np.pi*103*detune*t)*np.exp(-18*t)
                   + .07*filtered_noise(len(t), high=1000)*np.exp(-55*t))
            t = np.arange(int(.28 * SAMPLE_RATE)) / SAMPLE_RATE
            mid = (.29*filtered_noise(len(t), 900, 7800)*np.exp(-18*t)
                   + .22*np.sin(2*np.pi*188*detune*t)*np.exp(-25*t)
                   + .08*np.sin(2*np.pi*335*detune*t)*np.exp(-32*t))
            t = np.arange(int(.11 * SAMPLE_RATE)) / SAMPLE_RATE
            high = .12*filtered_noise(len(t), low=4800)*np.exp(-43*t)
        lows.append(low.astype(np.float32)); mids.append(mid.astype(np.float32)); highs.append(high.astype(np.float32))
    return tuple(lows), tuple(mids), tuple(highs)


def make_drums(duration: float, bpm: int, kick: set[int], snare: set[int], hat: set[int], swing: int = 0,
               pattern_steps: int = 16, rhythm_name: str = "") -> np.ndarray:
    total = max(1, math.ceil(duration * SAMPLE_RATE))
    out = np.zeros(total, np.float32)
    profile = percussion_profile(rhythm_name)
    kick_hits, snare_hits, hat_hits = _drum_samples(profile)
    rng = np.random.default_rng(1009 + bpm + pattern_steps + sum(ord(c) for c in rhythm_name))
    step_seconds = 60 / bpm / 4
    count = math.ceil(duration / step_seconds)
    for step in range(count):
        bar_step = step % pattern_steps
        offset = (swing / 100) * step_seconds if step % 2 else 0
        human_offset = 0 if bar_step == 0 else rng.uniform(-.0035, .0035)
        start = max(0, round((step * step_seconds + offset + human_offset) * SAMPLE_RATE))
        if start >= total:
            break
        velocity = (1.04 if bar_step == 0 else .86 + rng.uniform(-.075, .075))
        if bar_step in kick:
            kick_hit = kick_hits[step % len(kick_hits)]
            length = min(total-start, len(kick_hit))
            out[start:start+length] += velocity * kick_hit[:length]
        if bar_step in snare:
            snare_hit = snare_hits[(step * 3 + 1) % len(snare_hits)]
            length = min(total-start, len(snare_hit))
            out[start:start+length] += (velocity * .94) * snare_hit[:length]
        if bar_step in hat:
            hat_hit = hat_hits[(step * 5 + 2) % len(hat_hits)]
            length = min(total-start, len(hat_hit))
            out[start:start+length] += (.67 + rng.uniform(-.06, .06)) * hat_hit[:length]
    # A single quiet early reflection gives depth while retaining a dry studio character.
    dry = out.copy(); delay = int(.026 * SAMPLE_RATE)
    out[delay:] += dry[:-delay] * .025
    peak = float(np.max(np.abs(out)))
    if peak > .96:
        out *= .96 / peak
    return out


def render_reference(
    samples: np.ndarray, source_rate: int, source_bpm: int, target_bpm: int,
    kick_text: str, snare_text: str, hat_text: str, swing: int = 0,
    drums_level: float = .24, pattern_steps: int = 16, rhythm_name: str = "",
) -> np.ndarray:
    if not 40 <= source_bpm <= 240 or not 40 <= target_bpm <= 240:
        raise ValueError("BPM 40–240 arasında olmalı.")
    clean = trim_silence(resample_audio(samples, source_rate), SAMPLE_RATE)
    melody = stretch_pitch_preserving(clean, target_bpm/source_bpm)
    # Start the first audible note on bar 1, after a short pickup for playback.
    pickup = round((60/target_bpm) * SAMPLE_RATE)
    duration = (pickup + len(melody)) / SAMPLE_RATE
    drums = make_drums(duration, target_bpm, parse_steps(kick_text, pattern_steps), parse_steps(snare_text, pattern_steps), parse_steps(hat_text, pattern_steps), swing, pattern_steps, rhythm_name)
    mix = drums * drums_level
    mix[pickup:pickup+len(melody)] += melody * .85
    peak = float(np.max(np.abs(mix)))
    if peak > .95:
        mix *= .95/peak
    fade = min(len(mix), int(.08*SAMPLE_RATE))
    mix[-fade:] *= np.linspace(1, 0, fade)
    return mix


def save_wav(path: str | Path, samples: np.ndarray) -> None:
    sf.write(path, samples, SAMPLE_RATE, subtype="PCM_16")
