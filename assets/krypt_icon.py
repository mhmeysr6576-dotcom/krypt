from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont, QLinearGradient, QPen
from PySide6.QtCore import QRectF, Qt


def make_icon():
    pm = QPixmap(256, 256)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(0, 0, 256, 256)
    g.setColorAt(0, QColor("#6d5cff"))
    g.setColorAt(1, QColor("#3a2a8f"))
    p.setBrush(g)
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(QRectF(16, 16, 224, 224), 48, 48)
    p.setPen(QPen(QColor("white"), 14, Qt.SolidLine, Qt.RoundCap))
    p.drawArc(QRectF(88, 60, 80, 80), 30 * 16, 120 * 16)
    p.setBrush(QColor("white"))
    p.drawRoundedRect(QRectF(72, 110, 112, 90), 18, 18)
    p.setPen(QColor("#3a2a8f"))
    p.setFont(QFont("Segoe UI", 26, QFont.Bold))
    p.drawText(QRectF(72, 110, 112, 90), Qt.AlignCenter, "K6")
    p.end()
    return QIcon(pm)
