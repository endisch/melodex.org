"""Melodex title bar and system-assisted dragging/resizing, without OS trim."""
import json
from pathlib import Path

from PySide6.QtCore import QByteArray, QEvent, QObject, QPoint, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QComboBox, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QToolButton

PALETTES = {
    'Stüdyo': dict(bg='#090B0E', panel='#12161B', text='#F5F0EB', muted='#A8A09A', line='#23282F', soft='#2A1A17', accent='#FF543B'),
    'Akış': dict(bg='#F6F0E9', panel='#FFFBF7', text='#1D1411', muted='#6C5E56', line='#E4D9CE', soft='#FBE5DC', accent='#E8432A'),
    'İmza': dict(bg='#0F0A0B', panel='#1B1315', text='#F8EEE3', muted='#B4A397', line='#33282A', soft='#2C2014', accent='#F0A24B'),
}


def icon(name, color):
    pixmap = QPixmap(20, 20)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(color), 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    if name == 'minimize':
        painter.drawLine(5, 10, 15, 10)
    elif name == 'maximize':
        painter.drawRect(QRectF(5, 5, 10, 10))
    elif name == 'restore':
        painter.drawRect(QRectF(4, 7, 9, 9))
        painter.drawLine(7, 4, 16, 4)
        painter.drawLine(16, 4, 16, 13)
    elif name == 'close':
        painter.drawLine(5, 5, 15, 15)
        painter.drawLine(5, 15, 15, 5)
    elif name == 'pause':
        painter.drawLine(7, 5, 7, 15)
        painter.drawLine(13, 5, 13, 15)
    elif name == 'play':
        painter.drawLine(6, 4, 15, 10)
        painter.drawLine(15, 10, 6, 16)
        painter.drawLine(6, 16, 6, 4)
    elif name in ('sound', 'muted'):
        painter.drawPolyline([QPoint(x, y) for x, y in [(3, 8), (6, 8), (10, 4), (10, 16), (6, 12), (3, 12), (3, 8)]])
        if name == 'sound':
            painter.drawArc(QRectF(9, 4, 8, 12), -60 * 16, 120 * 16)
        else:
            painter.drawLine(13, 7, 17, 13)
            painter.drawLine(17, 7, 13, 13)
    elif name == 'help':
        painter.drawEllipse(QRectF(3, 3, 14, 14))
        painter.drawText(6, 15, 'i')
    painter.end()
    return QIcon(pixmap)


