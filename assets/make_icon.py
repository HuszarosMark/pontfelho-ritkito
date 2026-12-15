"""A program ikonja: pontokból álló felhő egy szerveregység fölött. Kimenet: icon.png (512) és icon.ico.

Futtatás: .venv\\Scripts\\python assets\\make_icon.py
Minden méret külön készül: kis méretben kevesebb és nagyobb pont, hogy 16 képpontnál is olvasható legyen."""
import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QPen

HERE = Path(__file__).resolve().parent


def cloud() -> QPainterPath:
    """Felhő körvonala 0..100-as egységben."""
    p = QPainterPath()
    p.setFillRule(Qt.WindingFill)
    for x, y, r in ((28, 48, 14), (49, 37, 21.5), (73, 47, 15)):
        p.addEllipse(QPointF(x, y), r, r)
    p.addRoundedRect(QRectF(14, 42, 74, 20), 10, 10)
    return p.simplified()


def mix(a: QColor, b: QColor, t: float) -> QColor:
    return QColor(*(round(u + (v - u) * t) for u, v in zip(a.getRgb()[:3], b.getRgb()[:3])))


def render(size: int) -> QImage:
    ss = 8 if size <= 64 else 2
    n = size * ss
    img = QImage(n, n, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    g = QPainter(img)
    g.setRenderHint(QPainter.Antialiasing)
    g.scale(n / 100, n / 100)
    g.setPen(Qt.NoPen)

    m = 1 if size <= 32 else 3
    bg = QLinearGradient(0, m, 0, 100 - m)
    bg.setColorAt(0, QColor("#1d4e89"))
    bg.setColorAt(1, QColor("#0b2342"))
    g.setBrush(bg)
    g.drawRoundedRect(QRectF(m, m, 100 - 2 * m, 100 - 2 * m), 21, 21)

    c = cloud()
    top, bottom = QColor("#ffffff"), QColor("#6cc5f5")
    if size <= 48:          # tömör felhő: ennyi képponton a pontok összefolynának
        f = QLinearGradient(0, 17, 0, 61)
        f.setColorAt(0, top)
        f.setColorAt(1, bottom)
        g.setBrush(f)
        g.drawPath(c)
    else:
        g.setBrush(QColor(140, 205, 250, 46))
        g.drawPath(c)
        step = 6.1 if size <= 64 else 4.6
        rmax = step * 0.42
        row, y = 0, 18.2
        while y < 61.5:
            x = 49 - step * 9 + (step / 2 if row % 2 else 0)
            while x < 90:
                if all(c.contains(QPointF(x + dx, y + dy)) for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                    g.setBrush(mix(top, bottom, (y - 17) / 46))
                    r = rmax * (0.72 + 0.28 * (y - 17) / 46)
                    g.drawEllipse(QPointF(x, y), r, r)
                x += step
            y += step * 0.866
            row += 1

    # szerveregység, állapotjelzővel
    unit = QRectF(15, 70, 70, 14.5) if size > 32 else QRectF(15, 69, 70, 17)
    g.setBrush(QColor("#e8f1fa"))
    g.drawRoundedRect(unit, 4.5, 4.5)
    g.setBrush(QColor("#22a06b"))
    led = 3.1 if size > 32 else 4.6
    g.drawEllipse(QPointF(unit.right() - 9, unit.center().y()), led, led)
    if size > 32:
        g.setPen(QPen(QColor("#5b7ea6"), 2.6, Qt.SolidLine, Qt.RoundCap))
        for x in (23, 30, 37, 44):
            g.drawLine(QPointF(x, unit.center().y() - 2.8), QPointF(x, unit.center().y() + 2.8))
    g.end()
    return img.scaled(size, size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)


def png(img: QImage) -> bytes:
    b = QBuffer()
    b.open(QBuffer.ReadWrite)
    img.save(b, "PNG")
    return bytes(b.data())


if __name__ == "__main__":
    app = QGuiApplication(sys.argv)
    render(512).save(str(HERE / "icon.png"))
    sizes = (16, 20, 24, 32, 40, 48, 64, 128, 256)
    blobs = [png(render(s)) for s in sizes]
    head, off = struct.pack("<HHH", 0, 1, len(sizes)), 6 + 16 * len(sizes)
    for s, b in zip(sizes, blobs):
        head += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(b), off)
        off += len(b)
    (HERE / "icon.ico").write_bytes(head + b"".join(blobs))
    if len(sys.argv) > 1:   # ellenőrző lap
        sheet = QImage(1000, 560, QImage.Format_ARGB32)
        sheet.fill(QColor("#f3f5f9"))
        g, x = QPainter(sheet), 10
        g.drawImage(QRectF(10, 10, 400, 400), render(512))
        for s in (256, 64, 48):
            g.drawImage(430 + x, 20, render(s))
            x += s + 20
        for i, s in enumerate((16, 24, 32, 48)):
            g.drawImage(QRectF(430 + i * 135, 300, 125, 125), render(s))
            g.drawImage(430 + i * 135, 440, render(s))
        g.end()
        sheet.save(sys.argv[1])
