"""Versioned project archives. Never extract user archive paths or execute content."""
from __future__ import annotations

import io
import json
import os
import tempfile
import zipfile
from pathlib import Path

MAX_ARCHIVE = 150 * 1024 * 1024
MAX_JSON = 2 * 1024 * 1024
ALLOWED = {'project.json', 'source.wav', 'reference.wav'}


def atomic_write(path: Path, content: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.melodex-', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def save_project(path, state, source=None, reference=None):
    if not isinstance(state, dict):
        raise ValueError('Proje bilgileri okunamadı.')
    document = {'application': 'Melodex', 'format_version': 1, 'state': state}
    encoded = json.dumps(document, ensure_ascii=False, allow_nan=False).encode('utf-8')
    if len(encoded) > MAX_JSON:
        raise ValueError('Proje metinleri çok uzun.')
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=3) as archive:
        archive.writestr('project.json', encoded)
        if source:
            archive.writestr('source.wav', source)
        if reference:
            archive.writestr('reference.wav', reference)
    atomic_write(Path(path), buffer.getvalue())


def read_project(path):
    path = Path(path)
    if path.stat().st_size > MAX_ARCHIVE:
        raise ValueError('Bu proje dosyası çok büyük.')
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        if len(entries) > 3 or len({e.filename for e in entries}) != len(entries):
            raise ValueError('Proje dosyasının yapısı geçerli değil.')
        if any(e.filename not in ALLOWED or e.file_size > MAX_ARCHIVE for e in entries):
            raise ValueError('Proje dosyasının içeriği desteklenmiyor.')
        if sum(e.file_size for e in entries) > MAX_ARCHIVE:
            raise ValueError('Projenin açılmış boyutu çok büyük.')
        meta = archive.getinfo('project.json')
        if meta.file_size > MAX_JSON:
            raise ValueError('Proje bilgileri çok uzun.')
        document = json.loads(archive.read('project.json').decode('utf-8'))
        if document.get('application') != 'Melodex' or document.get('format_version') != 1:
            raise ValueError('Bu dosya desteklenen bir Melodex projesi değil.')
        state = document.get('state')
        if not isinstance(state, dict) or not isinstance(state.get('form'), dict):
            raise ValueError('Şarkı bilgileri projede bulunamadı.')
        return state, {name: archive.read(name) for name in ('source.wav', 'reference.wav')
                       if name in archive.namelist()}
