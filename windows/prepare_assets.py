"""Prepare deterministic vector-based branding and a fully local UI copy (Melodex 2.0, MAİS design language)."""
import math
from pathlib import Path
import re
import shutil

from PIL import Image, ImageDraw, ImageFont
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = HERE / 'assets'
ASSETS.mkdir(exist_ok=True)
for needed in ('letters/0.png', 'letters/6.png', 'letter-metrics.json'):
    assert (ASSETS / needed).exists(), f'windows/assets/{needed} eksik: yerel açılış harfleri depoda bulunmalı.'
UI = HERE / 'desktop_ui/ui'
UI.mkdir(parents=True, exist_ok=True)
for name in ('index.html', 'fonts.css', 'mais.css', 'shell.js', 'main.js', 'picker.js', 'craft.js', 'studio-audio.js', 'genres.json', 'genre-catalogue.json'):
    shutil.copy2(ROOT / 'ui' / name, UI / name)
shutil.copytree(ROOT / 'ui/assets', UI / 'assets', dirs_exist_ok=True)
# Yazı tipleri (Cormorant Garamond, Space Grotesk, JetBrains Mono; SIL OFL) ui/assets/fonts içinde gelir.
# Uygulama içinden hiçbir dış kaynak yüklenmez, bu yüzden derleme sırasında ağdan font indirilmez.
assert list((UI / 'assets/fonts').glob('space-grotesk-latin-*.woff2')), 'Yerel yazı tipleri eksik.'
html = (UI / 'index.html').read_text(encoding='utf-8')
html = re.sub(r'<a[^>]*(?:data-windows-download|href="/download/windows")[^>]*>.*?</a>', '', html, flags=re.S)
html = re.sub(r'<div class="mx-app-download">.*?</div>', '', html, flags=re.S)
html = html.replace('<header class="mx-top">', '<header class="mx-top" hidden>')
# Web açılışı kaldırılır: masaüstünde aynı animasyonu yerel açılış penceresi oynatır.
html = re.sub(r'<dialog class="mx-intro".*?</dialog>', '', html, flags=re.S)
html = html.replace('Sesler geçici oturumda tutulur ve 30 dakika kullanılmadığında temizlenir.', 'Sesler bu bilgisayarda işlenir. Kapatmadan önce projeni kaydedersen seslerin de proje dosyasında saklanır.')
html = html.replace('Mikrofon izni istediğinde tarayıcıdan onay verebilirsin.', 'Kayıt için Melodex’in mikrofon isteğine onay verebilirsin.')
assert 'data-brand-intro' not in html and 'data-windows-download' not in html and 'mx-top" hidden' in html
(UI / 'index.html').write_text(html, encoding='utf-8')
main = (UI / 'main.js').read_text(encoding='utf-8')
main = main.replace('state.audio=result;', 'state.desktopAudioRevision=Date.now();state.audio=result;')
hook = (HERE / 'bridge.js').read_text(encoding='utf-8')
assert '  icons();boot();' in main
main = main.replace('  icons();boot();', hook + '\n  icons();boot();')
(UI / 'main.js').write_text(main, encoding='utf-8')

image = QImage(512, 512, QImage.Format_ARGB32)
image.fill(Qt.transparent)
painter = QPainter(image)
renderer = QSvgRenderer(str(ROOT / 'ui/assets/melodex-sembol.svg'))
renderer.render(painter, QRectF(0, 0, 512, 512))
painter.end()
image.save(str(ASSETS / 'symbol.png'))
symbol = Image.open(ASSETS / 'symbol.png').convert('RGBA')
icon = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
draw = ImageDraw.Draw(icon)
draw.rounded_rectangle((8, 8, 504, 504), radius=116, fill='#12161B', outline='#5A2D23', width=3)
icon.alpha_composite(symbol.resize((400, 400)), (56, 42))
icon.save(ASSETS / 'icon.png')
icon.save(ASSETS / 'melodex.ico', sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])


