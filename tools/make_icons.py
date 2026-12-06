"""Render ytdnld/resources/icon.svg to icon.png (256 px) and icon.ico (16-256 px).

    python tools/make_icons.py
"""
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

RES = Path(__file__).resolve().parents[1] / "ytdnld" / "resources"


def render(size: int) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer(str(RES / "icon.svg")).render(p)
    p.end()
    return img


def main() -> int:
    QGuiApplication.instance() or QGuiApplication(sys.argv[:1] + ["-platform", "offscreen"])
    render(256).save(str(RES / "icon.png"))
    # Qt's ICO writer stores one image per file; build a multi-size ICO by hand (PNG-compressed entries).
    import io
    import struct

    from PySide6.QtCore import QBuffer, QIODevice
    sizes = [16, 24, 32, 48, 64, 128, 256]
    blobs = []
    for s in sizes:
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        render(s).save(buf, "PNG")
        blobs.append(bytes(buf.data()))
    out = io.BytesIO()
    out.write(struct.pack("<HHH", 0, 1, len(sizes)))
    offset = 6 + 16 * len(sizes)
    for s, b in zip(sizes, blobs):
        out.write(struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(b), offset))
        offset += len(b)
    for b in blobs:
        out.write(b)
    (RES / "icon.ico").write_bytes(out.getvalue())
    print("written:", RES / "icon.png", RES / "icon.ico")
    return 0


if __name__ == "__main__":
    sys.exit(main())
