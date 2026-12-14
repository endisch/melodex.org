"""Melodex web application. Run as one process; sessions are server-local."""
from __future__ import annotations

import atexit
import io
import json
import logging
import os
import secrets
import shutil
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

import soundfile as sf
from flask import Flask, g, jsonify, redirect, request, send_file, send_from_directory
from werkzeug.exceptions import HTTPException

from audio_engine import SAMPLE_RATE, analyze, make_drums, read_audio, render_reference, resample_audio
import craft_options
from desktop import MAX_AUDIO_SECONDS, MAX_FILE_BYTES, ReferenceAPI
from music_direction import instrument_catalog_public

ROOT = Path(__file__).resolve().parent
HOSTED = os.environ.get('MELODEX_HOSTED') == '1' or bool(os.environ.get('RAILWAY_ENVIRONMENT_ID'))
DATA = Path(os.environ.get('MELODEX_DATA_DIR', ROOT / 'runtime'))
TTL = int(os.environ.get('MELODEX_SESSION_TTL', '1800'))
MAX_SESSIONS = int(os.environ.get('MELODEX_MAX_SESSIONS', '16'))
COOKIE = 'melodex_session'
app = Flask(__name__, static_folder=None)
app.config.update(MAX_CONTENT_LENGTH=MAX_FILE_BYTES + 1_000_000, MAX_FORM_MEMORY_SIZE=1024*1024)
log = logging.getLogger('melodex')


@dataclass
class Session:
    directory: Path
    api: ReferenceAPI
    last_seen: float = field(default_factory=time.monotonic)
    active: int = 0
    lock: threading.RLock = field(default_factory=threading.RLock)


sessions: dict[str, Session] = {}
sessions_lock = threading.RLock()
audio_slots = threading.BoundedSemaphore(2)
stopping = threading.Event()


def dispose(session):
    session.api.shutdown()
    shutil.rmtree(session.directory, ignore_errors=True)


def cleanup():
    with sessions_lock:
        expired = [key for key, value in sessions.items()
                   if not value.active and time.monotonic() - value.last_seen > TTL]
        for key in expired:
            dispose(sessions.pop(key))


def shutdown():
    stopping.set()
    with sessions_lock:
        for session in list(sessions.values()):
            dispose(session)
        sessions.clear()


atexit.register(shutdown)


@app.before_request
def prepare_request():
    # Health checks and static assets must not allocate audio sessions.
    if not request.path.startswith('/api/') or request.path == '/api/health':
        return
    if request.method == 'POST':
        origin = request.headers.get('Origin')
        if request.headers.get('Sec-Fetch-Site') == 'cross-site' or (
                origin and urlsplit(origin).netloc.lower() != request.host.lower()):
            return jsonify(ok=False, message='Bu istek farklı bir siteden gönderildi.'), 403
    cleanup()
    token = request.cookies.get(COOKIE, '')
    with sessions_lock:
        session = sessions.get(token)
        if session is None:
            if len(sessions) >= MAX_SESSIONS:
                return jsonify(ok=False, message='Stüdyo şu an yoğun. Biraz sonra yeniden dene.'), 503
            DATA.mkdir(parents=True, exist_ok=True)
            token = secrets.token_hex(32)
            directory = Path(tempfile.mkdtemp(prefix='session-', dir=DATA))
            session = Session(directory, ReferenceAPI(output_dir=directory / 'references'))
            sessions[token] = session
            g.new_token = token
        session.active += 1
        session.last_seen = time.monotonic()
        g.session = session
    session.lock.acquire()
    g.session_locked = True


@app.after_request
def finish_response(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'same-origin'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Permissions-Policy'] = 'microphone=(self), camera=(), geolocation=()'
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; script-src 'self'; style-src 'self' https://fonts.googleapis.com 'unsafe-inline'; "
        "font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; media-src 'self' blob:; "
        "connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'")
    if request.path.startswith('/api/'):
        response.headers['Cache-Control'] = 'no-store'
    if getattr(g, 'new_token', None):
        response.set_cookie(COOKIE, g.new_token, max_age=TTL, httponly=True,
                            secure=HOSTED, samesite='Lax', path='/')
    elif getattr(g, 'session', None):
        response.set_cookie(COOKIE, request.cookies.get(COOKIE, ''), max_age=TTL,
                            httponly=True, secure=HOSTED, samesite='Lax', path='/')
    return response


