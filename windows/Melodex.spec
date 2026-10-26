# Build with: python -m PyInstaller windows/Melodex.spec
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, copy_metadata
import sys
root=Path(SPECPATH).parent
win=root/'windows'
datas=[(str(win/'desktop_ui'),'desktop_ui'),(str(win/'lisanslar'),'lisanslar')]
datas += [(str(win/'assets'/name),'windows/assets') for name in ('melodex.ico','icon.png','symbol.png','splash.png','splash-background.png','melodex-logo.wav')]
datas += [(str(win/'assets/letters'),'windows/assets/letters'),(str(win/'assets/letter-metrics.json'),'windows/assets')]
datas += [(str(win/'update-public-key.hex'),'windows')]
ca=Path(sys.base_prefix)/'Lib/codex-rejected-cas.pem'
if ca.exists():
    datas += [(str(ca),'.')]
datas += [(str(win/'ffmpeg'),'ffmpeg')]
datas += collect_data_files('soundfile')
for package in ('flask','waitress','numpy','scipy','soundfile','imageio-ffmpeg','PySide6','shiboken6'):
    datas += copy_metadata(package)
a=Analysis([str(win/'melodex_windows.py')],pathex=[str(root),str(win)],binaries=[],datas=datas,
    hiddenimports=['server','desktop','audio_engine','arrangement_engine','creative_assistant','prompts','sliders','imageio_ffmpeg','scipy.signal','scipy.ndimage','scipy.special','scipy.fft','soundfile','waitress','PySide6.QtWebEngineCore','PySide6.QtWebEngineWidgets','PySide6.QtPrintSupport','winsound','updater','cryptography.hazmat.primitives.asymmetric.ed25519'],
    hookspath=[str(win/'hooks')],runtime_hooks=[],excludes=['tkinter','matplotlib','pandas','PyQt5','PyQt6','IPython','pytest','PySide6.QtQml','PySide6.QtQuick','sounddevice','webview'],noarchive=False)
# Qt uses the ICU API supplied by supported Windows versions. A different ICU
# from a developer tool on PATH must never shadow Windows' DLL in this package.
a.binaries=[entry for entry in a.binaries if not (entry[0].lower() in {'icuuc.dll','icuin.dll','icudt.dll'} and 'poppler' in entry[1].lower())]
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,[],exclude_binaries=True,name='Melodex',debug=False,bootloader_ignore_signals=False,strip=False,upx=False,console=False,disable_windowed_traceback=False,
    icon=str(win/'assets/melodex.ico'),version=str(win/'version.txt'))
coll=COLLECT(exe,a.binaries,a.datas,strip=False,upx=False,name='Melodex')
