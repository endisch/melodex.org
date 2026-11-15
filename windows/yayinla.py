#!/usr/bin/env python3
"""Melodex Windows yayın hattı. Yayıncının kendi bilgisayarında çalışır.

`main` dalındaki sürüm numarası (windows/melodex_windows.py) henüz yayınlanmamışsa o sürümü derler,
sınar, güncelleme bildirimini imzalar, kurulum dosyasını GitHub sürümü olarak yayınlar, imzalı
bildirimi `main` dalına gönderir ve canlı beslemenin yeni sürümü gösterdiğini doğrular.
Sürüm notları `windows/surum-notlari.txt` dosyasından gelir.

İmza anahtarı yalnızca %LOCALAPPDATA%\\MelodexPublisher\\update-key.pem içindedir;
depoya, kurulum dosyasına, sürüme veya buluta hiçbir zaman gönderilmez.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

SOURCE_REPO = 'endisch/melodex'
RELEASES_REPO = 'endisch/melodex-releases'
FEED_URL = 'https://www.melodex.org/updates/windows.json'
TAG_RE = re.compile(r'^v(\d+)\.(\d+)\.(\d+)$')
MAX_FAILURES = 2
NOTES_LIMIT = 1800


class PipelineError(RuntimeError):
    pass


# ---------------------------------------------------------------- pure helpers

def tag_version(tag: str) -> tuple[int, int, int]:
    match = TAG_RE.fullmatch(tag)
    if not match:
        raise ValueError(f'Geçersiz sürüm etiketi: {tag}')
    return tuple(int(part) for part in match.groups())  # type: ignore[return-value]


def source_version(app_source: str) -> str | None:
    match = re.search(r"^VERSION = '(\d+\.\d+\.\d+)'", app_source, re.M)
    return match.group(1) if match else None


def declared_versions(source: Path) -> dict[str, str]:
    """Version strings as written in the files that must always agree."""
    def read(name):
        return (source / name).read_text(encoding='utf-8-sig')

    def first(pattern, text):
        match = re.search(pattern, text, re.M)
        return match.group(1).strip() if match else ''

    app, iss, info, server = (read('windows/melodex_windows.py'), read('windows/Melodex.iss'),
                              read('windows/version.txt'), read('server.py'))
    filevers = re.search(r'filevers=\((\d+),(\d+),(\d+),0\)', info)
    return {
        'melodex_windows.py': first(r"^VERSION = '([^']+)'", app),
        'Melodex.iss AppVersion': first(r'^AppVersion=(.+)$', iss),
        'Melodex.iss dosya adı': first(r'^OutputBaseFilename=Melodex-Setup-(.+)-x64$', iss),
        'Melodex.iss VersionInfoVersion': first(r'^VersionInfoVersion=(\d+\.\d+\.\d+)\.0$', iss),
        'version.txt FileVersion': first(r"StringStruct\('FileVersion','([^']+)'\)", info),
        'version.txt filevers': '.'.join(filevers.groups()) if filevers else '',
        'server.py sağlık': first(r"version='(\d+\.\d+\.\d+)'", server),
    }


def check_versions(source: Path, version: str) -> None:
    wrong = {name: value for name, value in declared_versions(source).items() if value != version}
    if wrong:
        detail = ', '.join(f'{name}={value or "bulunamadı"}' for name, value in wrong.items())
        raise PipelineError(f'Sürüm numaraları birbiriyle uyuşmuyor (beklenen {version}): {detail}')


def public_hex_from_pem(path: Path) -> str:
    from cryptography.hazmat.primitives import serialization
    key = serialization.load_pem_private_key(Path(path).read_bytes(), password=None)
    return key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()


def clean_notes(text: str, version: str) -> str:
    notes = (text or '').replace('\r', '').strip()
    notes = re.sub(r'\n{3,}', '\n\n', notes)
    if not notes:
        notes = f'Melodex {version}'
    return notes[:NOTES_LIMIT]


def release_body(version: str, notes: str, sha256: str) -> str:
    return (f'{notes}\n\nSHA-256 (Melodex-Setup-{version}-x64.exe): {sha256}\n\n'
            'Windows 10 ve 11, 64 bit. Web stüdyosu ve indirme: https://www.melodex.org\n')


def decide(tag_ver, published: bool, feed_ver, failures: int, forced: bool) -> str:
    """'build' | 'feed' | 'skip' for the newest tag."""
    if failures >= MAX_FAILURES and not forced:
        return 'skip'
    if published:
        return 'feed' if feed_ver is None or feed_ver < tag_ver else 'skip'
    return 'build'


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


# ------------------------------------------------------------------- pipeline

class Pipeline:
    def __init__(self, options):
        self.o = options
        self.home = Path(options.calisma)
        self.out = self.home / 'cikti'
        self.out.mkdir(parents=True, exist_ok=True)
        self.depo = Path(options.depo)
        self.git, self.gh, self.py = options.git, options.gh, options.py
        self.log_file = (self.home / 'yayin.log').open('a', encoding='utf-8')
        self.key = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'MelodexPublisher' / 'update-key.pem'
        self.env = {**os.environ, 'PYTHONUTF8': '1', 'GH_PROMPT_DISABLED': '1', 'GIT_TERMINAL_PROMPT': '0'}

    # ---- logging and status
    def log(self, text=''):
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {text}"
        self.log_file.write(line + '\n')
        self.log_file.flush()
        try:
            print(text, flush=True)
        except UnicodeEncodeError:
            print(text.encode('ascii', 'replace').decode(), flush=True)

    def status(self, text, final=False):
        self.log(('=== ' if not final else '*** ') + text)
        (self.home / 'DURUM.txt').write_text(text if final else f'CALISIYOR: {text}', encoding='utf-8')

    def notify(self, text):
        if self.o.otomatik:
            (self.home / 'bildirim.txt').write_text(text, encoding='utf-8')

    # ---- command runner
    def run(self, cmd, cwd=None, timeout=None, check=True, quiet=False):
        cmd = [str(part) for part in cmd]
        if not quiet:
            self.log('$ ' + ' '.join(cmd))
        process = subprocess.Popen(cmd, cwd=cwd, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   encoding='utf-8', errors='replace')
        timer = threading.Timer(timeout, process.kill) if timeout else None
        if timer:
            timer.start()
        lines = []
        try:
            for line in process.stdout:
                lines.append(line)
                if not quiet:
                    self.log(line.rstrip())
            process.wait()
        finally:
            if timer:
                timer.cancel()
        output = ''.join(lines)
        if check and process.returncode != 0:
            raise PipelineError(f'Komut başarısız ({process.returncode}): {cmd[0]} {" ".join(cmd[1:3])}')
        return process.returncode, output

    def gh_json(self, *args, allow_404=False):
        code, output = self.run([self.gh, 'api', *args], check=False, quiet=True)
        if code != 0:
            if allow_404 and ('404' in output or 'Not Found' in output):
                return None
            raise PipelineError(f'GitHub isteği başarısız: gh api {args[0]} → {output.strip()[:200]}')
        return json.loads(output) if output.strip() else {}

    # ---- locking and failure memory
    def try_lock(self):
        lock = self.home / 'yayin.kilit'
        if lock.exists() and time.time() - lock.stat().st_mtime < 3 * 3600:
            return None
        lock.write_text(str(os.getpid()), encoding='utf-8')
        return lock

    def failures(self, key):
        path = self.home / 'basarisiz' / f'{key}.txt'
        try:
            return int(path.read_text(encoding='utf-8').split('\n', 1)[0])
        except (OSError, ValueError):
            return 0

    def record_failure(self, key, error):
        folder = self.home / 'basarisiz'
        folder.mkdir(exist_ok=True)
        (folder / f'{key}.txt').write_text(f'{self.failures(key) + 1}\n{error}\n', encoding='utf-8')

    # ---- repository access
    def guard_depo(self):
        """The pipeline hard-resets its clone, so it only ever touches the clone the setup script made."""
        marker = self.depo / '.git' / 'melodex-yayin-depo'
        if not marker.is_file():
            raise PipelineError(f'{self.depo} yayın hattının kendi kopyası değil; kur-yayin-hatti.bat çalıştırılmalı.')

    def sync(self):
        """Fetch and return the commit id of origin/main."""
        self.run([self.git, '-C', self.depo, 'fetch', '--tags', '--force', '--prune', 'origin'], quiet=True)
        return self.run([self.git, '-C', self.depo, 'rev-parse', 'origin/main'], quiet=True)[1].strip()

    def show(self, ref, path):
        code, text = self.run([self.git, '-C', self.depo, 'show', f'{ref}:{path}'], check=False, quiet=True)
        return text if code == 0 else None

    def preflight(self):
        problems = []
        for label, path in (('python', self.py), ('Inno Setup', self.o.iscc), ('FFmpeg klasörü', self.o.ffmpeg),
                            ('git', self.git), ('GitHub CLI', self.gh)):
            if not (Path(path).exists() or shutil.which(str(path))):
                problems.append(f'{label} bulunamadı: {path}')
        if not self.key.is_file():
            problems.append(f'İmza anahtarı bulunamadı: {self.key}')
        else:
            code, text = self.run([self.git, '-C', self.depo, 'show', 'origin/main:windows/update-public-key.hex'], check=False, quiet=True)
            try:
                if code != 0 or public_hex_from_pem(self.key) != text.strip():
                    problems.append('İmza anahtarı main dalındaki doğrulama anahtarıyla uyuşmuyor.')
            except Exception as error:  # noqa: BLE001
                problems.append(f'İmza anahtarı okunamadı: {error.__class__.__name__}')
        code, _ = self.run([self.gh, 'auth', 'status'], check=False, quiet=True)
        if code != 0:
            problems.append('GitHub oturumu yok; kur-yayin-hatti.bat ile giriş yapılmalı.')
        else:
            for repo in (SOURCE_REPO, RELEASES_REPO):
                code, output = self.run([self.gh, 'api', f'repos/{repo}', '--jq', '.permissions.push'], check=False, quiet=True)
                if code != 0 or output.strip() != 'true':
                    problems.append(f'{repo} deposuna yazma yetkisi yok.')
        return problems

    def feed_version_on_main(self):
        code, text = self.run([self.git, '-C', self.depo, 'show', 'origin/main:ui/updates/windows.json'], check=False, quiet=True)
        try:
            return tag_version('v' + json.loads(text)['payload']['version']) if code == 0 else None
        except (ValueError, KeyError, TypeError):
            return None

    def published_release(self, tag):
        release = self.gh_json(f'repos/{RELEASES_REPO}/releases/tags/{tag}', allow_404=True)
        return None if not release or release.get('draft') else release

    # ---- build
    def build(self, ref, version):
        source = self.out / 'kaynak'
        if source.exists():
            self.run([self.git, '-C', self.depo, 'worktree', 'remove', '--force', source], check=False, quiet=True)
            shutil.rmtree(source, ignore_errors=True)
        self.run([self.git, '-C', self.depo, 'worktree', 'prune'], quiet=True)
        self.run([self.git, '-C', self.depo, 'worktree', 'add', '--detach', source, ref])
        check_versions(source, version)
        repo_key = (source / 'windows/update-public-key.hex').read_text(encoding='ascii').strip()
        if public_hex_from_pem(self.key) != repo_key:
            raise PipelineError('İmza anahtarı depodaki doğrulama anahtarıyla uyuşmuyor; yayın durduruldu.')
        shutil.copytree(self.o.ffmpeg, source / 'windows' / 'ffmpeg', dirs_exist_ok=True)

        dist, work = self.out / 'dist', self.out / 'build'
        for old in (dist, work):
            shutil.rmtree(old, ignore_errors=True)
        windows = source / 'windows'
        self.status('Arayüz ve görseller hazırlanıyor')
        self.run([self.py, windows / 'prepare_assets.py'], cwd=self.out)
        self.status('Testler çalışıyor')
        self.run([self.py, '-m', 'unittest', 'discover', '-s', source, '-p', 'test_*.py'], cwd=self.out)
        self.run([self.py, '-m', 'unittest', 'discover', '-s', windows, '-p', 'test_*.py'], cwd=self.out)
        self.status('Uygulama paketleniyor (PyInstaller)')
        self.run([self.py, '-m', 'PyInstaller', '--noconfirm', '--distpath', dist, '--workpath', work, windows / 'Melodex.spec'], cwd=self.out)
        self.status('Kurulum dosyası oluşturuluyor (Inno Setup)')
        release_dir = Path(self.o.surum_klasoru)
        release_dir.mkdir(parents=True, exist_ok=True)
        installer = release_dir / f'Melodex-Setup-{version}-x64.exe'
        installer.unlink(missing_ok=True)
        self.run([self.o.iscc, f'/DAppBuild={dist / "Melodex"}', f'/DReleaseDir={release_dir}', windows / 'Melodex.iss'])
        if not installer.is_file():
            raise PipelineError(f'Kurulum dosyası oluşmadı: {installer}')

        self.status('Paketlenen uygulama kendini sınıyor')
        report = self.out / 'self-test.json'
        report.unlink(missing_ok=True)
        process = subprocess.Popen([dist / 'Melodex' / 'Melodex.exe', '--self-test', report, '--data-dir', self.out / 'test-data'], env=self.env)
        try:
            process.wait(timeout=240)
        except subprocess.TimeoutExpired:
            process.kill()
            raise PipelineError('Kendini sınama zaman aşımına uğradı.')
        if not report.is_file():
            raise PipelineError('Kendini sınama raporu oluşmadı.')
        result = json.loads(report.read_text(encoding='utf-8-sig'))
        if not result.get('ok') or result.get('version') != version:
            raise PipelineError(f'Kendini sınama başarısız: {result.get("error") or result.get("version")}')
        self.log(f'Kendini sınama başarılı, sürüm {result["version"]}')
        return source, installer

    # ---- signing, release, feed
    def sign(self, source, installer, version, notes):
        notes_file = self.out / 'surum-notlari.txt'
        notes_file.write_text(notes, encoding='utf-8')
        feed = self.out / 'windows.json'
        self.run([self.py, source / 'windows' / 'release_manifest.py', '--key', self.key, '--installer', installer,
                  '--version', version, '--notes-file', notes_file, '--output', feed], cwd=source / 'windows')
        sys.path.insert(0, str(source / 'windows'))
        try:
            import updater
            public = bytes.fromhex((source / 'windows/update-public-key.hex').read_text(encoding='ascii').strip())
            payload = updater.verify_manifest(json.loads(feed.read_text(encoding='utf-8')), public)
        finally:
            sys.path.pop(0)
        if payload['version'] != version or payload['sha256'] != sha256_of(installer):
            raise PipelineError('İmzalanan bildirim kurulum dosyasıyla uyuşmuyor.')
        return feed

    def publish(self, tag, version, installer, notes):
        sha = sha256_of(installer)
        stale = [r for r in self.gh_json(f'repos/{RELEASES_REPO}/releases?per_page=100') if r['tag_name'] == tag and r['draft']]
        for release in stale:
            self.log(f'Önceki yarım kalmış {tag} taslağı siliniyor.')
            self.run([self.gh, 'api', '-X', 'DELETE', f'repos/{RELEASES_REPO}/releases/{release["id"]}'], quiet=True)
        body = self.out / 'surum-govdesi.md'
        body.write_text(release_body(version, notes, sha), encoding='utf-8')
        self.run([self.gh, 'release', 'create', tag, installer, '--repo', RELEASES_REPO, '--title', f'Melodex {version}',
                  '--notes-file', body, '--target', 'main', '--draft'], timeout=3600)
        drafts = [r for r in self.gh_json(f'repos/{RELEASES_REPO}/releases?per_page=100') if r['tag_name'] == tag and r['draft']]
        if len(drafts) != 1:
            raise PipelineError('Taslak sürüm bulunamadı.')
        asset = [a for a in drafts[0]['assets'] if a['name'] == installer.name]
        size = installer.stat().st_size
        if not asset or asset[0]['size'] != size or asset[0]['state'] != 'uploaded':
            raise PipelineError('Kurulum dosyası GitHub’a eksiksiz yüklenmedi.')
        digest = asset[0].get('digest')
        if digest and digest != f'sha256:{sha}':
            raise PipelineError('GitHub’daki dosyanın özeti yerel dosyayla uyuşmuyor.')
        self.run([self.gh, 'api', '-X', 'PATCH', f'repos/{RELEASES_REPO}/releases/{drafts[0]["id"]}',
                  '-F', 'draft=false', '-f', 'make_latest=true'], quiet=True)
        self.verify_public(version, size)

    def verify_public(self, version, size):
        url = f'https://github.com/{RELEASES_REPO}/releases/download/v{version}/Melodex-Setup-{version}-x64.exe'
        request = urllib.request.Request(url, headers={'Range': 'bytes=0-0', 'User-Agent': 'MelodexYayin/1.0'})
        for attempt in range(6):
            try:
                with urllib.request.urlopen(request, timeout=40) as response:
                    total = (response.headers.get('Content-Range') or '').rpartition('/')[2] or response.headers.get('Content-Length')
                    if response.status in (200, 206) and int(total) in (size, 1):
                        self.log(f'Herkese açık indirme bağlantısı çalışıyor: {url}')
                        return
            except (urllib.error.URLError, ValueError, TypeError):
                pass
            time.sleep(10)
        raise PipelineError('Herkese açık indirme bağlantısı doğrulanamadı.')

    def push_feed(self, tag, version, feed) -> bool:
        self.status('Güncelleme bildirimi yayınlanıyor (main)')
        git = [self.git, '-C', self.depo]
        for attempt in range(2):
            self.run([*git, 'fetch', 'origin', 'main'], quiet=True)
            self.run([*git, 'checkout', '-f', 'main'], quiet=True)
            self.run([*git, 'reset', '--hard', 'origin/main'], quiet=True)
            current = self.feed_version_on_main()
            if current and current >= tag_version(tag):
                self.log('Depodaki bildirim zaten bu sürümde veya daha yeni; değiştirilmedi.')
                return current == tag_version(tag)
            shutil.copyfile(feed, self.depo / 'ui' / 'updates' / 'windows.json')
            self.run([*git, 'add', 'ui/updates/windows.json'], quiet=True)
            name = self.run([*git, 'config', 'user.name'], check=False, quiet=True)[1].strip() or 'Melodex Yayın'
            email = self.run([*git, 'config', 'user.email'], check=False, quiet=True)[1].strip() or 'yayin@melodex.org'
            self.run([*git, '-c', f'user.name={name}', '-c', f'user.email={email}', 'commit', '-m',
                      f'Melodex {version}: imzalı Windows güncelleme bildirimi\n\nYayın hattı tarafından, {tag} sürümü yayınlandıktan sonra oluşturuldu.'], quiet=True)
            code, output = self.run([*git, 'push', 'origin', 'main'], check=False)
            if code == 0:
                return True
            self.log('Gönderim reddedildi, yeniden deneniyor.')
        raise PipelineError('Güncelleme bildirimi main dalına gönderilemedi.')

    def wait_live(self, version, sha256):
        self.status('Canlı güncelleme beslemesi doğrulanıyor')
        deadline = time.time() + 15 * 60
        while time.time() < deadline:
            try:
                request = urllib.request.Request(FEED_URL, headers={'Cache-Control': 'no-cache', 'User-Agent': 'MelodexYayin/1.0'})
                with urllib.request.urlopen(request, timeout=30) as response:
                    payload = json.loads(response.read(64_001))['payload']
                if payload['version'] == version and payload['sha256'] == sha256:
                    self.log('Canlı besleme yeni sürümü gösteriyor.')
                    return
            except (urllib.error.URLError, ValueError, KeyError, TypeError):
                pass
            time.sleep(20)
        raise PipelineError('Canlı besleme 15 dakika içinde yeni sürümü göstermedi (Railway dağıtımını kontrol et).')

    # ---- orchestration
    def quiet_log(self, text):
        if not self.o.otomatik:
            self.log(text)

    def execute(self):
        sha = self.sync()
        version = source_version(self.show(sha, 'windows/melodex_windows.py') or '')
        if not version:
            raise PipelineError('main dalında sürüm numarası okunamadı.')
        tag = f'v{version}'
        self.key_id = f'{tag}-{sha[:8]}'
        forced = not self.o.otomatik
        if self.failures(self.key_id) >= MAX_FAILURES and not forced:
            self.quiet_log(f'{tag}: bu kayıtta iki kez başarısız oldu; yeni bir kayıt gelene veya yayinla.bat elle çalıştırılana kadar denenmeyecek.')
            return 0
        published = self.published_release(tag)
        action = decide(tag_version(tag), bool(published), self.feed_version_on_main(), self.failures(self.key_id), forced)
        if action == 'skip':
            self.quiet_log(f'{tag}: yapılacak bir şey yok.')
            return 0
        problems = self.preflight()
        if problems:
            raise PipelineError('Ön kontrol başarısız: ' + ' | '.join(problems))
        notes = clean_notes(self.show(sha, 'windows/surum-notlari.txt') or '', version)
        self.log(f'{tag} yayınlanacak (kayıt {sha[:8]}).')
        if action == 'build':
            source, installer = self.build(sha, version)
            feed = self.sign(source, installer, version, notes)
            self.status(f'{tag} GitHub’a yükleniyor ve yayınlanıyor')
            self.publish(tag, version, installer, notes)
        else:
            self.status(f'{tag} yayınlanmış ama bildirim eksik; yalnızca bildirim tamamlanıyor')
            installer = Path(self.o.surum_klasoru) / f'Melodex-Setup-{version}-x64.exe'
            asset = [a for a in published['assets'] if a['name'] == installer.name]
            if not installer.is_file() or not asset or asset[0].get('digest') != f'sha256:{sha256_of(installer)}':
                raise PipelineError('Bu bilgisayardaki kurulum dosyası yayınlanmış dosyayla eşleşmiyor; bildirim imzalanamadı.')
            source = self.out / 'kaynak'
            self.run([self.git, '-C', self.depo, 'worktree', 'prune'], quiet=True)
            shutil.rmtree(source, ignore_errors=True)
            self.run([self.git, '-C', self.depo, 'worktree', 'add', '--detach', source, sha])
            feed = self.sign(source, installer, version, notes)
        sha256 = sha256_of(installer)
        if self.push_feed(tag, version, feed):
            self.wait_live(version, sha256)
        self.tag_source(tag, sha, notes)
        report = {'tag': tag, 'version': version, 'commit': sha, 'sha256': sha256, 'size': installer.stat().st_size,
                  'release': f'https://github.com/{RELEASES_REPO}/releases/tag/{tag}', 'time': time.strftime('%Y-%m-%d %H:%M:%S')}
        (self.home / 'rapor.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        self.status(f'BITTI: {tag} yayında', final=True)
        self.notify(f'Melodex {version} yayınlandı. Uygulamalar kendiliğinden güncellenecek.')
        (self.home / 'basarisiz' / f'{self.key_id}.txt').unlink(missing_ok=True)
        return 0

    def tag_source(self, tag, sha, notes):
        """Record the released commit in the source repository (best effort; the release is already live)."""
        try:
            _, remote = self.run([self.git, '-C', self.depo, 'ls-remote', '--tags', 'origin', tag], quiet=True)
            if remote.strip():
                return
            name = self.run([self.git, '-C', self.depo, 'config', 'user.name'], check=False, quiet=True)[1].strip() or 'Melodex Yayın'
            email = self.run([self.git, '-C', self.depo, 'config', 'user.email'], check=False, quiet=True)[1].strip() or 'yayin@melodex.org'
            self.run([self.git, '-C', self.depo, '-c', f'user.name={name}', '-c', f'user.email={email}', 'tag', '-a', tag, sha, '-m', notes], quiet=True)
            self.run([self.git, '-C', self.depo, 'push', 'origin', f'refs/tags/{tag}'], quiet=True)
        except Exception as error:  # noqa: BLE001
            self.log(f'Uyarı: {tag} etiketi kaynak depoya eklenemedi ({error}); yayın etkilenmedi.')

    def check_only(self):
        self.sync()
        problems = self.preflight()
        for problem in problems:
            self.log(f'SORUN: {problem}')
        self.log('Ön kontrol tamam: yayın hattı kullanıma hazır.' if not problems else 'Ön kontrol başarısız.')
        return 1 if problems else 0

    def main(self):
        if self.o.otomatik and (self.home / 'DURDUR.txt').exists():
            return 0
        lock = self.try_lock()
        if lock is None:
            self.quiet_log('Başka bir yayın işlemi sürüyor (yayin.kilit).')
            return 0 if self.o.otomatik else 1
        self.key_id = ''
        try:
            self.guard_depo()
            return self.check_only() if self.o.kontrol else self.execute()
        except Exception as error:  # noqa: BLE001 - every failure must reach the status file
            message = str(error) or error.__class__.__name__
            self.log(f'HATA: {message}')
            if not self.o.kontrol and (self.key_id or not self.o.otomatik):
                # Zamanlanmış çalışmada sürüm bilinmeden olan hata (ör. internet yok) sessiz geçilir.
                if self.key_id:
                    self.record_failure(self.key_id, message)
                self.status(f'HATA: {message}', final=True)
                self.notify(f'Melodex yayını başarısız oldu: {message}')
            return 1
        finally:
            lock.unlink(missing_ok=True)
            self.run([self.git, '-C', self.depo, 'worktree', 'remove', '--force', self.out / 'kaynak'], check=False, quiet=True)
            shutil.rmtree(self.out / 'build', ignore_errors=True)


def parse(argv=None):
    parser = argparse.ArgumentParser(description='Melodex Windows yayın hattı')
    parser.add_argument('--calisma', required=True, help='Durum, günlük ve derleme çıktısı klasörü')
    parser.add_argument('--depo', required=True, help='Yayın hattının kendi endisch/melodex kopyası (kurulum betiği oluşturur)')
    parser.add_argument('--git', required=True)
    parser.add_argument('--gh', required=True)
    parser.add_argument('--py', required=True, help='Derleme araçlarının kurulu olduğu python.exe')
    parser.add_argument('--iscc', required=True, help='Inno Setup ISCC.exe')
    parser.add_argument('--ffmpeg', required=True, help='LGPL FFmpeg klasörü')
    parser.add_argument('--surum-klasoru', required=True, help='Kurulum dosyalarının tutulduğu klasör')
    parser.add_argument('--otomatik', action='store_true', help='Zamanlanmış çalışma: yapacak iş yoksa sessizce çık')
    parser.add_argument('--kontrol', action='store_true', help='Yalnızca ön kontrol: araçlar, anahtar, GitHub yetkisi')
    return parser.parse_args(argv)


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except (AttributeError, ValueError):
            pass
    sys.exit(Pipeline(parse()).main())