@app.teardown_request
def release_request(_error):
    session = getattr(g, 'session', None)
    if session:
        if getattr(g, 'session_locked', False):
            session.lock.release()
        with sessions_lock:
            session.active -= 1
            session.last_seen = time.monotonic()


@app.errorhandler(HTTPException)
def http_error(error):
    messages = {413: 'Ses dosyası 100 MB’tan küçük olmalı.', 404: 'Bu sayfa bulunamadı.',
                400: 'Gönderilen bilgiler okunamadı.', 405: 'Bu işlem desteklenmiyor.'}
    return jsonify(ok=False, message=messages.get(error.code, 'İstek tamamlanamadı.')), error.code



@app.get('/download/windows')
def download_windows():
    """Stable public link following the release that is currently advertised."""
    try:
        payload = json.loads((ROOT / 'ui/updates/windows.json').read_text(encoding='utf-8'))['payload']
        version = payload['version']
        import re
        if not re.fullmatch(r'\d+\.\d+\.\d+', version):
            raise ValueError('Invalid version')
        expected = f'https://github.com/endisch/melodex-releases/releases/download/v{version}/Melodex-Setup-{version}-x64.exe'
        if payload['url'] != expected:
            raise ValueError('Invalid release source')
        response = redirect(expected, code=302)
        response.headers['Cache-Control'] = 'no-store'
        return response
    except (OSError, ValueError, KeyError, TypeError):
        return {'ok': False, 'message': 'Kurulum dosyası şu anda hazır değil. Biraz sonra yeniden dene.'}, 503

@app.get('/api/health')
def health():
    return jsonify(ok=True, application='melodex', version='2.1.0')


@app.get('/')
def index():
    if request.host.split(':')[0].lower() == 'melodex.org':
        return redirect('https://www.melodex.org/', 308)
    return send_from_directory(ROOT / 'ui', 'index.html')


@app.get('/<path:filename>')
def static_file(filename):
    return send_from_directory(ROOT / 'ui', filename)


@app.get('/api/reference')
def reference():
    path = g.session.api.last_reference_path
    if not path or not path.is_file():
        return jsonify(ok=False, message='Önce bir referans dosyası hazırla.'), 404
    return send_file(io.BytesIO(path.read_bytes()), mimetype='audio/wav',
                     as_attachment=True, download_name='melodex-referans.wav')


def public_result(result):
    return {key: value for key, value in result.items() if key not in ('output_dir', 'wav_path')}


def upload(api):
    uploaded = request.files.get('file')
    if uploaded is None or not uploaded.filename:
        raise ValueError('Önce bir ses dosyası seç.')
    name = Path(uploaded.filename.replace('\\', '/')).name[:180]
    suffix = Path(name).suffix.lower()
    if suffix not in ('.wav', '.mp3', '.flac', '.ogg', '.m4a', '.mp4', '.webm', '.aac', '.opus'):
        raise ValueError('WAV, MP3, FLAC, OGG, M4A veya WebM ses dosyası seç.')
    path = g.session.directory / ('upload' + suffix)
    try:
        uploaded.save(path)
        if path.stat().st_size > MAX_FILE_BYTES:
            raise ValueError('Ses dosyası 100 MB’tan küçük olmalı.')
        samples, rate = read_audio(path, max_duration=MAX_AUDIO_SECONDS)
        if not len(samples):
            raise ValueError('Ses kaydı boş görünüyor.')
        samples = resample_audio(samples, rate, SAMPLE_RATE)
        rate = SAMPLE_RATE
        info = analyze(samples[:min(len(samples), 30*rate)], rate)
        info['duration'] = round(len(samples)/rate, 1)
        api.clear_audio()
        api.audio, api.sample_rate = samples, rate
        api.source_name = name
        api.source_origin = 'recording' if request.headers.get('X-Audio-Origin') == 'recording' else 'upload'
        api.detected_bpm = info.get('bpm')
        if api.source_origin == 'recording':
            try:
                bpm = int(request.headers.get('X-Recorded-Bpm', ''))
                if 40 <= bpm <= 240:
                    api.detected_bpm = bpm
            except ValueError:
                pass
        return jsonify(ok=True, name=name, analysis=info, origin=api.source_origin,
                       source_bpm=api.detected_bpm)
    finally:
        path.unlink(missing_ok=True)


