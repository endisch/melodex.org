"""Prepare deterministic vector-based branding and a fully local UI copy."""
import math
from pathlib import Path
import re
import shutil
import urllib.request

from PIL import Image, ImageDraw, ImageFont
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = HERE / 'assets'
ASSETS.mkdir(exist_ok=True)
UI = HERE / 'desktop_ui/ui'
UI.mkdir(parents=True, exist_ok=True)
for name in ('index.html', 'site.css', 'themes.css', 'main.js', 'studio-audio.js', 'genres.json','genre-catalogue.json'):
    shutil.copy2(ROOT / 'ui' / name, UI / name)
shutil.copytree(ROOT / 'ui/assets', UI / 'assets', dirs_exist_ok=True)
# Envato allows fixed designs; do not redistribute its font files in the EXE.
for restricted in (UI/'assets').glob('just-sans-*.woff2'):
    restricted.unlink()

fonts = UI / 'assets/fonts'
fonts.mkdir(exist_ok=True)
font_css = []
url = 'https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;650;700&family=Manrope:wght@400;500;600;650;700;750;800&display=swap'
request = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
css = urllib.request.urlopen(request, timeout=30).read().decode()
urls = list(dict.fromkeys(re.findall(r'https://fonts\.gstatic\.com/[^)\s]+', css)))
for index, source in enumerate(urls):
    name = f'font-{index}{Path(source).suffix}'
    target = fonts / name
    if not target.exists():
        target.write_bytes(urllib.request.urlopen(source, timeout=30).read())
    css = css.replace(source, '/assets/fonts/' + name)
for family in ('manrope','dmsans'):
    (fonts / f'{family}-OFL.txt').write_bytes(urllib.request.urlopen(f'https://raw.githubusercontent.com/google/fonts/main/ofl/{family}/OFL.txt',timeout=30).read())
style = (UI / 'site.css').read_text(encoding='utf-8')
style = re.sub(r"@import url\([^\n]+\);", css, style, count=1)
style = re.sub(r"@font-face\{font-family:'JUST Sans';[^}]+\}", '', style)
(UI / 'site.css').write_text(style,encoding='utf-8')
html = (UI / 'index.html').read_text(encoding='utf-8')
html = re.sub(r'<a[^>]*(?:data-windows-download|href="/download/windows")[^>]*>.*?</a>', '', html)
html = re.sub(r'<div class="mx-app-download">.*?</div>', '', html)
html = html.replace('<header class="mx-top">', '<header class="mx-top" hidden>')
html = re.sub(r'<dialog class="mx-intro".*?</dialog>', '', html)
html = html.replace('<script src="/brand.js?v=1.1.0"></script>', '').replace('<link rel="stylesheet" href="/brand.css?v=1.1.0">', '')
html = html.replace('Sesler geçici oturumda tutulur ve 30 dakika kullanılmadığında temizlenir.', 'Sesler bu bilgisayarda işlenir. Kapatmadan önce projeni kaydedersen seslerin de proje dosyasında saklanır.')
html = html.replace('Mikrofon izni istediğinde tarayıcıdan onay verebilirsin.', 'Kayıt için Melodex’in mikrofon isteğine onay verebilirsin.')
(UI / 'index.html').write_text(html,encoding='utf-8')
main = (UI / 'main.js').read_text(encoding='utf-8')
main = main.replace('state.audio=result;', 'state.desktopAudioRevision=Date.now();state.audio=result;')
hook = (HERE / 'bridge.js').read_text(encoding='utf-8')
assert '  icons();boot();' in main
main = main.replace('  icons();boot();',hook + '\n  icons();boot();')
(UI / 'main.js').write_text(main,encoding='utf-8')

