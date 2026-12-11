import os
import platform

from PySide6.QtWidgets import (
    QMainWindow, QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QStackedWidget, QFrame, QMessageBox, QFileDialog, QCheckBox,
    QFormLayout, QComboBox, QSpinBox, QTableWidget, QTableWidgetItem,
    QListWidget, QInputDialog, QApplication, QHeaderView, QSizePolicy,
)
from PySide6.QtCore import Qt

from .. import vault, ce, device as devmod, usb as usbmod, state as statemod
from .. import crypto_engine as cengine
from . import theme
from .create_wizard import CreateWizard
from .preview_window import PreviewWindow, wm


NAV = [
    ("home", "🏠  Ana Sayfa"),
    ("create", "📝  Olustur"),
    ("open", "📂  Ac"),
    ("ops", "📋  Dosya Islemleri"),
    ("master", "🔑  Master Mod"),
    ("usb", "🔌  USB Anahtar"),
    ("about", "ℹ   Hakkinda"),
]


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("KRYPT v6 — Dijital Haklar Yonetimi")
        self.resize(1180, 760)
        self.setMinimumSize(980, 640)

        root = QWidget()
        self.setCentralWidget(root)
        lay = QHBoxLayout(root)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(240)
        s_lay = QVBoxLayout(sidebar)
        s_lay.setContentsMargins(16, 24, 16, 20)
        s_lay.setSpacing(6)
        logo = QLabel("🔐 KRYPT")
        logo.setObjectName("appTitle")
        sub = QLabel("v6 · DRM & Korumali Dosya")
        sub.setObjectName("appSubtitle")
        s_lay.addWidget(logo)
        s_lay.addWidget(sub)
        s_lay.addSpacing(18)
        self.nav_buttons = {}
        for key, label in NAV:
            b = QPushButton(label)
            b.setProperty("class", "nav")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet(
                "QPushButton { text-align:left; padding:11px 16px; border:none; border-radius:10px;"
                "color:#9aa3cf; font-size:13px; font-weight:600; background:transparent; }"
                "QPushButton:hover { background:#171d3a; color:#dfe3ff; }"
                "QPushButton:checked { background:qlineargradient(x1:0,y1:0,x2:1,y2:0,"
                "stop:0 #6d5cff, stop:1 #4a3ddb); color:white; }"
            )
            b.clicked.connect(lambda _, k=key: self.navigate(k))
            s_lay.addWidget(b)
            self.nav_buttons[key] = b
        s_lay.addStretch(1)
        footer = QLabel('"Dosya senin,\nkurallar senin,\nkontrol senin."')
        footer.setObjectName("appSubtitle")
        s_lay.addWidget(footer)
        lay.addWidget(sidebar)

        self.stack = QStackedWidget()
        lay.addWidget(self.stack, 1)
        self.pages = {}
        self.stack.addWidget(self._page_home())
        self.stack.addWidget(self._page_create())
        self.stack.addWidget(self._page_open())
        self.stack.addWidget(self._page_ops())
        self.stack.addWidget(self._page_master())
        self.stack.addWidget(self._page_usb())
        self.stack.addWidget(self._page_about())
        self.navigate("home")

    def navigate(self, key):
        for k, b in self.nav_buttons.items():
            b.setChecked(k == key)
        self.stack.setCurrentIndex(NAV.index(next(n for n in NAV if n[0] == key)))

    def _header(self, title, subtitle=""):
        wrap = QWidget()
        v = QVBoxLayout(wrap)
        v.setContentsMargins(0, 0, 0, 4)
        t = QLabel(title)
        t.setObjectName("pageHeader")
        v.addWidget(t)
        if subtitle:
            s = QLabel(subtitle)
            s.setObjectName("muted")
            s.setWordWrap(True)
            v.addWidget(s)
        return wrap

    def _page_home(self):
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(28, 26, 28, 24)
        v.setSpacing(16)
        hero = QFrame()
        hero.setObjectName("hero")
        hv = QVBoxLayout(hero)
        hv.setContentsMargins(30, 26, 30, 26)
        t = QLabel("KRYPT v6")
        t.setObjectName("heroTitle")
        p = QLabel(
            "Herhangi bir dosyayi .krypt formatina kriptola. Sadece senin kurallarinla acilir:\n"
            "izinsiz kopyalanamaz, tasinamaz, kurcalanirse kendini imha eder, sana alarm gonderir."
        )
        p.setObjectName("heroText")
        p.setWordWrap(True)
        hv.addWidget(t)
        hv.addWidget(p)
        btn_row = QHBoxLayout()
        b1 = QPushButton("📝  Yeni Dosya Kriptola")
        b1.setStyleSheet(
            "background:white; color:#241a5e; border:none; border-radius:10px;"
            "padding:11px 22px; font-weight:800;"
        )
        b1.clicked.connect(lambda: self.navigate("create"))
        b2 = QPushButton("📂  Krypt Dosyasi Ac")
        b2.setStyleSheet(
            "background:rgba(255,255,255,0.12); color:white; border:1px solid rgba(255,255,255,0.35);"
            "border-radius:10px; padding:11px 22px; font-weight:700;"
        )
        b2.clicked.connect(lambda: self.navigate("open"))
        btn_row.addWidget(b1)
        btn_row.addWidget(b2)
        btn_row.addStretch(1)
        hv.addLayout(btn_row)
        v.addWidget(hero)

        grid = QHBoxLayout()
        grid.setSpacing(12)
        feats = [
            ("🚫", "Izinsiz Kopyalama Engelli", "Kopya siniri 0 ise dosya kopyalanamaz; her kopya limiti dusurur ve yeni kimlik alir."),
            ("🚚", "Kontrollu Tasima", "Baska cihaza tasima tasima hakki dusurur; hakki biten dosya tasinamaz."),
            ("🛡", "Self-Destruct", "Kurcalama esigi asilirsa dosya 3 gecisli rastgele veriyle silinir."),
            ("🍯", "Honeytoken", "Yem kopya acilirsa Telegram'a aninda alarm gider."),
            ("👁", "OCR Korumasi", "Spotlight veya kelime-kelime gorunum; ekran goruntusu korumasi (WDA)."),
            ("🔑", "Master Mod", "Master sifre ile tum limitler bypass, metadata sonradan duzenlenir."),
        ]
        for icon, title, text in feats:
            card = QFrame()
            card.setStyleSheet(
                "QFrame { background:#141936; border:1px solid #242c55; border-radius:14px; }"
            )
            cv = QVBoxLayout(card)
            cv.setContentsMargins(16, 14, 16, 14)
            ic = QLabel(icon)
            ic.setStyleSheet("font-size:20px; border:none;")
            tt = QLabel(title)
            tt.setStyleSheet("color:white; font-weight:700; font-size:12px; border:none;")
            tx = QLabel(text)
            tx.setStyleSheet("color:#8a93c4; font-size:11px; border:none;")
            tx.setWordWrap(True)
            cv.addWidget(ic)
            cv.addWidget(tt)
            cv.addWidget(tx)
            grid.addWidget(card)
        v.addLayout(grid)
        v.addStretch(1)
        return page

    def _page_create(self):
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(28, 26, 28, 24)
        v.addWidget(self._header("📝 Olustur", "Bir dosyayi .krypt formatina kriptola — 10 sekmede tum kurallari belirle."))
        box, bv = self._card()
        desc = QLabel(
            "Kaynak dosyaniz DEGISTIRILMEZ. Icerik 11 guclu algoritmadan biriyle sifrelenir,\n"
            "kurallar AES-256-GCM ile korunan metadata'ya gomulur."
        )
        desc.setObjectName("muted")
        bv.addWidget(desc)
        row = QHBoxLayout()
        b = QPushButton("10 Sekmeli Ayar Panelini Ac  →")
        b.setStyleSheet(
            "background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #6d5cff,stop:1 #4a3ddb);"
            "color:white;border:none;border-radius:9px;padding:11px 24px;font-weight:700;"
        )
        b.clicked.connect(self.open_wizard)
        row.addWidget(b)
        row.addStretch(1)
        bv.addLayout(row)
        v.addWidget(box)
        v.addStretch(1)
        return page

    def _card(self):
        frame = QFrame()
        frame.setStyleSheet(
            "QFrame { background:#141936; border:1px solid #242c55; border-radius:14px; }"
        )
        v = QVBoxLayout(frame)
        v.setContentsMargins(18, 16, 18, 16)
        v.setSpacing(10)
        return frame, v

    def open_wizard(self):
        wiz = CreateWizard(self)
        if wiz.exec():
            self.refresh_all()

    def refresh_all(self):
        pass

    def _page_open(self):
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(28, 26, 28, 24)
        v.setSpacing(14)
        v.addWidget(self._header("📂 Ac", "12 katmanli kontrol zinciri: format, sifre, cihaz, USB, baglam, zaman, geofence, tanik, haklar..."))
        box, bv = self._card("DOSYA GIRISI")
        form = QFormLayout()
        form.setSpacing(12)
        self.open_path = QLineEdit()
        self.open_path.setPlaceholderText("C:\\...\\dosya.krypt")
        pick = QPushButton("Sec...")
        pick.clicked.connect(self._pick_open)
        prow = QHBoxLayout()
        prow.addWidget(self.open_path, 1)
        prow.addWidget(pick)
        self.open_pw = QLineEdit()
        self.open_pw.setEchoMode(QLineEdit.Password)
        self.open_pw.setPlaceholderText("Dosya sifresi")
        self.open_master = QLineEdit()
        self.open_master.setEchoMode(QLineEdit.Password)
        self.open_master.setPlaceholderText("Master sifre (opsiyonel — tum limitleri bypass eder)")
        self.open_recovery = QLineEdit()
        self.open_recovery.setEchoMode(QLineEdit.Password)
        self.open_recovery.setPlaceholderText("Kurtarma kodu (opsiyonel)")
        wrow = QHBoxLayout()
        self.open_witness = QLineEdit()
        self.open_witness.setEchoMode(QLineEdit.Password)
        self.open_witness.setPlaceholderText("Tanik sifresi (gerekliyse)")
        self.open_witness2 = QLineEdit()
        self.open_witness2.setEchoMode(QLineEdit.Password)
        self.open_witness2.setPlaceholderText("Tanik sifresi (tekrar)")
        wrow.addWidget(self.open_witness, 1)
        wrow.addWidget(self.open_witness2, 1)
        form.addRow("Dosya:", prow)
        form.addRow("Sifre:", self.open_pw)
        form.addRow("Master:", self.open_master)
        form.addRow("Kurtarma:", self.open_recovery)
        form.addRow("Tanik:", wrow)
        bv.addLayout(form)
        btn_row = QHBoxLayout()
        open_btn = QPushButton("🔓 Guvenli Ac")
        open_btn.setStyleSheet(
            "background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #6d5cff,stop:1 #4a3ddb);"
            "color:white;border:none;border-radius:9px;padding:11px 26px;font-weight:700;"
        )
        open_btn.clicked.connect(self.do_open)
        btn_row.addWidget(open_btn)
        btn_row.addStretch(1)
        bv.addLayout(btn_row)
        v.addWidget(box)
        v.addStretch(1)
        return page

    def _pick_open(self):
        path, _ = QFileDialog.getOpenFileName(self, "Krypt dosyasi sec", "", "Krypt (*.krypt);;Tum dosyalar (*)")
        if path:
            self.open_path.setText(path)

    def do_open(self):
        path = self.open_path.text().strip()
        if not path or not os.path.isfile(path):
            QMessageBox.warning(self, "Dosya yok", "Gecerli bir .krypt dosyasi secin.")
            return
        master = self.open_master.text() or None
        recovery = self.open_recovery.text() or None
        password = self.open_pw.text() or None
        witness = None
        if self.open_witness.text():
            if self.open_witness.text() != self.open_witness2.text():
                QMessageBox.warning(self, "Tanik sifresi", "Iki tanik sifresi ayni olmali (iki kisi birlikte girmeli).")
                return
            witness = self.open_witness.text()
        try:
            if not (master or recovery):
                if not password:
                    QMessageBox.warning(self, "Sifre", "Dosya sifresi gerekli.")
                    return
            QApplication.setOverrideCursor(Qt.WaitCursor)
            data, meta, bypass, tampered, count = vault.open_file(
                path, password=password, master=master, recovery=recovery, witness=witness
            )
        except vault.DestroyedError as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "🛡 DOSYA IMHA EDILDI", str(e))
            return
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "Acilis reddedildi", str(e))
            return
        QApplication.restoreOverrideCursor()
        if meta.get("open_confirm") and not bypass:
            ans = QMessageBox.question(self, "Acilis onayi", "Bu dosya her acilista izin ister.\nSimdi acilsin mi?", QMessageBox.Yes | QMessageBox.No)
            if ans != QMessageBox.Yes:
                return
        warn = ""
        if tampered:
            warn = f"⚠ TAMPER UYARISI: dosya kurcalanmis gorunuyor (sayac: {count}).\n\n"
        QMessageBox.information(self, "Acildi", f"{warn}Dosya guvenli onizlemede aciliyor...\nGoruntuleme sayaci: {meta.get('view_limit', -1)}")
        self.pw = PreviewWindow(path, data, meta, bypass, parent=self)
        self.pw.show()

    def _page_ops(self):
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(28, 26, 28, 24)
        v.setSpacing(14)
        v.addWidget(self._header("📋 Dosya Islemleri", "Kopyala / Tasi / Bilgi / Duzenle — tum islemler limit ve tamper kontrolunden gecer."))
        box, bv = self._card("ISLEM YAPILACAK DOSYA")
        form = QFormLayout()
        form.setSpacing(12)
        self.ops_path = QLineEdit()
        self.ops_path.setPlaceholderText("C:\\...\\dosya.krypt")
        pick = QPushButton("Sec...")
        pick.clicked.connect(self._pick_ops)
        prow = QHBoxLayout()
        prow.addWidget(self.ops_path, 1)
        prow.addWidget(pick)
        self.ops_pw = QLineEdit()
        self.ops_pw.setEchoMode(QLineEdit.Password)
        self.ops_pw.setPlaceholderText("Dosya sifresi")
        form.addRow("Dosya:", prow)
        form.addRow("Sifre:", self.ops_pw)
        bv.addLayout(form)
        btns = QHBoxLayout()
        for label, handler, danger in [
            ("📋 Kopyala", self.ops_copy, False),
            ("🚚 Tasi", self.ops_move, False),
            ("📊 Bilgi", self.ops_info, False),
            ("✏ Duzenle", self.ops_edit, False),
            ("🗑 Imha Et", self.ops_destroy, True),
        ]:
            b = QPushButton(label)
            if danger:
                b.setStyleSheet(
                    "background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #e0455e,stop:1 #b32b47);"
                    "color:white;border:none;border-radius:9px;padding:10px 18px;font-weight:700;"
                )
            b.clicked.connect(handler)
            btns.addWidget(b)
        btns.addStretch(1)
        bv.addLayout(btns)
        v.addWidget(box)
        v.addStretch(1)
        return page

    def _pick_ops(self):
        path, _ = QFileDialog.getOpenFileName(self, "Krypt dosyasi sec", "", "Krypt (*.krypt);;Tum dosyalar (*)")
        if path:
            self.ops_path.setText(path)

    def _ops_creds(self):
        path = self.ops_path.text().strip()
        if not path or not os.path.isfile(path):
            QMessageBox.warning(self, "Dosya yok", "Gecerli bir .krypt dosyasi secin.")
            return None, None
        return path, self.ops_pw.text() or None

    def ops_copy(self):
        path, pw = self._ops_creds()
        if not path:
            return
        try:
            header, meta, pw_key, enc_data, enc_meta, bypass, fid = vault.load_for_operation(path, password=pw)
        except Exception as e:
            QMessageBox.critical(self, "Hata", str(e))
            return
        remaining = "Sinirsiz (master)" if bypass else str(meta.get("copy_limit", 0))
        dest, _ = QFileDialog.getSaveFileName(
            self, "Kopyayi kaydet",
            os.path.splitext(path)[0] + "_kopya.krypt",
            "Krypt (*.krypt)",
        )
        if not dest:
            return
        try:
            new_meta, orig_meta = vault.copy_file(path, dest, password=pw)
            QMessageBox.information(
                self, "Kopyalandi ✓",
                f"Yeni kopya: {dest}\nYeni canary: {new_meta['canary_id'][:12]}\n"
                f"Kalanan kopyalama hakki: {remaining} → "
                f"{'Sinirsiz' if bypass else orig_meta.get('copy_limit', 0)}",
            )
        except vault.VaultError as e:
            QMessageBox.critical(self, "🚫 KOPYALAMA ENGELLENDI", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Hata", str(e))

    def ops_move(self):
        path, pw = self._ops_creds()
        if not path:
            return
        dest, _ = QFileDialog.getSaveFileName(
            self, "Dosyayi tası", os.path.basename(path), "Krypt (*.krypt)"
        )
        if not dest:
            return
        ans = QMessageBox.question(
            self, "Tasima tipi",
            "Dosya BASKA BIR CIHAZA mi tasinacak?\n\nEvet → tasima hakki dusurulur, cihaz kilidi kaldirilir\nHayir → ayni cihazda sadece yer degistirir",
            QMessageBox.Yes | QMessageBox.No,
        )
        try:
            meta = vault.move_file(path, dest, other_device=(ans == QMessageBox.Yes), password=pw)
            QMessageBox.information(self, "Tasindi ✓", f"Yeni konum: {dest}\nKalan tasima hakki: {meta.get('move_limit', 0)}")
        except vault.VaultError as e:
            QMessageBox.critical(self, "🚫 TASIMA ENGELLENDI", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Hata", str(e))

    def ops_info(self):
        path, pw = self._ops_creds()
        if not path:
            return
        try:
            header, meta, pw_key, enc_data, enc_meta, bypass, fid = vault.load_for_operation(path, password=pw)
        except Exception as e:
            QMessageBox.critical(self, "Hata", str(e))
            return
        st = statemod.get(fid)
        rows = [
            ("Algoritma", ce.algo_name(header["algo_id"])),
            ("File ID", fid[:16] + "..."),
            ("Canary ID", meta.get("canary_id", "?")),
            ("Olusturma", meta.get("created", "?")),
            ("Kopyalama hakki", "Sinirsiz (master)" if bypass else str(meta.get("copy_limit", 0))),
            ("Tasima hakki", "Sinirsiz (master)" if bypass else str(meta.get("move_limit", 0))),
            ("Goruntuleme hakki", str(meta.get("view_limit", -1))),
            ("Acilis sayisi", str(st.get("opens", 0))),
            ("Tamper sayaci", str(st.get("tamper", 0))),
            ("Cihaz kilidi", "Var" if meta.get("device_lock") else "Yok"),
            ("USB dongle", "Zorunlu" if meta.get("usb_dongle_hash") else "Yok"),
            ("Honeytoken", meta.get("campaign") if meta.get("honeytoken") else "Yok"),
            ("OCR modu", meta.get("ocr_mode", "yok")),
            ("Screenshot", meta.get("screenshot_mode", "serbest")),
            ("Harici acilis", "Izinli" if meta.get("allow_external") else "ENGELLI"),
            ("Kaydetme", "Izinli" if meta.get("allow_save") else "ENGELLI"),
            ("Burn after read", "Acik" if meta.get("burn_after_read") else "Kapali"),
        ]
        dlg = QMessageBox(self)
        dlg.setWindowTitle("📊 Dosya Bilgisi")
        dlg.setText("\n".join(f"<b>{k}:</b> {v}" for k, v in rows))
        verify = dlg.addButton("Filigrani Dogrula", QMessageBox.ActionRole)
        dlg.addButton(QMessageBox.Ok)
        dlg.exec()
        if dlg.clickedButton() is verify:
            found = None
            if (meta.get("orig_name") or "").lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".webp")):
                data_key = ce.derive_file_key(bytes.fromhex(meta["file_secret"]) if len(meta.get("file_secret", "")) % 8 else _b64dec(meta), header["file_id"])
                try:
                    data = ce.decrypt(data_key, enc_data, header["algo_id"])
                    found = wm.lsb_extract(data)
                except Exception:
                    found = None
            QMessageBox.information(self, "Filigran", f"Gomulu imza: {found or 'bulunamadi'}")

    def _b64dec(self, meta):
        import base64

        try:
            return base64.b64decode(meta.get("file_secret", ""))
        except Exception:
            return b""

    def ops_edit(self):
        path, pw = self._ops_creds()
        if not path:
            return
        master, ok = QInputDialog.getText(self, "Master sifre", "Master sifresi veya kurtarma kodu:", QLineEdit.Password)
        if not ok or not master:
            return
        dlg = EditDialog(self)
        if not dlg.exec():
            return
        try:
            vault.edit_metadata(path, dlg.updates(), master=master)
            QMessageBox.information(self, "Kaydedildi ✓", "Metadata kalici olarak guncellendi.")
        except Exception as e:
            QMessageBox.critical(self, "Hata", str(e))

    def ops_destroy(self):
        path, _ = self._ops_creds()
        if not path:
            return
        ans = QMessageBox.warning(
            self, "Dosyayi Imha Et",
            "Dosya 3 gecisli rastgele veriyle UZERINE YAZILARAK silinecek.\nBu islem geri alinamaz. Emin misiniz?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if ans == QMessageBox.Yes:
            vault.self_destruct(path)
            QMessageBox.information(self, "Imha edildi", "Dosya guvenli bicimde yok edildi.")

    def _page_master(self):
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(28, 26, 28, 24)
        v.setSpacing(14)
        v.addWidget(self._header("🔑 Master Mod", "Master sifre veya kurtarma kodu ile: tum limitler sinirsiz, cihaz kilidi bypass, metadata duzenlenebilir."))
        box, bv = self._card("MASTER GIRISI")
        form = QFormLayout()
        form.setSpacing(12)
        self.master_path = QLineEdit()
        self.master_path.setPlaceholderText("C:\\...\\dosya.krypt")
        pick = QPushButton("Sec...")
        pick.clicked.connect(self._pick_master)
        prow = QHBoxLayout()
        prow.addWidget(self.master_path, 1)
        prow.addWidget(pick)
        self.master_pw = QLineEdit()
        self.master_pw.setEchoMode(QLineEdit.Password)
        self.master_pw.setPlaceholderText("Master sifre VEYA kurtarma kodu")
        form.addRow("Dosya:", prow)
        form.addRow("Gizli anahtar:", self.master_pw)
        bv.addLayout(form)
        row = QHBoxLayout()
        b = QPushButton("🔓 Master Modunu Baslat")
        b.setStyleSheet(
            "background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #6d5cff,stop:1 #4a3ddb);"
            "color:white;border:none;border-radius:9px;padding:11px 24px;font-weight:700;"
        )
        b.clicked.connect(self.do_master)
        row.addWidget(b)
        row.addStretch(1)
        bv.addLayout(row)
        v.addWidget(box)
        v.addStretch(1)
        return page

    def _pick_master(self):
        path, _ = QFileDialog.getOpenFileName(self, "Krypt dosyasi sec", "", "Krypt (*.krypt);;Tum dosyalar (*)")
        if path:
            self.master_path.setText(path)

    def do_master(self):
        path = self.master_path.text().strip()
        secret = self.master_pw.text()
        if not path or not os.path.isfile(path) or not secret:
            QMessageBox.warning(self, "Eksik", "Dosya ve master sifresi gerekli.")
            return
        try:
            header, meta, pw_key, enc_data, enc_meta, bypass, fid = vault.load_for_operation(
                path, master=secret
            )
        except Exception:
            try:
                header, meta, pw_key, enc_data, enc_meta, bypass, fid = vault.load_for_operation(
                    path, recovery=secret
                )
            except Exception as e:
                QMessageBox.critical(self, "Reddedildi", str(e))
                return
        data_key = cengine.derive_file_key(_b64dec(meta), header["file_id"])
        try:
            data = cengine.decrypt(data_key, enc_data, header["algo_id"])
        except Exception as e:
            QMessageBox.critical(self, "Hata", str(e))
            return
        QMessageBox.information(
            self, "♾ Master Mod Aktif",
            "Tum limitler bypass edildi:\n• Kopyalama/Tasima/Goruntuleme: Sinirsiz\n• Cihaz kilidi: Bypass\n• Degradation: Devre disi",
        )
        self.pw = PreviewWindow(path, data, meta, bypass=True, parent=self)
        self.pw.show()

    def _page_usb(self):
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(28, 26, 28, 24)
        v.setSpacing(14)
        v.addWidget(self._header("🔌 USB Anahtar (Dongle)", "USB bellege .kryptkey yazilir. Dosyayi yalnizca bu USB takiliyken acilir."))
        box, bv = self._card("SURUCULER")
        self.usb_list = QListWidget()
        self.usb_list.setMaximumHeight(180)
        bv.addWidget(self.usb_list)
        row = QHBoxLayout()
        refresh = QPushButton("Yenile")
        refresh.clicked.connect(self.refresh_usb)
        make = QPushButton("Anahtar Olustur")
        make.setStyleSheet(
            "background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #6d5cff,stop:1 #4a3ddb);"
            "color:white;border:none;border-radius:9px;padding:10px 20px;font-weight:700;"
        )
        make.clicked.connect(self.make_usb_key)
        row.addWidget(refresh)
        row.addWidget(make)
        row.addStretch(1)
        bv.addLayout(row)
        self.usb_hash_lbl = QLabel("Henuz anahtar uretilmedi.")
        self.usb_hash_lbl.setObjectName("muted")
        bv.addWidget(self.usb_hash_lbl)
        v.addWidget(box)
        v.addStretch(1)
        self.refresh_usb()

    def refresh_usb(self):
        self.usb_list.clear()
        if platform.system() == "Windows":
            for drive, dtype in devmod.list_drives():
                kind = {2: "Cikarilabilir", 3: "Sabit disk", 4: "Ag/Surucu", 5: "CD-ROM"}.get(dtype, "?")
                self.usb_list.addItem(f"{drive}  —  {kind}")
        else:
            self.usb_list.addItem("Linux: /media, /mnt altindaki suruculer")

    def make_usb_key(self):
        item = self.usb_list.currentItem()
        if not item:
            QMessageBox.warning(self, "Surucu sec", "Listeden bir surucu secin.")
            return
        drive = item.text().split("—")[0].strip()
        try:
            path, digest = usbmod.create_key_on_usb(drive)
            QApplication.clipboard().setText(digest)
            self.usb_hash_lbl.setText(f"Anahtar: {path}\nSHA-256: {digest}\n(hash panoya kopyalandi — dosya olustururken yapistirin)")
        except Exception as e:
            QMessageBox.critical(self, "Hata", str(e))

    def _page_about(self):
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(28, 26, 28, 24)
        v.addWidget(self._header("ℹ Hakkinda"))
        box, bv = self._card()
        text = QLabel(
            "<b style='color:white; font-size:16px;'>KRYPT v6</b><br><br>"
            "Dijital Haklar Yonetimi + Korumali Dosya Sistemi<br><br>"
            "• 11 guclu sifreleme algoritmasi (HKDF-SHA512 anahtar turetimi)<br>"
            "• PBKDF2-SHA256 · 100.000 iterasyon sifre korumasi<br>"
            "• 12 katmanli acilis kontrolu<br>"
            "• Izinsiz kopyalama/tasima engeli + tamper self-destruct<br>"
            "• Honeytoken, USB dongle, context check, time capsule, geofence<br>"
            "• Telegram / webhook alarmlari (6 olay)<br>"
            "• Guvenli onizleme: ekran goruntusu korumasi (WDA), OCR modlari, filigran<br><br>"
            "<i style='color:#8a93c4;'>\"Kirilmaz degil, kirmak icin aylar harcamayi gerektiren.\"</i>"
        )
        text.setWordWrap(True)
        text.setStyleSheet("color:#c3c9ee; font-size:13px; border:none;")
        bv.addWidget(text)
        v.addWidget(box)
        v.addStretch(1)
        return page


def _b64dec(meta):
    import base64

    try:
        return base64.b64decode(meta.get("file_secret", ""))
    except Exception:
        return b""


class EditDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("✏ Metadata Duzenle (Post-Modification)")
        self.resize(420, 420)
        v = QVBoxLayout(self)
        form = QFormLayout()
        self.copy_limit = QSpinBox()
        self.copy_limit.setRange(-1, 999)
        self.move_limit = QSpinBox()
        self.move_limit.setRange(-1, 999)
        self.view_limit = QSpinBox()
        self.view_limit.setRange(-1, 99999)
        self.view_limit.setSpecialValueText("Sinirsiz")
        self.screenshot_mode = QComboBox()
        self.screenshot_mode.addItems(["yasak", "serbest", "sinirli"])
        self.personal_wm = QLineEdit()
        self.allow_external = QCheckBox("Harici acmaya izin ver")
        self.allow_save = QCheckBox("Kaydetmeye izin ver")
        self.degradation = QCheckBox("Progressive degradation")
        form.addRow("Kopyalama hakki:", self.copy_limit)
        form.addRow("Tasima hakki:", self.move_limit)
        form.addRow("Goruntuleme hakki:", self.view_limit)
        form.addRow("Screenshot modu:", self.screenshot_mode)
        form.addRow("Filigran metni:", self.personal_wm)
        form.addRow("", self.allow_external)
        form.addRow("", self.allow_save)
        form.addRow("", self.degradation)
        v.addLayout(form)
        row = QHBoxLayout()
        ok = QPushButton("Kaydet")
        ok.setStyleSheet(
            "background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #6d5cff,stop:1 #4a3ddb);"
            "color:white;border:none;border-radius:9px;padding:10px 20px;font-weight:700;"
        )
        ok.clicked.connect(self.accept)
        cancel = QPushButton("Vazgec")
        cancel.clicked.connect(self.reject)
        row.addStretch(1)
        row.addWidget(cancel)
        row.addWidget(ok)
        v.addLayout(row)

    def updates(self):
        return {
            "copy_limit": self.copy_limit.value(),
            "move_limit": self.move_limit.value(),
            "view_limit": self.view_limit.value(),
            "screenshot_mode": self.screenshot_mode.currentText(),
            "personal_watermark": self.personal_wm.text().strip(),
            "allow_external": self.allow_external.isChecked(),
            "allow_save": self.allow_save.isChecked(),
            "degradation": self.degradation.isChecked(),
        }
