# PyInstaller spec for yt-dnld (Windows and Linux). Build from the repository root:
#   python -m PyInstaller --noconfirm packaging/yt-dnld.spec
# Result: dist/yt-dnld/ (one folder with the yt-dnld executable).
import sys
from pathlib import Path

ROOT = Path(SPECPATH).parent
WIN = sys.platform == "win32"

a = Analysis(
    [str(ROOT / "packaging" / "launcher.py")],
    pathex=[str(ROOT)],
    datas=[
        (str(ROOT / "ytdnld" / "resources"), "ytdnld/resources"),
        (str(ROOT / "docs"), "docs"),
        (str(ROOT / "README.md"), "."),
        (str(ROOT / "LICENSE"), "."),
    ],
    # Loaded dynamically: translations (importlib) and yt-dlp's cookie reader (Boosty sign-in).
    hiddenimports=["ytdnld.lang_ru", "yt_dlp.cookies", "PySide6.QtSvg", "PySide6.QtNetwork"],
    excludes=["tkinter", "unittest", "pydoc", "pytest",
              "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtQml", "PySide6.QtQuick",
              "PySide6.Qt3DCore", "PySide6.QtMultimedia", "PySide6.QtCharts", "PySide6.QtDataVisualization",
              "PySide6.QtPdf", "PySide6.QtBluetooth", "PySide6.QtPositioning", "PySide6.QtSql"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="yt-dnld",
    console=False,
    icon=str(ROOT / "ytdnld" / "resources" / ("icon.ico" if WIN else "icon.png")),
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="yt-dnld", upx=False)
