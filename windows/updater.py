"""Signed, HTTPS-only update feed. Only verified installers can be staged."""
from __future__ import annotations
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import urllib.request
from urllib.parse import urlsplit

FEED = 'https://www.melodex.org/updates/windows.json'
MAX_INSTALLER = 600 * 1024 * 1024


def canonical(payload):
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def version_tuple(value):
    if not re.fullmatch(r'\d+\.\d+\.\d+', value):
        raise ValueError('Geçersiz sürüm numarası.')
    return tuple(map(int, value.split('.')))


def verify_manifest(document, public_key):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    payload = document['payload']
    Ed25519PublicKey.from_public_bytes(public_key).verify(base64.b64decode(document['signature'], validate=True), canonical(payload))
    version = payload['version']
    version_tuple(version)
    expected = f'https://github.com/endisch/melodex-releases/releases/download/v{version}/Melodex-Setup-{version}-x64.exe'
    if payload['url'] != expected or not re.fullmatch('[0-9a-f]{64}', payload['sha256']):
        raise ValueError('Güncellemenin kaynağı doğrulanamadı.')
    if not isinstance(payload['size'], int) or not 1_000_000 <= payload['size'] <= MAX_INSTALLER:
        raise ValueError('Güncelleme boyutu geçerli değil.')
    notes = payload.get('notes', '')
    if not isinstance(notes, str) or len(notes) > 2000:
        raise ValueError('Sürüm notları geçerli değil.')
    return payload


def release_notes(payload, limit=600):
    """Plain-text notes from a verified payload, trimmed for a dialog."""
    notes = payload.get('notes', '') if isinstance(payload, dict) else ''
    if not isinstance(notes, str):
        return ''
    lines = [line.rstrip() for line in notes.replace('\r', '').split('\n')]
    text = re.sub(r'\n{3,}', '\n\n', '\n'.join(lines)).strip()
    return text if len(text) <= limit else text[:limit - 1].rstrip() + '…'


def installer_arguments(relaunch=False):
    """Silent per-user install; /RELAUNCH=1 makes the new setup start Melodex afterwards."""
    arguments = ['/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/SP-']
    if relaunch:
        arguments.append('/RELAUNCH=1')
    return arguments


def verified_file(path, payload):
    path = Path(path)
    if not path.is_file() or path.stat().st_size != payload['size']:
        return False
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest() == payload['sha256']


def check_and_stage(current, public_key, directory, url=FEED, on_progress=None):
    if urlsplit(url).scheme != 'https':
        raise ValueError('Güvenli bağlantı gerekiyor.')
    request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 MelodexUpdater/1.0', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(request, timeout=20) as response:
        raw = response.read(64_001)
        if len(raw) > 64_000:
            raise ValueError('Güncelleme bilgisi çok uzun.')
    payload = verify_manifest(json.loads(raw), public_key)
    if version_tuple(payload['version']) <= version_tuple(current):
        return None
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"Melodex-Setup-{payload['version']}-x64.exe"
    if verified_file(target, payload):
        return target, payload
    temporary = target.with_suffix('.download')
    try:
        request = urllib.request.Request(payload['url'], headers={'User-Agent': 'MelodexUpdater/1.0'})
        with urllib.request.urlopen(request, timeout=60) as response, temporary.open('wb') as stream:
            if urlsplit(response.url).scheme != 'https' or urlsplit(response.url).hostname not in {'github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'}:
                raise ValueError('İndirme adresi doğrulanamadı.')
            count = 0
            if on_progress:
                on_progress({'state': 'downloading', 'version': payload['version'], 'received': 0, 'size': payload['size']})
            while chunk := response.read(1024*1024):
                count += len(chunk)
                if count > payload['size']:
                    raise ValueError('Güncellemenin boyutu değişti.')
                stream.write(chunk)
                if on_progress:
                    on_progress({'state': 'downloading', 'version': payload['version'], 'received': count, 'size': payload['size']})
        if not verified_file(temporary, payload):
            raise ValueError('İndirilen güncellemenin doğrulaması başarısız.')
        os.replace(temporary, target)
        return target, payload
    finally:
        temporary.unlink(missing_ok=True)
