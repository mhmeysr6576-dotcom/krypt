import os
import sys
import ctypes

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QProgressBar, QMessageBox, QApplication, QFrame,
)
from PySide6.QtGui import (
    QImage, QPainter, QFont, QColor, QPen, QPainterPath, QShortcut,
    QKeySequence, QPixmap, QBrush, QLinearGradient,
)
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF, Signal

from .. import vault, state as statemod, watermark as wm
from .. import device as devmod

TEXT_EXTS = (".txt", ".md", ".csv", ".json", ".xml", ".log", ".ini", ".py", ".html")
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".webp", ".gif")


class ContentWidget(QWidget):
    statusMessage = Signal(str)

    def __init__(self, base_image, meta, parent=None):
        super().__init__(parent)
        self.base = base_image
        self.meta = meta
        self.mode = meta.get("ocr_mode", "yok")
        self.radius = int(meta.get("spotlight_radius", 120))
        self.mouse_pos = QPointF(0, 0)
        self.words = []
        self.word_index = 0
        self.revealed = False
        self.setMouseTracking(True)
        if self.mode == "kelime" and self.meta.get("_text_words"):
            self.words = self.meta["_text_words"]

    def sizeHint(self):
        if self.mode == "kelime" and self.words:
            return self.base.size()
        return self.base.size()

    def mouseMoveEvent(self, ev):
        self.mouse_pos = ev.position()
        if self.mode == "spotlight":
            self.update()

    def mousePressEvent(self, ev):
        if self.mode == "kelime" and self.words:
            if self.word_index < len(self.words) - 1:
                self.word_index += 1
                self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        if self.mode == "kelime" and self.words:
            self._paint_word(p)
        elif self.mode == "spotlight":
            self._paint_spotlight(p)
        else:
            p.drawImage(0, 0, self.base)
        p.end()

    def _paint_word(self, p):
        p.fillRect(self.rect(), QColor("#05060c"))
        word = self.words[self.word_index]
        p.setPen(QColor("#f2f4ff"))
        f = QFont("Segoe UI", 26)
        f.setBold(True)
        p.setFont(f)
        p.drawText(self.rect(), Qt.AlignCenter, word)
        p.setPen(QColor("#4a5290"))
        f2 = QFont("Segoe UI", 9)
        p.setFont(f2)
        p.drawText(
            QRectF(0, self.height() - 34, self.width(), 24),
            Qt.AlignCenter,
            f"Kelime {self.word_index + 1} / {len(self.words)}  —  sonraki kelime icin tiklayin",
        )

    def _paint_spotlight(self, p):
        path = QPainterPath()
        path.addEllipse(self.mouse_pos, self.radius, self.radius)
        p.setClipPath(path)
        p.drawImage(0, 0, self.base)
        p.setClipping(False)
        p.setPen(QPen(QColor("#6d5cff"), 2))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(self.mouse_pos, self.radius, self.radius)