class TitleBar(QFrame):
    def __init__(self, window, assets, callbacks):
        super().__init__(window)
        self.owner = window
        self.assets = Path(assets)
        self.theme = None
        self.motion_enabled = True
        self.sound_enabled = True
        self.setObjectName('desktopBar')
        self.setFixedHeight(64)
        row = QHBoxLayout(self)
        row.setContentsMargins(18, 0, 5, 0)
        row.setSpacing(8)
        self.logo = QLabel()
        self.logo.setFixedSize(29, 29)
        self.logo.setPixmap(QPixmap(str(self.assets / 'windows/assets/symbol.png')).scaled(29, 29, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.wordmark = QLabel()
        self.wordmark.setFixedSize(80, 30)
        self.wordmark.setAccessibleName('Melodex')
        row.addWidget(self.logo)
        row.addWidget(self.wordmark)
        row.addSpacing(14)
        for label, callback, shortcut in callbacks:
            button = QPushButton(label)
            button.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            button.setFixedHeight(34)
            button.setProperty('titleAction', True)
            button.setAccessibleName(label)
            button.setToolTip(f'{label} ({shortcut})')
            button.clicked.connect(callback)
            row.addWidget(button)
        self.project = QLabel('Yeni proje')
        self.project.setObjectName('projectName')
        self.project.setMinimumWidth(0)
        row.addWidget(self.project, 1)
        self.update_button = QPushButton('Güncellemeler')
        self.update_button.setProperty('titleAction', True)
        self.update_button.setAccessibleName('Güncellemeleri denetle')
        row.addWidget(self.update_button)
        self.theme_picker = QComboBox()
        self.theme_picker.addItems(list(PALETTES))
        self.theme_picker.setAccessibleName('Tema seç')
        self.theme_picker.setFixedWidth(96)
        row.addWidget(self.theme_picker)
        self.motion_button = self.tool('Animasyonları durdur')
        self.sound_button = self.tool('Açılış sesini aç veya kapat')
        self.help_button = self.tool('Melodex hakkında ve yardım')
        for button in (self.motion_button, self.sound_button, self.help_button):
            row.addWidget(button)
        row.addSpacing(5)
        self.min_button = self.tool('Simge durumuna küçült')
        self.max_button = self.tool('Ekranı kapla')
        self.close_button = self.tool('Melodex uygulamasını kapat')
        self.close_button.setObjectName('windowClose')
        for button in (self.min_button, self.max_button, self.close_button):
            button.setFixedWidth(38)
            row.addWidget(button)
        self.min_button.clicked.connect(window.showMinimized)
        self.max_button.clicked.connect(self.toggle_maximized)
        self.close_button.clicked.connect(window.close)
        for label in (self.logo, self.wordmark, self.project):
            label.installEventFilter(self)
        self.set_theme('Stüdyo')

    def tool(self, label):
        button = QToolButton()
        button.setAccessibleName(label)
        button.setToolTip(label)
        button.setFixedSize(32, 34)
        return button

    def set_project(self, title):
        self.project.setText(self.project.fontMetrics().elidedText(title, Qt.ElideRight, 185))
        self.project.setToolTip(title)

    def wordmark_pixmap(self, color):
        """'melodex' yazısını yerel açılışla aynı harf görsellerinden çizer ve tema rengine boyar."""
        folder = self.assets / 'windows/assets'
        metrics = json.loads((folder / 'letter-metrics.json').read_text(encoding='utf-8'))[:7]
        scale = 30 / metrics[0]['height']
        ratio = 2
        logo = QPixmap(80 * ratio, 30 * ratio)
        logo.setDevicePixelRatio(ratio)
        logo.fill(Qt.transparent)
        painter = QPainter(logo)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        for index, metric in enumerate(metrics):
            letter = QPixmap(str(folder / 'letters' / f'{index}.png'))
            painter.drawPixmap(QRectF(metric['x'] * scale, 0, letter.width() * scale, letter.height() * scale), letter, QRectF(letter.rect()))
        painter.setCompositionMode(QPainter.CompositionMode_SourceIn)
        painter.fillRect(QRectF(0, 0, 80, 30), QColor(color))
        painter.end()
        return logo

    def set_theme(self, theme):
        if theme not in PALETTES or theme == self.theme:
            return
        self.theme = theme
        p = PALETTES[theme]
        self.owner.setStyleSheet(f'''
            QMainWindow{{background:{p['bg']}}}
            QFrame#desktopBar{{background:{p['panel']};border-bottom:1px solid {p['line']}}}
            QLabel{{color:{p['text']};font:12px "Segoe UI"}}
            QLabel#projectName{{color:{p['muted']};padding:0 8px}}
            QPushButton{{background:{p['soft']};color:{p['text']};border:1px solid {p['line']};border-radius:7px;padding:8px 12px;font:600 12px "Segoe UI"}}
            QPushButton[titleAction="true"]{{background:transparent;border:1px solid transparent;padding:8px 9px}}
            QPushButton:hover,QToolButton:hover{{background:{p['soft']}}}
            QPushButton:focus,QToolButton:focus{{border:1px solid {p['accent']}}}
            QPushButton:disabled{{color:{p['muted']}}}
            QToolButton{{background:transparent;color:{p['text']};border:1px solid transparent;border-radius:6px;padding:4px}}
            QToolButton#windowClose:hover{{background:#c93845}}
            QComboBox{{background:{p['bg']};color:{p['text']};border:1px solid {p['line']};border-radius:7px;padding:7px 9px;font:12px "Segoe UI"}}
            QComboBox QAbstractItemView{{background:{p['panel']};color:{p['text']};selection-background-color:{p['soft']}}}
            QComboBox::drop-down{{border:0;width:18px}}
            QStatusBar{{background:{p['panel']};color:{p['muted']};border-top:1px solid {p['line']};font:11px "Segoe UI"}}
        ''')
        self.wordmark.setPixmap(self.wordmark_pixmap(p['text']))
        self.theme_picker.blockSignals(True)
        self.theme_picker.setCurrentText(theme)
        self.theme_picker.blockSignals(False)
        self.refresh_icons()

    def refresh_icons(self):
        color = PALETTES[self.theme]['text']
        for button, name in ((self.min_button, 'minimize'), (self.max_button, 'restore' if self.owner.isMaximized() else 'maximize'),
                             (self.close_button, 'close'), (self.help_button, 'help'),
                             (self.motion_button, 'pause' if self.motion_enabled else 'play'),
                             (self.sound_button, 'sound' if self.sound_enabled else 'muted')):
            button.setIcon(icon(name, color))
        self.max_button.setAccessibleName('Önceki boyuta dön' if self.owner.isMaximized() else 'Ekranı kapla')
        self.max_button.setToolTip(self.max_button.accessibleName())
        self.motion_button.setAccessibleName('Animasyonları durdur' if self.motion_enabled else 'Animasyonları aç')
        self.motion_button.setToolTip(self.motion_button.accessibleName())

    def toggle_maximized(self):
        self.owner.showNormal() if self.owner.isMaximized() else self.owner.showMaximized()
        self.refresh_icons()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.MouseButtonDblClick and event.button() == Qt.LeftButton:
            self.toggle_maximized()
            return True
        if event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
            if self.owner.windowHandle():
                self.owner.windowHandle().startSystemMove()
            return True
        return super().eventFilter(watched, event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.owner.windowHandle():
            self.owner.windowHandle().startSystemMove()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.toggle_maximized()
            event.accept()


class ResizeFrame(QObject):
    """Native edge hit tests avoid widgets covering Chromium's render surface."""
    def __init__(self, window):
        super().__init__(window)
        self.owner = window
        window.installEventFilter(self)

    def hit_test(self, message):
        if self.owner.isMaximized() or self.owner.isFullScreen():
            return None
        import ctypes
        from ctypes import wintypes
        msg = wintypes.MSG.from_address(int(message))
        if msg.message != 0x0084:
            return None
        rect = wintypes.RECT()
        if not ctypes.windll.user32.GetWindowRect(wintypes.HWND(int(self.owner.winId())), ctypes.byref(rect)):
            return None
        x = ctypes.c_short(msg.lParam & 0xffff).value
        y = ctypes.c_short((msg.lParam >> 16) & 0xffff).value
        margin = max(5, round(6 * self.owner.devicePixelRatioF()))
        left, right = x < rect.left + margin, x >= rect.right - margin
        top, bottom = y < rect.top + margin, y >= rect.bottom - margin
        # Win32 HTLEFT..HTBOTTOMRIGHT values, in physical screen coordinates.
        if top and left: return True, 13
        if top and right: return True, 14
        if bottom and left: return True, 16
        if bottom and right: return True, 17
        if left: return True, 10
        if right: return True, 11
        if top: return True, 12
        if bottom: return True, 15
        return None

    def eventFilter(self, watched, event):
        if event.type() == QEvent.WindowStateChange and hasattr(self.owner, 'title_bar'):
            self.owner.title_bar.refresh_icons()
        return super().eventFilter(watched, event)