@app.post('/api/<action>')
def api_action(action):
    api = g.session.api
    allowed = {'bootstrap', 'creative_options', 'generate', 'suggest_gear', 'clear_audio',
               'upload', 'preview_rhythm', 'preview_reference'}
    if action not in allowed:
        return jsonify(ok=False, message='Bu işlem bulunamadı.'), 404
    heavy = action in {'upload', 'generate', 'preview_rhythm', 'preview_reference'}
    if heavy and not audio_slots.acquire(blocking=False):
        return jsonify(ok=False, message='Bir ses işlemi sürüyor. Birkaç saniye sonra yeniden dene.'), 429
    try:
        if action == 'upload':
            return upload(api)
        if (request.content_length or 0) > 128_000:
            return jsonify(ok=False, message='Şarkı bilgileri çok uzun. Daha kısa bir metinle dene.'), 400
        data = request.get_json(silent=False) if request.content_length else {}
        if not isinstance(data, dict):
            raise ValueError('İstek bir bilgi nesnesi içermeli.')
        if len(str(data.get('brief', ''))) > 10000 or len(str(data.get('lyrics', ''))) > 20000:
            raise ValueError('Şarkı fikri veya sözler çok uzun. Daha kısa bir metinle dene.')
        if action == 'bootstrap':
            return jsonify(ok=True, presets=api.presets, hosted=HOSTED,
                           genres=json.loads((ROOT/'ui/genres.json').read_text(encoding='utf-8')),
                           genre_groups=json.loads((ROOT/'ui/genre-catalogue.json').read_text(encoding='utf-8')),
                           instrument_groups=instrument_catalog_public(), craft=craft_options.public_catalog(),
                           max_file_bytes=MAX_FILE_BYTES, max_audio_seconds=MAX_AUDIO_SECONDS)
        if action == 'clear_audio':
            result = api.clear_audio()
            for file in (g.session.directory / 'references').glob('*.wav'):
                file.unlink(missing_ok=True)
        elif action == 'suggest_gear':
            result = api.suggest_gear(data.get('instruments', ''), data.get('vocals', ''))
        elif action == 'creative_options':
            result = api.creative_options(data)
        elif action == 'generate':
            for file in (g.session.directory / 'references').glob('*.wav'):
                file.unlink(missing_ok=True)
            result = api.generate(data)
        else:
            bpm, swing, level, steps, kick, snare, hat = api._rhythm_values(data)
            if action == 'preview_rhythm':
                duration = min(30, 8*steps*60/bpm/4)
                samples = make_drums(duration, bpm, kick, snare, hat, swing, steps,
                                     str(data.get('rhythm', ''))) * max(.3, level*1.8)
            else:
                if api.audio is None:
                    raise ValueError('Önce bir ses kaydı ekle.')
                source_bpm = int(data.get('source_bpm') or api.detected_bpm or bpm)
                if not 40 <= source_bpm <= 240:
                    raise ValueError('Kaynak tempo 40–240 BPM arasında olmalı.')
                samples = render_reference(api.audio[:60*api.sample_rate], api.sample_rate,
                    source_bpm, bpm, str(data.get('kick', '')), str(data.get('snare', '')),
                    str(data.get('hat', '')), swing, level, steps, str(data.get('rhythm', '')))
            buffer = io.BytesIO()
            sf.write(buffer, samples[:60*SAMPLE_RATE], SAMPLE_RATE, format='WAV', subtype='PCM_16')
            buffer.seek(0)
            return send_file(buffer, mimetype='audio/wav')
        return jsonify(public_result(result)), 200 if result.get('ok') else 400
    except (ValueError, TypeError, sf.LibsndfileError) as error:
        return jsonify(ok=False, message=str(error)), 400
    except HTTPException:
        raise
    except Exception:
        log.exception('Request failed: %s', action)
        return jsonify(ok=False, message='İşlem tamamlanamadı. Bilgilerini kontrol edip yeniden dene.'), 500
    finally:
        if heavy:
            audio_slots.release()


def housekeeping():
    while not stopping.wait(60):
        cleanup()


if __name__ == '__main__':
    from waitress import serve
    logging.basicConfig(level=logging.INFO)
    threading.Thread(target=housekeeping, daemon=True).start()
    port = int(os.environ.get('PORT', '8765'))
    host = os.environ.get('HOST', '0.0.0.0' if HOSTED or os.environ.get('PORT') else '127.0.0.1')
    print(f'Melodex hazır: http://{host}:{port}', flush=True)
    serve(app, host=host, port=port, threads=6, max_request_body_size=MAX_FILE_BYTES+1_000_000,
          channel_timeout=120, connection_limit=100, clear_untrusted_proxy_headers=True)
