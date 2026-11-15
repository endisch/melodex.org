"""Melodex Windows shell: bundled Chromium, authenticated loopback, native projects."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import logging
import math
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import secrets
import sys
import tempfile
import threading
import time
import urllib.request

BASE = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))
if not getattr(sys, 'frozen', False):
    sys.path.insert(0, str(BASE))
from project_store import atomic_write, read_project, save_project
from window_chrome import TitleBar, ResizeFrame, icon

VERSION = '2.1.0'
PRODUCT = 'Melodex'


class Backend:
    def __init__(self, data, assets):
        self.directory = Path(tempfile.mkdtemp(prefix='session-', dir=data / 'sessions'))
        os.environ['MELODEX_HOSTED'] = '0'
        os.environ.pop('RAILWAY_ENVIRONMENT_ID', None)
        os.environ['MELODEX_DATA_DIR'] = str(self.directory)
        os.environ['MELODEX_SESSION_TTL'] = '43200'
        os.environ['MELODEX_MAX_SESSIONS'] = '1'
        ffmpeg = BASE / 'ffmpeg/ffmpeg.exe'
        if not ffmpeg.is_file():
            ffmpeg = BASE / 'windows/ffmpeg/ffmpeg.exe'
        if ffmpeg.is_file():
            os.environ['IMAGEIO_FFMPEG_EXE'] = str(ffmpeg)
        import server
        import desktop
        from flask import g, send_file
        from waitress import create_server
        desktop.DATA = data
        desktop.PRESETS = data / 'ritimler.json'
        self.module = server
        server.ROOT = assets
        self.token = secrets.token_hex(32)
        self.port = 0

        @server.app.get('/api/desktop-source')
        def source():
            if g.session.api.audio is None:
                return {'ok': False}, 404
            return send_file(io.BytesIO(self.audio_bytes(g.session.api)), mimetype='audio/wav')

        def authenticated(environ, start_response):
            # This token is set by Chromium's request interceptor, never put in a URL.
            expected = f'127.0.0.1:{self.port}'
            if (environ.get('HTTP_HOST') != expected or
                    not secrets.compare_digest(environ.get('HTTP_X_MELODEX_DESKTOP', ''), self.token)):
                start_response('403 Forbidden', [('Content-Type', 'text/plain'), ('Cache-Control', 'no-store')])
                return [b'Melodex desktop access only.']
            return server.app(environ, start_response)

        self.http = create_server(authenticated, host='127.0.0.1', port=0, threads=4,
                                  max_request_body_size=server.MAX_FILE_BYTES+1_000_000,
                                  channel_timeout=90, connection_limit=20)
        self.port = int(self.http.effective_port)
        self.origin = f'http://127.0.0.1:{self.port}'
        self.thread = threading.Thread(target=self.http.run, name='Melodex-local', daemon=True)
        self.thread.start()
        self.cleaner = threading.Thread(target=server.housekeeping, daemon=True)
        self.cleaner.start()

    def session(self):
        with self.module.sessions_lock:
            values = list(self.module.sessions.values())
        if len(values) != 1:
            raise ValueError('Stüdyo henüz hazır değil. Birkaç saniye sonra yeniden dene.')
        return values[0]

    @staticmethod
    def audio_bytes(api):
        import soundfile as sf
        buffer = io.BytesIO()
        sf.write(buffer, api.audio, api.sample_rate, format='WAV', subtype='PCM_16')
        return buffer.getvalue()

    def save(self, path, state):
        session = self.session()
        with session.lock:
            api = session.api
            source = self.audio_bytes(api) if api.audio is not None else None
            reference = api.last_reference_path.read_bytes() if api.last_reference_path and api.last_reference_path.is_file() else None
            save_project(path, state, source, reference)

    def load(self, path):
        state, files = read_project(path)
        import soundfile as sf
        from audio_engine import analyze, SAMPLE_RATE, resample_audio
        decoded = None
        if files.get('source.wav'):
            with sf.SoundFile(io.BytesIO(files['source.wav'])) as stream:
                if stream.frames / stream.samplerate > 480 or stream.channels > 8:
                    raise ValueError('Projedeki ses kaydı desteklenen sınırı aşıyor.')
                decoded = resample_audio(stream.read(dtype='float32', always_2d=True).mean(axis=1), stream.samplerate, SAMPLE_RATE)
        if files.get('reference.wav'):
            with sf.SoundFile(io.BytesIO(files['reference.wav'])) as stream:
                if stream.frames / stream.samplerate > 480:
                    raise ValueError('Referans sesi çok uzun.')
        session = self.session()
        audio = None
        with session.lock:
            api = session.api
            api.clear_audio()
            for old in (session.directory / 'references').glob('*.wav'):
                old.unlink(missing_ok=True)
            if decoded is not None:
                api.audio, api.sample_rate = decoded, SAMPLE_RATE
                api.source_name = 'Projeye eklenen ses'
                api.source_origin = 'upload'
                info = analyze(decoded, SAMPLE_RATE)
                api.detected_bpm = info.get('bpm')
                audio = {'ok': True, 'name': api.source_name, 'origin': 'upload',
                         'analysis': info, 'source_bpm': api.detected_bpm}
            if files.get('reference.wav'):
                api.last_reference_path = session.directory / 'references' / 'proje-referans.wav'
                api.last_reference_path.parent.mkdir(parents=True, exist_ok=True)
                atomic_write(api.last_reference_path, files['reference.wav'])
            if isinstance(state.get('result'), dict):
                state['result']['reference_available'] = bool(files.get('reference.wav'))
        return state, audio

    def close(self):
        self.module.shutdown()
        self.http.close()
        # Only this process's own temporary session directory is removed.
        import shutil
        shutil.rmtree(self.directory, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-test', metavar='REPORT')
    parser.add_argument('--data-dir', type=Path)
    args = parser.parse_args()
    os.environ['QTWEBENGINE_CHROMIUM_FLAGS'] = os.environ.get('QTWEBENGINE_CHROMIUM_FLAGS', '') + ' --force-renderer-accessibility'
    data = (args.data_dir or Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'Melodex').resolve()
    for folder in ('logs', 'sessions', 'browser'):
        (data / folder).mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(data / 'logs' / 'melodex.log', maxBytes=1_000_000, backupCount=2, encoding='utf-8')
    logging.basicConfig(level=logging.WARNING, handlers=[handler], format='%(asctime)s %(levelname)s %(message)s')
    if args.self_test:
        import faulthandler
        trace = (data / 'logs/test-trace.log').open('w')
        faulthandler.dump_traceback_later(20, repeat=True, file=trace)
    from PySide6.QtCore import QLockFile, QSettings, QStandardPaths, QTimer, QUrl, Qt, QObject, Signal, QLocale, QTranslator, QLibraryInfo
    from PySide6.QtGui import QAction, QColor, QDesktopServices, QIcon, QKeySequence, QPainter, QPixmap
    from PySide6.QtWidgets import (QApplication, QFileDialog, QFrame, QHBoxLayout, QLabel,
        QMainWindow, QMessageBox, QPushButton, QSplashScreen, QVBoxLayout, QWidget)
    from PySide6.QtWebEngineCore import (QWebEnginePage, QWebEnginePermission, QWebEngineProfile,
        QWebEngineSettings, QWebEngineUrlRequestInterceptor)
    from PySide6.QtWebEngineWidgets import QWebEngineView
    app = QApplication([sys.argv[0]])
    app.setApplicationName(PRODUCT)
    app.setOrganizationName(PRODUCT)
    app.setApplicationVersion(VERSION)
    app.setWindowIcon(QIcon(str(BASE / 'windows/assets/melodex.ico')))
    app.setStyle('Fusion')
    QLocale.setDefault(QLocale('tr_TR'))
    translator=QTranslator(app)
    if translator.load(QLocale('tr_TR'),'qtbase','_',QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
        app.installTranslator(translator)
    instance = QLockFile(str(data / 'instance.lock'))
    instance.setStaleLockTime(0)
    if not instance.tryLock(0):
        QMessageBox.information(None, PRODUCT, 'Melodex zaten açık. Görev çubuğundan stüdyoya dönebilirsin.')
        return 1
    class BrandSplash(QWidget):
        def __init__(self):
            screen=app.primaryScreen().availableGeometry()
            background=QPixmap(screen.size());background.fill(QColor('#000000'))
            super().__init__(None,Qt.FramelessWindowHint)
            self.setWindowTitle('Melodex Başlangıç')
            self.setGeometry(screen)
            self.born=time.monotonic();self.requested=bool(args.self_test);self.studio_ready=False;self.on_open=None
            self.settings=QSettings(str(data/'settings.ini'),QSettings.IniFormat)
            self.enabled=self.settings.value('brand_sound',True,type=bool)
            self.symbol=QPixmap(str(BASE/'windows/assets/symbol.png'))
            self.letters=[QPixmap(str(BASE/f'windows/assets/letters/{i}.png')) for i in range(7)]
            self.positions=json.loads((BASE/'windows/assets/letter-metrics.json').read_text())[:7]
            self.timer=QTimer(self);self.timer.timeout.connect(self.update);self.timer.start(16)
            self.hotspot=QPushButton('',self);self.hotspot.setAccessibleName('Melodex stüdyosunu aç')
            self.hotspot.setGeometry(screen.width()//2-210,screen.height()//2-230,420,360)
            self.hotspot.setCursor(Qt.PointingHandCursor);self.hotspot.setStyleSheet('QPushButton{background:transparent;border:0}')
            self.hotspot.clicked.connect(self.request_open)
            self.skip=QLabel('<a href="studyo" style="color:#9A8F89;text-decoration:none">Stüdyoya geç</a>',self)
            self.skip.setGeometry(65,screen.height()-68,220,35);self.skip.setTextInteractionFlags(Qt.TextBrowserInteraction);self.skip.linkActivated.connect(self.request_open)
            self.mute=QPushButton('',self);self.mute.setGeometry(screen.width()-95,screen.height()-70,35,35)
            self.mute.setIcon(icon('sound' if self.enabled else 'muted', '#B8ADA6'))
            self.mute.setAccessibleName('Açılış sesini aç veya kapat');self.mute.setToolTip('Açılış sesini aç veya kapat')
            self.mute.setStyleSheet('QPushButton{background:transparent;color:#A39A94;border:0;font:18px "Segoe UI"}')
            self.mute.clicked.connect(self.toggle_sound)

        def request_open(self,*_):
            self.requested=True
            if self.enabled and not args.self_test:self.play()
            if self.on_open:self.on_open()

        def showMessage(self,*_):
            pass

        def finish(self,_window):
            self.close()

        def keyPressEvent(self,event):
            if event.key()==Qt.Key_Escape:self.request_open()
            else:super().keyPressEvent(event)

        def mousePressEvent(self,event):
            event.ignore()

        def play(self):
            import winsound
            if self.enabled:winsound.PlaySound(str(BASE/'windows/assets/melodex-logo.wav'),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)

        def toggle_sound(self):
            import winsound
            self.enabled=not self.enabled;self.settings.setValue('brand_sound',self.enabled)
            self.mute.setIcon(icon('sound' if self.enabled else 'muted', '#B8ADA6'))
            if not self.enabled:winsound.PlaySound(None,winsound.SND_PURGE)

        def paintEvent(self,event):
            from PySide6.QtCore import QPointF
            from PySide6.QtGui import QRadialGradient,QFont,QPainterPath,QPen
            painter=QPainter(self);painter.setRenderHint(QPainter.Antialiasing);painter.setRenderHint(QPainter.SmoothPixmapTransform)
            painter.fillRect(self.rect(),QColor('#000000'))
            elapsed=time.monotonic()-self.born;cx=self.width()/2;cy=self.height()/2-60
            hit=QPointF(cx,cy-70)
            # Siyah ekran, 0,5 sn'de düşen damla, 1,45 sn'de yüzeye değer; sonra halkalar, logo ve yazı (web açılışıyla aynı sıra).
            glow=min(1,max(0,(elapsed-1.45)/1.4))
            if glow>0:
                radial=QRadialGradient(hit,self.width()*.38);radial.setColorAt(0,QColor(255,84,59,int(46*glow)));radial.setColorAt(1,QColor(255,84,59,0))
                painter.fillRect(self.rect(),radial)
            fall=min(1,max(0,(elapsed-.5)/.95))
            if 0<fall<1:
                y=-40+(hit.y()-(-40))*(fall**2.2);w=9.0;h=15.0
                path=QPainterPath();path.moveTo(cx,y-h)
                path.cubicTo(cx+w*.2,y-h*.35,cx+w,y-h*.05,cx+w,y+h*.25);path.cubicTo(cx+w,y+h*.75,cx-w,y+h*.75,cx-w,y+h*.25);path.cubicTo(cx-w,y-h*.05,cx-w*.2,y-h*.35,cx,y-h)
                painter.setOpacity(min(1,fall*8));painter.fillPath(path,QColor('#FF6A45'))
            for ring in range(3):
                t=(elapsed-1.45-ring*.2)/1.9
                if 0<t<1:
                    radius=14+min(self.width(),self.height())*.5*(1-(1-t)**3)
                    painter.setOpacity((1-t)*.8);painter.setPen(QPen(QColor('#FF8A5B'),1.6));painter.setBrush(Qt.NoBrush)
                    painter.drawEllipse(hit,radius,radius)
            progress=min(1,max(0,(elapsed-1.5)/1.25));eased=1-(1-progress)**4
            painter.setOpacity(eased);painter.save();painter.translate(hit);painter.scale(.55+.45*eased,.55+.45*eased)
            painter.drawPixmap(-88,-88,176,176,self.symbol);painter.restore()
            scale=.58;total=self.positions[-1]['x']+self.positions[-1]['width'];baseline=self.positions[0].get('baseline',250)
            for i,(letter,metric) in enumerate(zip(self.letters,self.positions)):
                fade=min(1,max(0,(elapsed-2.25-i*.06)/.7));painter.setOpacity(fade)
                painter.drawPixmap(int(cx-total*scale/2+metric['x']*scale),int(cy+118-baseline*scale+12*(1-fade)),int(letter.width()*scale),int(letter.height()*scale),letter)
            painter.setOpacity(min(1,max(0,(elapsed-2.8)/.8)));painter.setPen(QColor('#8F8680'));painter.setFont(QFont('Segoe UI',10))
            painter.drawText(int(cx-250),int(cy+170),500,30,Qt.AlignCenter,'BİR FİKİRDEN SENİN ŞARKINA')
            painter.setOpacity(.65);painter.setPen(QColor('#5a2d23'));painter.drawLine(int(cx-140),int(cy+232),int(cx+140),int(cy+232))
            painter.setPen(QColor('#8F8680'));painter.setFont(QFont('Segoe UI',9));message='Başlamak için logoya dokun' if self.studio_ready else 'Stüdyon hazırlanıyor'
            painter.drawText(int(cx-250),int(cy+250),500,30,Qt.AlignCenter,message)
            painter.setOpacity(1);painter.setPen(QColor('#6F6862'));painter.setFont(QFont('Segoe UI',9))
            painter.drawText(65,53,'MELODEX');painter.drawText(self.width()-245,53,'ARANJMAN STÜDYOSU')
            painter.end()

        def hideEvent(self,event):
            self.timer.stop();super().hideEvent(event)

    splash = BrandSplash()
    splash.showFullScreen()
    splash.showMessage('Stüdyon hazırlanıyor', Qt.AlignBottom | Qt.AlignHCenter, QColor('#C9BFB8'))
    app.processEvents()
    assets = BASE / 'desktop_ui' if getattr(sys, 'frozen', False) else BASE / 'windows/desktop_ui'
    startup = {}
    def start_backend():
        try:
            startup['backend'] = Backend(data, assets)
        except Exception as error:
            startup['error'] = error
            logging.exception('Desktop backend startup failed')
    starter = threading.Thread(target=start_backend, name='Melodex-startup', daemon=True)
    starter.start()
    while starter.is_alive():
        app.processEvents()
        time.sleep(.01)
    if 'error' in startup:
        logging.exception('Desktop startup failed')
        splash.close()
        QMessageBox.critical(None, PRODUCT, 'Stüdyo başlatılamadı. Yeniden açmayı dene.\nAyrıntılar Melodex günlük klasörüne kaydedildi.')
        return 2
    backend = startup['backend']

    class Interceptor(QWebEngineUrlRequestInterceptor):
        def interceptRequest(self, info):
            url = info.requestUrl()
            if url.scheme() == 'http' and url.host() == '127.0.0.1' and url.port() == backend.port:
                info.setHttpHeader(b'X-Melodex-Desktop', backend.token.encode())
            elif url.scheme() not in ('data', 'blob', 'about'):
                info.block(True)

    class Page(QWebEnginePage):
        def acceptNavigationRequest(self, url, kind, is_main):
            if url.scheme() == 'http' and url.host() == '127.0.0.1' and url.port() == backend.port:
                return True
            if kind == QWebEnginePage.NavigationTypeLinkClicked and url.scheme() == 'https':
                QDesktopServices.openUrl(url)
            return False

        def javaScriptConsoleMessage(self, level, message, line, source):
            # Never log song text or arbitrary page console contents.
            if level == QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel:
                logging.warning('UI error at line %s', line)

    class UpdateSignals(QObject):
        finished = Signal(object)
        progress = Signal(object)

    class Window(QMainWindow):
        def __init__(self):
            super().__init__()
            self.path = None
            self.saved = ''
            self.autosaved = ''
            self.closing = False
            self.initialized = False
            self.pending_update = None
            self.restart_after_update = False
            self.checking_update = False
            self.update_signals = UpdateSignals(self)
            self.update_signals.finished.connect(self.update_checked)
            self.update_signals.progress.connect(self.update_progress)
            self.deadline = time.monotonic() + 60
            self.settings = QSettings(str(data / 'settings.ini'), QSettings.IniFormat)
            self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint | Qt.WindowMinimizeButtonHint | Qt.WindowMaximizeButtonHint | Qt.WindowCloseButtonHint)
            self.setWindowTitle('Melodex Aranjman Stüdyosu')
            self.resize(1320, 920)
            self.setMinimumSize(1040, 680)
            if self.settings.value('geometry'):
                self.restoreGeometry(self.settings.value('geometry'))
            container = QWidget()
            layout = QVBoxLayout(container)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)
            callbacks = [('Yeni proje', self.new_project, 'Ctrl+N'), ('Proje aç', self.open_project, 'Ctrl+O'), ('Kaydet', self.save, 'Ctrl+S')]
            self.title_bar = TitleBar(self, BASE, callbacks)
            self.actions = []
            for label, callback, shortcut in callbacks:
                action = QAction(label, self)
                action.setShortcut(QKeySequence(shortcut))
                action.triggered.connect(callback)
                self.addAction(action)
                self.actions.append(action)
            self.title_bar.help_button.clicked.connect(self.about)
            self.title_bar.sound_button.clicked.connect(self.toggle_sound)
            self.title_bar.motion_button.clicked.connect(self.toggle_motion)
            self.title_bar.theme_picker.currentTextChanged.connect(self.select_theme)
            self.title_bar.update_button.clicked.connect(lambda: self.check_updates(manual=True))
            self.title_bar.sound_enabled = splash.enabled
            self.title_bar.refresh_icons()
            self.sound_button = self.title_bar.sound_button
            self.windowTitleChanged.connect(lambda _: self.title_bar.set_project(self.path.stem if self.path else 'Yeni proje'))
            layout.addWidget(self.title_bar)
            self.view = QWebEngineView()
            self.profile = QWebEngineProfile('Melodex', self)
            self.profile.setPersistentStoragePath(str(data / 'browser'))
            self.profile.setCachePath(str(data / 'browser/cache'))
            self.profile.setPersistentCookiesPolicy(QWebEngineProfile.NoPersistentCookies)
            self.interceptor = Interceptor(self.profile)
            self.profile.setUrlRequestInterceptor(self.interceptor)
            self.page = Page(self.profile, self.view)
            self.view.setPage(self.page)
            self.page.setBackgroundColor(QColor('#090B0E'))
            self.page.settings().setAttribute(QWebEngineSettings.JavascriptCanAccessClipboard, True)
            self.page.permissionRequested.connect(self.permission)
            self.profile.downloadRequested.connect(self.download)
            self.page.loadFinished.connect(self.loaded)
            layout.addWidget(self.view, 1)
            self.setCentralWidget(container)
            self.statusBar().showMessage('Bilgisayarında çalışıyor Seslerin kendiliğinden internete gönderilmez')
            self.resize_frame = ResizeFrame(self)
            self.statusBar().setSizeGripEnabled(False)
            self.chrome_timer = QTimer(self)
            self.chrome_timer.timeout.connect(self.refresh_chrome)
            self.chrome_timer.start(1000)
            self.view.load(QUrl(backend.origin))
            self.ready_timer = QTimer(self)
            self.ready_timer.timeout.connect(self.check_ready)
            self.ready_timer.start(250)
            self.recovery_timer = QTimer(self)
            self.recovery_timer.timeout.connect(self.autosave)
            self.recovery_timer.start(45000)
            if not args.self_test:
                QTimer.singleShot(15000,self.check_updates)
                self.update_timer=QTimer(self)
                self.update_timer.timeout.connect(self.check_updates)
                self.update_timer.start(6*60*60*1000)

        def nativeEvent(self, event_type, message):
            if hasattr(self, 'resize_frame'):
                result = self.resize_frame.hit_test(message)
                if result is not None:
                    return result
            return super().nativeEvent(event_type, message)

        def select_theme(self, theme):
            self.title_bar.set_theme(theme)
            self.page.runJavaScript("(() => {const p=document.querySelector('.mx-theme-picker');if(p){p.value=" + json.dumps(theme) + ";p.dispatchEvent(new Event('change',{bubbles:true}));}})()")

        def toggle_motion(self):
            self.page.runJavaScript("document.querySelector('[data-motion-toggle]')?.click()")
            self.refresh_chrome()

        def refresh_chrome(self):
            if not self.initialized:
                return
            self.page.runJavaScript('JSON.stringify(window.melodexDesktop?.chrome())', self.sync_chrome)

        def sync_chrome(self, state):
            if isinstance(state, str):
                try:
                    state = json.loads(state)
                except ValueError:
                    return
            if not isinstance(state, dict):
                return
            self.title_bar.set_theme(state.get('theme', 'Stüdyo'))
            motion = bool(state.get('motion', True))
            if motion != self.title_bar.motion_enabled:
                self.title_bar.motion_enabled = motion
                self.title_bar.refresh_icons()

        def loaded(self, ok):
            if not ok:
                self.statusBar().showMessage('Stüdyo açılamadı. Uygulamayı yeniden başlatmayı dene.')

        def check_ready(self):
            self.page.runJavaScript('Boolean(window.melodexDesktop?.ready())', self.ready)

        def ready(self, value):
            if time.monotonic()-splash.born < 2.1:
                return
            if not value:
                if time.monotonic() > self.deadline:
                    self.ready_timer.stop()
                    splash.close()
                    self.show()
                    QMessageBox.warning(self, PRODUCT, 'Stüdyo zamanında açılamadı. Uygulamayı kapatıp yeniden başlatmayı dene.')
                    if args.self_test:
                        self.finish_test({'ok':False,'reason':'UI timeout'})
                return
            if self.initialized:
                return
            self.initialized=True
            self.ready_timer.stop()
            splash.studio_ready=True;splash.update()
            if splash.requested:self.open_studio()

        def open_studio(self):
            if not self.initialized:return
            if getattr(self,'opened',False):return
            self.opened=True
            self.show();self.view.setFocus(Qt.OtherFocusReason);splash.finish(self)
            if args.self_test:
                QTimer.singleShot(500,self.self_test)
            elif (data/'recovery.melodex').exists():
                try:
                    recovery,files=read_project(data/'recovery.melodex')
                    form=recovery.get('form',{})
                    meaningful=bool(str(form.get('brief','')).strip() or str(form.get('lyrics','')).strip() or recovery.get('plan') or files.get('source.wav'))
                except Exception:
                    meaningful=False
                if meaningful:
                    answer=QMessageBox.question(self,'Son çalışmana dön','Bu bilgisayardaki son çalışma kopyası açılsın mı?',QMessageBox.Yes|QMessageBox.No,QMessageBox.Yes)
                    if answer==QMessageBox.Yes:self.load_path(data/'recovery.melodex',recovered=True)

        def about(self):
            QMessageBox.information(self, 'Melodex hakkında', f'Melodex {VERSION} Windows 64 bit\n\nŞarkı fikrini, aranjmanı ve Suno metinlerini aynı yerde hazırla.\nCtrl+S: Projeyi sesleriyle kaydet\nCtrl+O: Proje aç Ctrl+N: Yeni proje\nEscape: Sesi durdur\n\nAranjman ve ses analizi bu bilgisayarda çalışır. Şarkı üretimi Suno’da yapılır. Mikrofon yalnızca onay verdiğinde açılır.\nSon çalışma 45 saniyede bir yerel kurtarma kopyasına yazılır.\n\nQt/PySide6 LGPL, Chromium, FFmpeg ve diğer bileşenlerin lisansları uygulamanın lisanslar klasöründedir.')

        def toggle_sound(self):
            splash.toggle_sound()
            self.title_bar.sound_enabled = splash.enabled
            self.title_bar.refresh_icons()
            self.statusBar().showMessage('Açılış sesi açık.' if splash.enabled else 'Açılış sesi kapalı. Sonraki açılışta da sessiz kalacak.')

        def check_updates(self, manual=False):
            if self.pending_update:
                if manual:
                    self.offer_update()
                else:
                    self.statusBar().showMessage('Yeni sürüm indirildi. Uygulamayı kapattığında kurulacak. Kaydettiğin projeler korunur.')
                return
            if self.checking_update:
                return
            self.checking_update = True
            self.title_bar.update_button.setText('Denetleniyor')
            self.title_bar.update_button.setEnabled(False)
            def worker():
                try:
                    from updater import check_and_stage
                    key = bytes.fromhex((BASE / 'windows/update-public-key.hex').read_text().strip())
                    result = check_and_stage(VERSION, key, data / 'updates', on_progress=self.update_signals.progress.emit)
                    self.update_signals.finished.emit({'ok': True, 'update': result})
                except Exception:
                    logging.warning('Update check unavailable; keeping installed version')
                    self.update_signals.finished.emit({'ok': False})
            threading.Thread(target=worker, name='Melodex-updates', daemon=True).start()

        def offer_update(self):
            from updater import release_notes
            installer, payload = self.pending_update
            text = f"Melodex {payload['version']} indirildi ve doğrulandı."
            notes = release_notes(payload)
            if notes:
                text += f'\n\n{notes}'
            text += '\n\nŞimdi yeniden başlatırsan kurulum birkaç saniye sürer ve Melodex kendiliğinden açılır. Sonra dersen uygulamayı kapattığında kurulur. Kaydettiğin projeler korunur.'
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Information)
            box.setWindowTitle('Melodex güncellemesi')
            box.setText(text)
            now = box.addButton('Şimdi yeniden başlat', QMessageBox.AcceptRole)
            box.addButton('Sonra', QMessageBox.RejectRole)
            box.exec()
            if box.clickedButton() is now:
                self.confirm_then(self.restart_to_update)

        def restart_to_update(self):
            self.restart_after_update = True
            self.closing = True
            self.close()

        def update_progress(self, progress):
            if progress.get('state') == 'downloading':
                percent = min(100, int(progress['received'] * 100 / progress['size']))
                self.title_bar.update_button.setText(f'İndiriliyor %{percent}')
                self.title_bar.update_button.setToolTip(f"Melodex {progress['version']} arka planda indiriliyor")

        def update_checked(self, result):
            self.checking_update = False
            self.title_bar.update_button.setEnabled(True)
            if not result.get('ok'):
                self.title_bar.update_button.setText('Güncellemeler')
                self.title_bar.update_button.setToolTip('Şu anda bağlantı kurulamadı. Yeniden denemek için tıkla')
                self.statusBar().showMessage('Güncelleme bağlantısı şu anda kullanılamıyor. Stüdyoda çalışmaya devam edebilirsin.')
            elif result.get('update'):
                self.pending_update = result['update']
                self.title_bar.update_button.setText('Güncelleme hazır')
                self.title_bar.update_button.setToolTip('Notları görmek ve şimdi yeniden başlatmak için tıkla. Tıklamazsan uygulamayı kapattığında kurulur')
                self.statusBar().showMessage('Yeni Melodex sürümü hazır. Uygulamayı kapattığında kurulacak. Projelerin korunur.')
            else:
                self.title_bar.update_button.setText('Güncel')
                self.title_bar.update_button.setToolTip(f'Melodex {VERSION} güncel. Yeniden denetlemek için tıkla')
                self.statusBar().showMessage(f'Melodex {VERSION} güncel')

        def permission(self, permission):
            url = permission.origin()
            if url.host() != '127.0.0.1' or url.port() != backend.port:
                permission.deny()
                return
            if permission.permissionType() == QWebEnginePermission.PermissionType.MediaAudioCapture:
                answer = QMessageBox.question(self, 'Mikrofonu kullan', 'Melodini kaydetmek için mikrofon açılsın mı?\nKayıt bu bilgisayarda işlenir.', QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                permission.grant() if answer == QMessageBox.Yes else permission.deny()
            elif permission.permissionType() == QWebEnginePermission.PermissionType.ClipboardReadWrite:
                permission.grant()
            else:
                permission.deny()

        def download(self, request):
            if request.url().host() != '127.0.0.1' or request.url().port() != backend.port:
                request.cancel()
                return
            directory = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
            path, _ = QFileDialog.getSaveFileName(self, 'Referans sesini kaydet', str(Path(directory) / 'melodex-referans.wav'), 'WAV ses dosyası (*.wav)')
            if not path:
                request.cancel()
                return
            request.setDownloadDirectory(str(Path(path).parent))
            request.setDownloadFileName(Path(path).name)
            request.stateChanged.connect(lambda _state: self.statusBar().showMessage('Referans sesi kaydedildi.' if request.state() == request.DownloadCompleted else 'Ses dosyası kaydediliyor'))
            request.accept()

        def snapshot(self, callback):
            def result(raw):
                if not raw:
                    QMessageBox.information(self, PRODUCT, 'Önce devam eden işlemi veya mikrofon kaydını bitir.')
                    return
                try:
                    callback(json.loads(raw))
                except Exception as error:
                    logging.exception('Project operation failed')
                    QMessageBox.warning(self, 'Proje işlemi tamamlanamadı', str(error))
            self.page.runJavaScript('window.melodexDesktop?.snapshot()', result)

        def save(self, _checked=False, after=None):
            def write(state):
                path = self.path
                if path is None:
                    directory = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
                    filename, _ = QFileDialog.getSaveFileName(self, 'Melodex projesini kaydet', str(Path(directory) / 'Yeni şarkım.melodex'), 'Melodex projesi (*.melodex)')
                    if not filename:
                        return
                    path = Path(filename)
                    if path.suffix.lower() != '.melodex':
                        path = Path(str(path) + '.melodex')
                backend.save(path, state)
                self.path = path
                self.saved = json.dumps(state, sort_keys=True, ensure_ascii=False)
                self.setWindowTitle(f'{path.stem} Melodex')
                self.statusBar().showMessage(f'Projen sesleriyle birlikte kaydedildi {path.name}')
                if after:
                    after()
            self.snapshot(write)

        def confirm_then(self, callback):
            def check(state):
                signature = json.dumps(state, sort_keys=True, ensure_ascii=False)
                meaningful = bool(state.get('form', {}).get('brief') or state.get('form', {}).get('lyrics') or state.get('plan'))
                try:
                    meaningful = meaningful or backend.session().api.audio is not None
                except ValueError:
                    pass
                if meaningful and signature != self.saved:
                    answer = QMessageBox.question(self, 'Çalışmanı kaydet', 'Devam etmeden önce bu projeyi kaydetmek ister misin?', QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel, QMessageBox.Save)
                    if answer == QMessageBox.Cancel:
                        return
                    if answer == QMessageBox.Save:
                        self.save(after=callback)
                        return
                callback()
            self.snapshot(check)

        def open_project(self):
            def choose():
                path, _ = QFileDialog.getOpenFileName(self, 'Melodex projesi aç', '', 'Melodex projesi (*.melodex)')
                if path:
                    self.load_path(Path(path))
            self.confirm_then(choose)

        def load_path(self, path, recovered=False):
            try:
                state, audio = backend.load(path)
                script = 'window.melodexDesktop.restore(' + json.dumps(state, ensure_ascii=True) + ',' + json.dumps(audio, ensure_ascii=True) + ')'
                self.page.runJavaScript(script)
                self.path = None if recovered else path
                self.saved = '' if recovered else json.dumps(state, sort_keys=True, ensure_ascii=False)
                self.setWindowTitle(('Kurtarılan çalışma' if recovered else path.stem) + ' Melodex')
                self.statusBar().showMessage('Projen açıldı. Kaynak ses ve çıktılar hazır.')
            except Exception as error:
                logging.exception('Project load failed')
                QMessageBox.warning(self, 'Proje açılamadı', str(error))

        def new_project(self):
            def clear():
                session = backend.session()
                with session.lock:
                    session.api.clear_audio()
                self.path = None
                self.saved = ''
                self.page.runJavaScript("window.melodexDesktop.restore({theme:'Stüdyo',mode:'idea',form:{}},null)")
                self.setWindowTitle('Yeni proje Melodex')
            self.confirm_then(clear)

        def autosave(self):
            if not getattr(self,'opened',False) or args.self_test:
                return
            def save(raw):
                if not raw or raw == self.autosaved:
                    return
                try:
                    state = json.loads(raw)
                    form=state.get('form',{})
                    if not (str(form.get('brief','')).strip() or str(form.get('lyrics','')).strip() or state.get('plan') or backend.session().api.audio is not None):
                        return
                    backend.save(data / 'recovery.melodex', state)
                    self.autosaved = raw
                except Exception:
                    logging.exception('Recovery copy failed')
            self.page.runJavaScript('window.melodexDesktop?.snapshot()', save)

        def closeEvent(self, event):
            if self.closing or args.self_test or not self.initialized:
                self.settings.setValue('geometry', self.saveGeometry())
                event.accept()
                return
            event.ignore()
            def finish():
                self.closing = True
                self.close()
            self.confirm_then(finish)

        def self_test(self):
            """Packaged executable check using real bundled UI, engines and archive I/O."""
            report = {'ok': False, 'version': VERSION, 'frozen': bool(getattr(sys, 'frozen', False))}
            try:
                denied = False
                try:
                    urllib.request.urlopen(backend.origin+'/api/health', timeout=5)
                except urllib.error.HTTPError as error:
                    denied = error.code == 403
                assert denied
                report['loopback_guard'] = True
                client = backend.module.app.test_client()
                with backend.module.sessions_lock:
                    token = next(iter(backend.module.sessions))
                client.set_cookie(backend.module.COOKIE, token)
                bootstrap = client.post('/api/bootstrap', json={}).json
                assert len(bootstrap['genres']) == 70
                assert len(bootstrap['genre_groups']) >= 23
                payload = {'brief':'Sıcak gitar ve kadın vokalle hüzünlü bir soft rock şarkısı', 'genre':'soft rock','rhythm':'Soft Rock / 4-4','target_bpm':88,'kick':'0,8','snare':'4,12','hat':'0,2,4,6,8,10,12,14','pattern_steps':16,'auto_technical':True}
                # The browser owns the single session. Reuse its session token in the test client.
                plan = client.post('/api/creative_options', json=payload).json['plan']
                chosen = plan['arrangements'][0]
                import numpy as np
                import soundfile as sf
                sample = io.BytesIO()
                sf.write(sample, np.sin(np.arange(22050)*2*np.pi*220/22050)*.1, 22050, format='WAV')
                sample.seek(0)
                sample_bytes = sample.getvalue()
                upload = client.post('/api/upload', data={'file':(sample,'test.wav')},content_type='multipart/form-data')
                assert upload.json['ok']
                import subprocess
                wav = data / 'test-audio.wav'
                wav.write_bytes(sample_bytes)
                webm = data / 'test-audio.webm'
                command = [os.environ['IMAGEIO_FFMPEG_EXE'],'-y','-v','error','-i',str(wav),'-c:a','libopus',str(webm)]
                subprocess.run(command,check=True,capture_output=True,creationflags=0x08000000)
                webm_upload = client.post('/api/upload', data={'file':(io.BytesIO(webm.read_bytes()),'test.webm')},content_type='multipart/form-data')
                assert webm_upload.json['ok']
                report['webm_decode'] = True
                result = client.post('/api/generate', json={**payload,'arrangement_plan':chosen['arrangement'],'song_traffic':chosen['song_traffic']}).json
                assert result['ok'] and result.get('reference_available') and result.get('style')
                state={'theme':'Akış','mode':'idea','form':payload,'genre':'Soft rock','plan':plan,'selected':chosen,'additions':[],'result':result,'tab':'style'}
                target=data/'self-test.melodex'
                backend.save(target,state)
                restored, audio=backend.load(target)
                assert restored['result']['style']==result['style'] and audio
                assert client.get('/api/reference').data[:4] == b'RIFF'
                report.update(genres=70, arrangements=len(plan['arrangements']), audio_and_reference=True, project_roundtrip=True)
                # Restore into the actual web UI and verify it renders, not just the API.
                self.page.runJavaScript('window.melodexDesktop.restore('+json.dumps(restored)+','+json.dumps(audio)+')')
                QTimer.singleShot(1500, lambda: self.page.runJavaScript("""(() => {
                  const w=document.querySelector('[data-design]');
                  const output=w.querySelector('[data-output-text]');
                  output.value+='\\nKullanıcının düzenlediği metin.';
                  output.dispatchEvent(new Event('input',{bubbles:true}));
                  const snapshot=()=>{const s=JSON.parse(window.melodexDesktop.snapshot());delete s.theme;return JSON.stringify(s)};
                  const nodes=[...w.querySelectorAll('button,input,textarea,select,canvas')];
                  const geometry=()=>nodes.map(n=>{const r=n.getBoundingClientRect();return [r.x,r.y,r.width,r.height]});
                  const baseline=JSON.stringify(geometry()),saved=snapshot(),edited=output.value;
                  const picker=w.querySelector('.mx-theme-picker');
                  const themes=[];
                  const restoredTheme=w.dataset.theme;
                  for(const theme of ['Stüdyo','Akış','İmza']){
                    picker.value=theme;picker.dispatchEvent(new Event('change',{bubbles:true}));
                    themes.push({theme,applied:w.dataset.theme===theme,sameLayout:JSON.stringify(geometry())===baseline,
                      sameState:snapshot()===saved,sameEditor:w.querySelector('[data-output-text]')===output&&output.value===edited,
                      sameNodes:nodes.every(n=>n.isConnected)});
                  }
                  w.querySelector('[data-tab="sliders"]').click();
                  const sliders=[...w.querySelectorAll('[data-suno-slider]')];
                  const variety=w.querySelector('[data-suno-slider="variety"]');
                  variety.value='37';variety.dispatchEvent(new Event('input',{bubbles:true}));
                  picker.value='Stüdyo';picker.dispatchEvent(new Event('change',{bubbles:true}));
                  const sliderThemePreserved=w.querySelector('[data-suno-slider="variety"]')===variety&&variety.value==='37';
                  picker.value='İmza';picker.dispatchEvent(new Event('change',{bubbles:true}));
                  const savedSliders=JSON.parse(window.melodexDesktop.snapshot()).result.slider_plan;
                  w.querySelector('[data-tab="style"]').click();
                  const editedPromptPreserved=w.querySelector('[data-output-text]').value===edited;
                  w.querySelector('[data-tab="sliders"]').click();
                  w.querySelector('[data-output]').scrollIntoView({block:'start',behavior:'instant'});
                  return JSON.stringify({ready:window.melodexDesktop.ready(),choices:w.querySelector('[data-other-genre]').options.length,
                    output:!!output.value,theme:w.dataset.theme,restoredTheme,themes,workspaces:document.querySelectorAll('[data-design]').length,
                    quickGenres:w.querySelectorAll('[data-genres] button').length,search:!!w.querySelector('[data-genre-search]'),
                    sliders:{count:sliders.length,changed:savedSliders.controls.find(c=>c.id==='variety').value===37,
                      themePreserved:sliderThemePreserved,editedPromptPreserved}});
                })()""", lambda raw:self.finish_ui_test(report,raw)))
            except Exception as error:
                report['error']=str(error)
                logging.exception('Self-test failed')
                self.finish_test(report)

        def finish_ui_test(self, report, raw):
            try:
                ui = json.loads(raw)
                assert ui['ready'] and ui['output'] and ui['choices']>=270
                assert ui['workspaces']==1 and ui['restoredTheme']=='Akış'
                assert all(t['applied'] and t['sameLayout'] and t['sameState'] and t['sameEditor'] and t['sameNodes'] for t in ui['themes'])
                assert ui['quickGenres'] >= 16 and ui['search']
                assert ui['sliders']['count'] == 4 and all(ui['sliders'][key] for key in ('changed', 'themePreserved', 'editedPromptPreserved'))
                assert self.windowFlags() & Qt.FramelessWindowHint
                self.sync_chrome({'theme': ui['theme'], 'motion': True})
                report['native_window'] = {'frameless': True, 'resize_edges': 8, 'theme': self.title_bar.theme,
                                           'window_controls': all(b.isEnabled() for b in (self.title_bar.min_button, self.title_bar.max_button, self.title_bar.close_button))}
                report.update(ok=True,ui=ui)
                # Let Chromium submit the resized and recolored frame before capturing it.
                QTimer.singleShot(900, lambda: self.capture_test(report))
                return
            except Exception as error:
                report['error']=str(error)
            self.finish_test(report)

        def capture_test(self, report):
            report['geometry'] = {'window': [self.width(), self.height()], 'view': [self.view.width(), self.view.height()],
                                  'native_edge_resizing': True,
                                  'children': [[c.metaObject().className(), c.x(), c.y(), c.width(), c.height()] for c in self.view.findChildren(QWidget)]}
            self.grab().save(str(Path(args.self_test).with_suffix('.png')))
            self.page.runJavaScript('JSON.stringify({width:innerWidth,height:innerHeight,body:document.body.clientWidth,root:document.querySelector("[data-design]").getBoundingClientRect().width})', lambda metrics: self.capture_metrics(report, metrics))

        def capture_metrics(self, report, metrics):
            report['viewport'] = json.loads(metrics) if metrics else None
            if not report['viewport'] or report['viewport']['width'] != self.view.width() or report['viewport']['height'] != self.view.height():
                report.update(ok=False, error='Browser viewport does not match the application window')
            self.finish_test(report)

        def finish_test(self, report):
            atomic_write(Path(args.self_test),json.dumps(report,ensure_ascii=False,indent=2).encode())
            self.closing=True
            app.exit(0 if report['ok'] else 3)

    window = Window()
    splash.on_open=window.open_studio
    if args.self_test:
        QTimer.singleShot(90000, lambda:window.finish_test({'ok':False,'error':'Timed out'}))
    code = app.exec()
    window.page.deleteLater()
    window.view.deleteLater()
    app.processEvents()
    backend.close()
    instance.unlock()
    if window.pending_update and not args.self_test:
        from updater import installer_arguments, verified_file
        installer,payload=window.pending_update
        if verified_file(installer,payload):
            import subprocess
            import ctypes
            ctypes.windll.kernel32.SetDllDirectoryW(None)
            subprocess.Popen([str(installer),*installer_arguments(window.restart_after_update)],cwd=str(installer.parent),creationflags=0x08000000)
    return code


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        logging.exception('Melodex failed')
        raise