def font(size, bold=False, italic=False):
    windows = Path('C:/Windows/Fonts')
    names = ('georgiaz.ttf', 'georgiai.ttf') if italic else (('seguisb.ttf',) if bold else ('segoeui.ttf',))
    for name in names:
        if (windows / name).exists():
            return ImageFont.truetype(str(windows / name), size)
    return ImageFont.truetype(str(windows / ('seguisb.ttf' if bold else 'segoeui.ttf')), size)


def art(size):
    """Siyah zemin üzerinde sıcak terracotta ışık; kurulum ve açılış görsellerinin ortak arka planı."""
    w, h = size
    img = Image.new('RGB', size)
    pixels = img.load()
    for y in range(h):
        for x in range(w):
            glow = max(0, 1 - math.hypot((x - w * .2) / (w * .9), (y - h * .64) / (h * .55))) ** 1.4
            pixels[x, y] = (int(9 + glow * 74), int(11 + glow * 22), int(14 + glow * 12))
    return img


side = art((492, 942)); d = ImageDraw.Draw(side)
side.paste(symbol.resize((150, 150)), (42, 64), symbol.resize((150, 150)))
d.text((56, 222), 'melodex', font=font(76, italic=True), fill='#F5F0EB')
d.text((59, 330), 'SENİN FİKRİN', font=font(20, True), fill='#FF8A5B')
d.text((59, 363), 'SENİN SESİN', font=font(20, True), fill='#FF8A5B')
for x in range(40, 454, 9):
    amplitude = 8 + 83 * (math.sin(x * .021) ** 2) * math.exp(-((x - 245) / 200) ** 2)
    d.rounded_rectangle((x, 570 - amplitude, x + 3, 570 + amplitude), 2, fill='#FF543B')
d.line((59, 755, 433, 755), fill='#4A2A22', width=2)
d.text((59, 786), 'WINDOWS İÇİN STÜDYO', font=font(18, True), fill='#CDBFB6')
d.text((59, 822), 'Bir fikirle başlar.', font=font(20), fill='#9A8F89')
side.save(ASSETS / 'setup-side.png')
small = Image.new('RGB', (174, 174), '#0D1014'); small.paste(symbol.resize((144, 144)), (15, 10), symbol.resize((144, 144)))
small.save(ASSETS / 'setup-small.png')
splash = art((760, 420)); splash.paste(symbol.resize((150, 150)), (60, 105), symbol.resize((150, 150)))
d = ImageDraw.Draw(splash); d.text((232, 104), 'melodex', font=font(84, italic=True), fill='#F5F0EB'); d.text((237, 213), 'Şarkına yer aç', font=font(26), fill='#FF9D6A'); d.text((64, 353), 'ARANJMAN STÜDYOSU  /  2.0', font=font(15, True), fill='#8F8680')
splash.save(ASSETS / 'splash.png')
# Sanatçı ve ses web açılışıyla aynı kalır.
shutil.copy2(ROOT / 'ui/assets/melodex-logo.wav', ASSETS / 'melodex-logo.wav')
background = art((760, 420)); background.save(ASSETS / 'splash-background.png')
frames = ASSETS / 'setup-frames'; frames.mkdir(exist_ok=True)
for frame in range(20):
    panel = side.copy(); d = ImageDraw.Draw(panel)
    panel.paste(art((492, 942)).crop((0, 460, 492, 685)), (0, 460))
    for x in range(40, 454, 9):
        amplitude = 5 + 76 * (.3 + .7 * math.sin(x * .028 + frame * math.pi / 10) ** 2) * math.sin(math.pi * (x - 40) / 414) ** 1.4
        d.rounded_rectangle((x, 570 - amplitude, x + 3, 570 + amplitude), 2, fill='#FF7A55')
    panel.resize((328, 628), Image.Resampling.LANCZOS).save(frames / f'setup-frame-{frame:02}.bmp')
print('Local UI and installer assets ready; fonts bundled from ui/assets/fonts.')