class PreviewWindow(QMainWindow):
    def __init__(self, path, data, meta, bypass, parent=None):
        super().__init__(parent)
        self.path = path
        self.data = data
        self.meta = dict(meta)
        self.bypass = bypass
        self.fid = meta.get("file_id", "")
        self.revealed = not meta.get("hidden_mode", False)
        self.setWindowTitle("KRYPT — Guvenli Onizleme")
        self.resize(1000, 760)

        central = QWidget()
        self.setCentralWidget(central)
        lay = QVBoxLayout(central)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self.content_host = QScrollArea()
        self.content_host.setWidgetResizable(True)
        self.content_host.setFrameShape(QFrame.NoFrame)
        self.content_host.setStyleSheet("background:#05060c; border:none;")
        lay.addWidget(self.content_host, 1)

        self.content = self._build_content()
        self.content_host.setWidget(self.content)

        bar = QWidget()
        bar.setStyleSheet("background:#0a0d1c; border-top:1px solid #232a4d;")
        bar_lay = QHBoxLayout(bar)
        bar_lay.setContentsMargins(14, 10, 14, 10)
        self.status_chip = QLabel("🔒 Guvenli onizleme — icerik resim olarak render edilir, secilemez")
        self.status_chip.setObjectName("chip")
        bar_lay.addWidget(self.status_chip)
        bar_lay.addStretch(1)

        def bar_btn(text, handler, style=""):
            b = QPushButton(text)
            b.setStyleSheet(style)
            b.clicked.connect(handler)
            bar_lay.addWidget(b)
            return b

        if meta.get("allow_external", True):
            bar_btn("🌐 Harici Ac", self.external_open)
        if meta.get("allow_save", True):
            bar_btn("💾 Kaydet", self.save_as)
        bar_btn("📸 Filigran", self.flash_screenshot_watermark)
        close_btn = QPushButton("Kapat")
        close_btn.clicked.connect(self.close)
        bar_lay.addWidget(close_btn)
        lay.addWidget(bar)

        self.screenshot_overlay = QLabel(self)
        self.screenshot_overlay.setStyleSheet(
            "background:rgba(109,92,255,230); color:white; font-size:22px; font-weight:800;"
            "border-radius:0px;"
        )
        self.screenshot_overlay.setAlignment(Qt.AlignCenter)
        self.screenshot_overlay.hide()

        self.decoy_overlay = QWidget(self)
        self.decoy_overlay.setStyleSheet("background:#0d1022;")
        decoy_lay = QVBoxLayout(self.decoy_overlay)
        decoy_lay.addStretch(1)
        decoy_lbl = QLabel("Dosya hazirlanıyor...")
        decoy_lbl.setAlignment(Qt.AlignCenter)
        decoy_lbl.setStyleSheet("color:#aab2e0; font-size:15px;")
        self.decoy_bar = QProgressBar()
        self.decoy_bar.setRange(0, 100)
        decoy_lay.addWidget(decoy_lbl)
        decoy_lay.addWidget(self.decoy_bar)
        decoy_lay.addStretch(1)
        self.decoy_overlay.hide()

        self.hidden_overlay = QLabel(self)
        self.hidden_overlay.setStyleSheet(
            "background:#0d1022; color:#3a4380; font-size:16px; font-weight:700;"
        )
        self.hidden_overlay.setAlignment(Qt.AlignCenter)
        self.hidden_overlay.setText("KRYPT\n\n(Ctrl+Shift+K)")
        self.hidden_overlay.hide()

        if meta.get("hidden_mode"):
            self.hidden_overlay.show()
            self.revealed = False
            QShortcut(QKeySequence("Ctrl+Shift+K"), self, self.toggle_hidden)

        decoy_s = int(meta.get("decoy_seconds") or 0)
        if decoy_s > 0 and not bypass:
            self.decoy_overlay.setGeometry(self.rect())
            self.decoy_overlay.show()
            self.decoy_overlay.raise_()
            self._decoy_step(0, decoy_s * 10)

        if meta.get("flicker") and not bypass:
            self._flicker_on = False
            self.flicker_timer = QTimer(self)
            self.flicker_timer.timeout.connect(self._flicker_tick)
            self.flicker_timer.start(40)

        self._apply_display_affinity()

    def _flicker_tick(self):
        self._flicker_on = not self._flicker_on
        if self._flicker_on:
            self.screenshot_overlay.setText("")
            self.screenshot_overlay.setStyleSheet(
                "background:rgba(0,0,0,38); border-radius:0px;"
            )
            self.screenshot_overlay.setGeometry(self.rect())
            self.screenshot_overlay.show()
        else:
            self.screenshot_overlay.hide()
            self.screenshot_overlay.setStyleSheet(
                "background:rgba(109,92,255,230); color:white; font-size:22px;"
                "font-weight:800; border-radius:0px;"
            )

    def _decoy_step(self, value, total):
        if value > total:
            self.decoy_overlay.hide()
            return
        self.decoy_bar.setValue(int(100 * value / max(total, 1)))
        QTimer.singleShot(100, lambda: self._decoy_step(value + 1, total))

    def toggle_hidden(self):
        self.revealed = not self.revealed
        self.hidden_overlay.setVisible(not self.revealed)

    def _apply_display_affinity(self):
        if sys.platform != "win32":
            return
        try:
            hwnd = int(self.winId())
            ok = ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, 0x11)
            if not ok:
                ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, 0x01)
        except Exception:
            pass

    def _build_content(self):
        name = (self.meta.get("orig_name") or "").lower()
        factor = self._degradation_factor()
        if name.endswith(IMAGE_EXTS):
            base = self._image_base(factor)
        else:
            base = self._text_base(factor)
        return ContentWidget(base, self.meta)

    def _degradation_factor(self):
        if self.bypass or not self.meta.get("degradation"):
            return 1
        st = statemod.get(self.fid)
        opens = max(int(st.get("opens", 1)), 1)
        return min(1 + max(opens - 1, 0), 5)

    def _watermark_text(self):
        return self.meta.get("personal_watermark") or ""

    def _stamp_watermark(self, img):
        text = self._watermark_text()
        if not text or not self.meta.get("watermark_visible", True):
            if not text:
                return img
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        f = QFont("Segoe UI", max(12, img.width() // 46))
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(30, 30, 80, 38))
        p.save()
        p.translate(img.width() / 2, img.height() / 2)
        p.rotate(-28)
        p.drawText(QRectF(-img.width(), -40, img.width() * 2, 80), Qt.AlignCenter, text)
        p.restore()
        p.setPen(QColor(30, 30, 80, 60))
        f2 = QFont("Segoe UI", 9)
        p.setFont(f2)
        p.drawText(
            QRectF(0, img.height() - 30, img.width() - 12, 22),
            Qt.AlignRight | Qt.AlignVCenter,
            f"{text}  ·  {devmod.short_device_id()}",
        )
        p.end()
        return img

    def _image_base(self, factor):
        img = QImage.fromData(self.data)
        if img.isNull():
            return QImage(400, 200, QImage.Format_RGB32)
        if factor > 1:
            small = img.scaled(
                max(img.width() // factor, 1), max(img.height() // factor, 1),
                Qt.KeepAspectRatio, Qt.SmoothTransformation,
            )
            img = small.scaled(img.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        return self._stamp_watermark(img)

    def _text_base(self, factor):
        try:
            text = self.data.decode("utf-8")
        except Exception:
            try:
                text = self.data.decode("cp1254")
            except Exception:
                text = self.data.decode("utf-8", "replace")
        self.meta["_text_words"] = text.split()
        width = 940
        doc_font = QFont("Segoe UI", 11)
        from PySide6.QtGui import QTextDocument

        doc = QTextDocument()
        doc.setDefaultFont(doc_font)
        doc.setPlainText(text)
        doc.setTextWidth(width - 80)
        h = int(doc.size().height()) + 90
        img = QImage(width, h, QImage.Format_RGB32)
        img.fill(QColor("#fbfbfd"))
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(40, 45)
        doc.drawContents(p)
        p.end()
        if factor > 1:
            small = img.scaled(
                max(width // factor, 1), max(h // factor, 1),
                Qt.IgnoreAspectRatio, Qt.SmoothTransformation,
            )
            img = small.scaled(width, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        return self._stamp_watermark(img)

    def resizeEvent(self, ev):
        for overlay in (self.screenshot_overlay, self.decoy_overlay, self.hidden_overlay):
            overlay.setGeometry(self.rect())
        super().resizeEvent(ev)

    def showEvent(self, ev):
        super().showEvent(ev)
        self._apply_display_affinity()
        if self.meta.get("screenshot_watermark") and not self.bypass:
            self.flash_screenshot_watermark()

    def changeEvent(self, ev):
        super().changeEvent(ev)
        if (
            self.isActiveWindow()
            and self.meta.get("screenshot_watermark")
            and not self.bypass
        ):
            self.flash_screenshot_watermark()

    def flash_screenshot_watermark(self):
        text = self._watermark_text() or "KRYPT"
        self.screenshot_overlay.setText(
            f"🔒 {text} · {devmod.short_device_id()} · {vault.now_iso()}"
        )
        self.screenshot_overlay.setGeometry(self.rect())
        self.screenshot_overlay.show()
        self.screenshot_overlay.raise_()
        QTimer.singleShot(1500, self.screenshot_overlay.hide)

    def external_open(self):
        try:
            vault.open_external(self.path, self.data, self.meta, self.fid)
            self.status_chip.setText("🌐 Harici uygulamada acildi (filigran gomulu)")
        except Exception as e:
            QMessageBox.warning(self, "Engellendi", str(e))

    def save_as(self):
        from PySide6.QtWidgets import QFileDialog

        name = self.meta.get("orig_name") or "krypt_output.bin"
        dest, _ = QFileDialog.getSaveFileName(self, "Kaydet", name)
        if not dest:
            return
        try:
            vault.save_external(self.path, self.data, self.meta, dest)
            self.status_chip.setText(f"💾 Kaydedildi: {dest}")
        except Exception as e:
            QMessageBox.warning(self, "Engellendi", str(e))

    def closeEvent(self, ev):
        if (
            self.meta.get("burn_after_read")
            and not self.bypass
            and os.path.exists(self.path)
        ):
            ans = QMessageBox.question(
                self,
                "Burn After Reading",
                "Bu dosya ilk okumadan sonra otomatik silinecek.\nSimdi imha edilsin mi?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if ans == QMessageBox.Yes:
                vault.self_destruct(self.path)
                statemod.remove(self.fid)
        super().closeEvent(ev)