image = QImage(512,512,QImage.Format_ARGB32)
image.fill(Qt.transparent)
painter = QPainter(image)
renderer = QSvgRenderer(str(ROOT / 'ui/assets/melodex-sembol.svg'))
renderer.render(painter, QRectF(0,0,512,512))
painter.end()
image.save(str(ASSETS / 'symbol.png'))
symbol = Image.open(ASSETS / 'symbol.png').convert('RGBA')
icon = Image.new('RGBA',(512,512),(0,0,0,0))
draw = ImageDraw.Draw(icon)
draw.rounded_rectangle((8,8,504,504),radius=116,fill='#211b34',outline='#695385',width=3)
icon.alpha_composite(symbol.resize((400,400)),(56,42))
icon.save(ASSETS / 'icon.png')
icon.save(ASSETS / 'melodex.ico',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])

def font(size,bold=False):
    private = ROOT.parents[1] / 'work/envato-just-sans' / ('JUST Sans Bold.otf' if bold else 'JUST Sans Regular.otf')
    if private.exists():
        return ImageFont.truetype(str(private),size)
    return ImageFont.truetype('C:/Windows/Fonts/seguisb.ttf' if bold else 'C:/Windows/Fonts/segoeui.ttf',size)

def art(size):
    w,h=size
    img=Image.new('RGB',size)
    pixels=img.load()
    for y in range(h):
        for x in range(w):
            glow=max(0,1-math.hypot((x-w*.2)/(w*.9),(y-h*.64)/(h*.55)))
            pixels[x,y]=(int(27+glow*27),int(23+glow*13),int(43+glow*52))
    return img

side=art((492,942));d=ImageDraw.Draw(side)
side.paste(symbol.resize((150,150)),(42,64),symbol.resize((150,150)))
d.text((56,232),'melodex',font=font(58,True),fill='#f6f2ff')
d.text((59,314),'SENİN FİKRİN',font=font(20,True),fill='#c2b5f2')
d.text((59,347),'SENİN SESİN',font=font(20,True),fill='#c2b5f2')
for x in range(40,454,9):
    amplitude=8+83*(math.sin(x*.021)**2)*math.exp(-((x-245)/200)**2)
    d.rounded_rectangle((x,570-amplitude,x+3,570+amplitude),2,fill='#9275e4')
d.line((59,755,433,755),fill='#4c3b69',width=2)
d.text((59,786),'WINDOWS İÇİN STÜDYO',font=font(18,True),fill='#c9bedc')
d.text((59,822),'Bir fikirle başlar.',font=font(20),fill='#a69bb8')
side.save(ASSETS/'setup-side.png')
small=Image.new('RGB',(174,174),'#201b31');small.paste(symbol.resize((144,144)),(15,10),symbol.resize((144,144)))
small.save(ASSETS/'setup-small.png')
splash=art((760,420));splash.paste(symbol.resize((150,150)),(60,105),symbol.resize((150,150)))
d=ImageDraw.Draw(splash);d.text((232,116),'melodex',font=font(70,True),fill='#f5f1ff');d.text((237,213),'Şarkına yer aç',font=font(26),fill='#c2b5e3');d.text((64,353),'ARANJMAN STÜDYOSU  /  1.0',font=font(15,True),fill='#8e80aa')
splash.save(ASSETS/'splash.png')
# Keep artwork and sound in sync with the web opening.
shutil.copy2(ROOT/'ui/assets/melodex-logo.wav',ASSETS/'melodex-logo.wav')
background=art((760,420));background.save(ASSETS/'splash-background.png')
frames=ASSETS/'setup-frames';frames.mkdir(exist_ok=True)
for frame in range(20):
    panel=side.copy();d=ImageDraw.Draw(panel)
    # Replace the wave area with the same background and animate its bars.
    panel.paste(art((492,942)).crop((0,460,492,685)),(0,460))
    for x in range(40,454,9):
        amplitude=5+76*(.3+.7*math.sin(x*.028+frame*math.pi/10)**2)*math.sin(math.pi*(x-40)/414)**1.4
        d.rounded_rectangle((x,570-amplitude,x+3,570+amplitude),2,fill='#a58aea')
    panel.resize((328,628),Image.Resampling.LANCZOS).save(frames/f'setup-frame-{frame:02}.bmp')
print(f'Local UI and installer assets ready; {len(urls)} bundled fonts.')
