import os

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QTabWidget, QWidget,
    QLabel, QLineEdit, QSpinBox, QComboBox, QCheckBox, QPushButton,
    QFileDialog, QMessageBox, QDateEdit, QFrame, QScrollArea, QApplication,
)
from PySide6.QtCore import QDate, Qt

from .. import crypto_engine as ce
from .. import vault, device as devmod


def _card_style():
    return "QFrame { background:#141936; border:1px solid #242c55; border-radius:14px; }"


class CreateWizard(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Yeni Krypt Dosyasi Olustur")
        self.resize(780, 660)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(12)

        header = QLabel("Yeni Krypt Dosyasi Olustur")
        header.setObjectName("pageHeader")
        root.addWidget(header)

        source_row = QHBoxLayout()
        self.source_edit = QLineEdit()
        self.source_edit.setPlaceholderText("Kaynak dosya (PDF, DOCX, resim, metin...)")
        pick = QPushButton("Dosya Sec...")
        pick.clicked.connect(self.pick_source)
        source_row.addWidget(self.source_edit, 1)
        source_row.addWidget(pick)
        root.addLayout(source_row)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)
        self.tabs.addTab(self._tab_limits(), "1 📁 Sinirlar")
        self.tabs.addTab(self._tab_security(), "2 🔐 Guvenlik")
        self.tabs.addTab(self._tab_preview(), "3 👁 Onizleme")
        self.tabs.addTab(self._tab_screen(), "4 📸 Ekran")
        self.tabs.addTab(self._tab_defense(), "5 🛡 Savunma")
        self.tabs.addTab(self._tab_privacy(), "6 🕵 Gizlilik")
        self.tabs.addTab(self._tab_time(), "7 ⏰ Zaman")
        self.tabs.addTab(self._tab_alerts(), "8 🔔 Uyarilar")
        self.tabs.addTab(self._tab_usb(), "9 🔌 USB / Yem")
        self.tabs.addTab(self._tab_advanced(), "10 ⚙ Gelismis")

        actions = QHBoxLayout()
        actions.addStretch(1)
        cancel = QPushButton("Vazgec")
        cancel.clicked.connect(self.reject)
        create = QPushButton("KRIPTOLA  🛡")
        create.setStyleSheet(
            "background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #6d5cff,stop:1 #4a3ddb);"
            "color:white;border:none;border-radius:9px;padding:10px 26px;font-weight:700;"
        )
        create.clicked.connect(self.create)
        actions.addWidget(cancel)
        actions.addWidget(create)
        root.addLayout(actions)

    def pick_source(self):
        path, _ = QFileDialog.getOpenFileName(self, "Kaynak dosya sec")
        if path:
            self.source_edit.setText(path)

    def _wrap(self, layout):
        page = QWidget()
        page.setLayout(layout)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidget(page)
        return scroll

    def _tab_limits(self):
        form = QFormLayout()
        form.setContentsMargins(16, 16, 16, 16)
        form.setSpacing(12)
        self.copy_limit = QSpinBox()
        self.copy_limit.setRange(0, 999)
        self.copy_limit.setValue(2)
        self.move_limit = QSpinBox()
        self.move_limit.setRange(0, 999)
        self.move_limit.setValue(3)
        self.view_limit = QSpinBox()
        self.view_limit.setRange(-1, 99999)
        self.view_limit.setValue(-1)
        self.view_limit.setSpecialValueText("Sinirsiz")
        self.copy_inherit = QComboBox()
        self.copy_inherit.addItems(["kalan", "orijinal", "sifir"])
        self.usb_dec = QCheckBox("Tasinabilir diske tasima limiti eksiltsin")
        self.open_confirm = QCheckBox("Her acilista izin sorulsun")
        self.device_lock = QCheckBox("Bu dosya sadece bu cihazda acilsin")
        form.addRow("Kopyalama hakki:", self.copy_limit)
        form.addRow("Tasima hakki:", self.move_limit)
        form.addRow("Goruntuleme hakki:", self.view_limit)
        form.addRow("Kopya mirasi (tasima):", self.copy_inherit)
        form.addRow("", self.usb_dec)
        form.addRow("", self.open_confirm)
        form.addRow("", self.device_lock)
        return self._wrap(form)

    def _tab_security(self):
        form = QFormLayout()
        form.setContentsMargins(16, 16, 16, 16)
        form.setSpacing(12)
        self.algo = QComboBox()
        for aid in ce.available_algo_ids():
            self.algo.addItem(f"{aid}. {ce.algo_name(aid)}", aid)
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText("En az 6 karakter")
        self.password2 = QLineEdit()
        self.password2.setEchoMode(QLineEdit.Password)
        self.master_pw = QLineEdit()
        self.master_pw.setEchoMode(QLineEdit.Password)
        self.master_pw.setPlaceholderText("Bos birakilabilir — tum limitleri bypass eder")
        self.post_mod = QCheckBox("Master sifre ile sonradan metadata duzenlenebilsin")
        self.witness_pw = QLineEdit()
        self.witness_pw.setEchoMode(QLineEdit.Password)
        self.witness_pw.setPlaceholderText("Bos birakilabilir — iki kisi birlikte girmeli")
        rec_row = QHBoxLayout()
        self.recovery = QLineEdit()
        self.recovery.setPlaceholderText("Bos birakilirsa otomatik uretilir")
        gen = QPushButton("Uret")
        gen.clicked.connect(self.gen_recovery)
        rec_row.addWidget(self.recovery, 1)
        rec_row.addWidget(gen)
        form.addRow("Algoritma:", self.algo)
        form.addRow("Dosya sifresi:", self.password)
        form.addRow("Sifre (tekrar):", self.password2)
        form.addRow("★ Master sifre:", self.master_pw)
        form.addRow("", self.post_mod)
        form.addRow("Tanik sifresi:", self.witness_pw)
        form.addRow("Kurtarma kodu:", rec_row)
        return self._wrap(form)

    def gen_recovery(self):
        self.recovery.setText(vault.generate_recovery_code())

    def _tab_preview(self):
        form = QFormLayout()
        form.setContentsMargins(16, 16, 16, 16)
        form.setSpacing(12)
        self.ocr_mode = QComboBox()
        self.ocr_mode.addItems(["yok", "spotlight", "kelime"])
        self.spot_radius = QSpinBox()
        self.spot_radius.setRange(20, 500)
        self.spot_radius.setValue(120)
        self.degradation = QCheckBox("Progressive degradation (her acilista kalite dusser)")
        form.addRow("OCR modu:", self.ocr_mode)
        form.addRow("Spotlight yaricapi:", self.spot_radius)
        form.addRow("", self.degradation)
        return self._wrap(form)

    def _tab_screen(self):
        form = QFormLayout()
        form.setContentsMargins(16, 16, 16, 16)
        form.setSpacing(12)
        self.screenshot_mode = QComboBox()
        self.screenshot_mode.addItems(["yasak", "serbest", "sinirli"])
        self.screenshot_limit = QSpinBox()
        self.screenshot_limit.setRange(0, 999)
        self.screenshot_limit.setValue(3)
        self.screenshot_wm = QCheckBox("Screenshot aninda gecici filigran goster")
        self.personal_wm = QLineEdit()
        self.personal_wm.setPlaceholderText("Orn: Gizli — Ahmet Yilmaz")
        self.wm_visible = QCheckBox("Onizlemede gorunur filigran")
        self.wm_invisible = QCheckBox("Gorunmez filigran (LSB / zero-width)")
        form.addRow("Screenshot modu:", self.screenshot_mode)
        form.addRow("Sinirli hak sayisi:", self.screenshot_limit)
        form.addRow("", self.screenshot_wm)
        form.addRow("Kisisel filigran metni:", self.personal_wm)
        form.addRow("", self.wm_visible)
        form.addRow("", self.wm_invisible)
        return self._wrap(form)

    def _tab_defense(self):
        form = QFormLayout()
        form.setContentsMargins(16, 16, 16, 16)
        form.setSpacing(12)
        self.tamper = QCheckBox("Tamper Self-Destruct (kurcalanirsa imha)")
        self.tamper_threshold = QSpinBox()
        self.tamper_threshold.setRange(1, 20)
        self.tamper_threshold.setValue(3)
        self.burn = QCheckBox("Burn After Reading (ilk okumadan sonra silinir)")
        self.allow_external = QCheckBox("Harici uygulamada acmaya izin ver")
        self.allow_external.setChecked(True)
        self.allow_save = QCheckBox("Diske kaydetmeye izin ver")
        self.allow_save.setChecked(True)
        form.addRow("", self.tamper)
        form.addRow("Imha esigi:", self.tamper_threshold)
        form.addRow("", self.burn)
        form.addRow("", self.allow_external)
        form.addRow("", self.allow_save)
        return self._wrap(form)

    def _tab_privacy(self):
        form = QFormLayout()
        form.setContentsMargins(16, 16, 16, 16)
        form.setSpacing(12)
        self.hidden_mode = QCheckBox("Hidden Mode (bos gorunur, Ctrl+Shift+K ile acilir)")
        self.decoy = QSpinBox()
        self.decoy.setRange(0, 60)
        self.decoy.setValue(0)
        self.decoy.setSpecialValueText("Kapali")
        form.addRow("", self.hidden_mode)
        form.addRow("Live Decoy (sn):", self.decoy)
        return self._wrap(form)

    def _tab_time(self):
        form = QFormLayout()
        form.setContentsMargins(16, 16, 16, 16)
        form.setSpacing(12)
        self.use_before = QCheckBox("Bu tarihten once acilamaz")
        self.time_before = QDateEdit(QDate.currentDate())
        self.time_before.setCalendarPopup(True)
        self.use_after = QCheckBox("Bu tarihten sonra acilamaz")
        self.time_after = QDateEdit(QDate.currentDate().addYears(1))
        self.time_after.setCalendarPopup(True)
        self.trusted_time = QCheckBox("Guvenilir zaman sunucusu kullan (NTP)")
        self.geofence = QLineEdit()
        self.geofence.setPlaceholderText("Izinli ulke kodlari, orn: TR, DE (bos = kapali)")
        form.addRow("", self.use_before)
        form.addRow("Baslangic:", self.time_before)
        form.addRow("", self.use_after)
        form.addRow("Bitis:", self.time_after)
        form.addRow("", self.trusted_time)
        form.addRow("Geofence:", self.geofence)
        return self._wrap(form)

    def _tab_alerts(self):
        form = QFormLayout()
        form.setContentsMargins(16, 16, 16, 16)
        form.setSpacing(12)
        self.tg_token = QLineEdit()
        self.tg_token.setPlaceholderText("Telegram bot token (bos = kapali)")
        self.tg_token.setEchoMode(QLineEdit.Password)
        self.tg_chat = QLineEdit()
        self.tg_chat.setPlaceholderText("Telegram chat ID")
        self.webhook = QLineEdit()
        self.webhook.setPlaceholderText("Webhook URL (bos = kapali)")
        self.notify_all = QCheckBox("Tum olaylarda bildirim gonder (6 olay)")
        self.notify_all.setChecked(True)
        form.addRow("Telegram token:", self.tg_token)
        form.addRow("Telegram chat:", self.tg_chat)
        form.addRow("Webhook URL:", self.webhook)
        form.addRow("", self.notify_all)
        return self._wrap(form)

    def _tab_usb(self):
        form = QFormLayout()
        form.setContentsMargins(16, 16, 16, 16)
        form.setSpacing(12)
        self.usb_required = QCheckBox("USB dongle zorunlu (dosya sadece USB takiliyken acilir)")
        hash_row = QHBoxLayout()
        self.usb_hash_edit = QLineEdit()
        self.usb_hash_edit.setPlaceholderText("USB anahtar hash'i (kopyala-yapistir)")
        paste = QPushButton("Panodan Yapistir")
        paste.clicked.connect(self.paste_usb_hash)
        hash_row.addWidget(self.usb_hash_edit, 1)
        hash_row.addWidget(paste)
        self.honeytoken = QCheckBox("Honeytoken (yem kopya — acilirsa alarm)")
        self.campaign = QLineEdit()
        self.campaign.setPlaceholderText("Kampanya / etiket, orn: Musteri-A")
        ctx_lbl = QLabel("Context Check (bos alanlar atlanir)")
        ctx_lbl.setStyleSheet("color:#8a93c4; font-size:12px;")
        self.ctx_ssid = QLineEdit()
        self.ctx_ssid.setPlaceholderText("WiFi SSID, orn: Ev-WiFi")
        self.ctx_tz = QLineEdit()
        self.ctx_tz.setPlaceholderText("Saat dilimi, orn: Turkey Standard Time")
        self.ctx_lang = QLineEdit()
        self.ctx_lang.setPlaceholderText("Dil kodu, orn: tr")
        hour_row = QHBoxLayout()
        h_lbl = QLabel("Saat araligi:")
        self.ctx_h1 = QSpinBox()
        self.ctx_h1.setRange(0, 23)
        self.ctx_h1.setValue(9)
        self.ctx_h2 = QSpinBox()
        self.ctx_h2.setRange(0, 24)
        self.ctx_h2.setValue(18)
        hour_row.addWidget(h_lbl)
        hour_row.addWidget(self.ctx_h1)
        hour_row.addWidget(QLabel("-"))
        hour_row.addWidget(self.ctx_h2)
        hour_row.addStretch(1)
        form.addRow("", self.usb_required)
        form.addRow("USB hash:", hash_row)
        form.addRow("", self.honeytoken)
        form.addRow("Kampanya:", self.campaign)
        form.addRow(ctx_lbl)
        form.addRow("WiFi SSID:", self.ctx_ssid)
        form.addRow("Saat dilimi:", self.ctx_tz)
        form.addRow("Dil:", self.ctx_lang)
        form.addRow(hour_row)
        return self._wrap(form)

    def paste_usb_hash(self):
        self.usb_hash_edit.setText(QApplication.clipboard().text().strip())

    def _tab_advanced(self):
        form = QFormLayout()
        form.setContentsMargins(16, 16, 16, 16)
        form.setSpacing(12)
        self.anti_shoulder = QSpinBox()
        self.anti_shoulder.setRange(0, 5)
        self.anti_shoulder.setValue(0)
        self.anti_shoulder.setSpecialValueText("Kapali")
        self.anti_shoulder.setSuffix(" yuz")
        self.flicker = QCheckBox("Anti-Camera Flicker (15-30 Hz yanip sonme)")
        self.biometrics = QCheckBox("Davranis biyometrisi (fare/tiklama profili)")
        form.addRow("Anti-Over-Shoulder:", self.anti_shoulder)
        form.addRow("", self.flicker)
        form.addRow("", self.biometrics)
        return self._wrap(form)

    def validate(self):
        src = self.source_edit.text().strip()
        if not src or not os.path.isfile(src):
            raise ValueError("Gecerli bir kaynak dosya secin.")
        pw = self.password.text()
        if len(pw) < 6:
            raise ValueError("Dosya sifresi en az 6 karakter olmali.")
        if pw != self.password2.text():
            raise ValueError("Sifreler uyusmuyor.")
        if self.usb_required.isChecked() and not self.usb_hash_edit.text().strip():
            raise ValueError("USB dongle zorunlu ise hash yapistirmalisiniz.")
        return src

    def collect_options(self, src):
        return {
            "orig_name": os.path.basename(src),
            "copy_limit": self.copy_limit.value(),
            "move_limit": self.move_limit.value(),
            "view_limit": self.view_limit.value(),
            "copy_inherit": self.copy_inherit.currentText(),
            "usb_decrements": self.usb_dec.isChecked(),
            "open_confirm": self.open_confirm.isChecked(),
            "device_lock": devmod.device_id() if self.device_lock.isChecked() else None,
            "algo_id": self.algo.currentData(),
            "post_mod": self.post_mod.isChecked(),
            "ocr_mode": self.ocr_mode.currentText(),
            "spotlight_radius": self.spot_radius.value(),
            "degradation": self.degradation.isChecked(),
            "screenshot_mode": self.screenshot_mode.currentText(),
            "screenshot_limit": self.screenshot_limit.value(),
            "screenshot_watermark": self.screenshot_wm.isChecked(),
            "personal_watermark": self.personal_wm.text().strip(),
            "watermark_visible": self.wm_visible.isChecked(),
            "watermark_invisible": self.wm_invisible.isChecked(),
            "tamper_enabled": self.tamper.isChecked(),
            "tamper_threshold": self.tamper_threshold.value(),
            "burn_after_read": self.burn.isChecked(),
            "allow_external": self.allow_external.isChecked(),
            "allow_save": self.allow_save.isChecked(),
            "hidden_mode": self.hidden_mode.isChecked(),
            "decoy_seconds": self.decoy.value(),
            "time_before": (
                self.time_before.date().toString("yyyy-MM-dd")
                if self.use_before.isChecked() else None
            ),
            "time_after": (
                self.time_after.date().toString("yyyy-MM-dd")
                if self.use_after.isChecked() else None
            ),
            "trusted_time": self.trusted_time.isChecked(),
            "geofence_countries": (
                [c for c in self.geofence.text().replace(" ", "").split(",") if c]
                if self.geofence.text().strip() else None
            ),
            "notify": {
                "telegram_token": self.tg_token.text().strip(),
                "telegram_chat": self.tg_chat.text().strip(),
                "webhook": self.webhook.text().strip(),
            },
            "notify_events": (
                ["password", "tamper", "device", "honeytoken", "usb", "context"]
                if self.notify_all.isChecked() else []
            ),
            "usb_dongle_hash": self.usb_hash_edit.text().strip() or None,
            "honeytoken": self.honeytoken.isChecked(),
            "campaign": self.campaign.text().strip(),
            "context": {
                "ssid": self.ctx_ssid.text().strip(),
                "tz": self.ctx_tz.text().strip(),
                "lang": self.ctx_lang.text().strip(),
                "hour_start": self.ctx_h1.value(),
                "hour_end": self.ctx_h2.value(),
            },
            "anti_shoulder": self.anti_shoulder.value(),
            "flicker": self.flicker.isChecked(),
            "biometrics": self.biometrics.isChecked(),
        }

    def create(self):
        try:
            src = self.validate()
        except ValueError as e:
            QMessageBox.warning(self, "Eksik bilgi", str(e))
            return
        opts = self.collect_options(src)
        default_name = os.path.splitext(os.path.basename(src))[0] + ".krypt"
        dest, _ = QFileDialog.getSaveFileName(
            self, "Krypt dosyasini kaydet", default_name, "Krypt Dosyasi (*.krypt)"
        )
        if not dest:
            return
        recovery = self.recovery.text().strip() or vault.generate_recovery_code()
        master = self.master_pw.text() or None
        witness = self.witness_pw.text() or None
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            with open(src, "rb") as f:
                data = f.read()
            meta = vault.create_file(
                dest, data, opts, self.password.text(),
                master_password=master, recovery_code=recovery,
                witness_password=witness,
            )
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Dosya olusturulamadi:\n{e}")
            return
        finally:
            QApplication.restoreOverrideCursor()
        info = (
            f"Dosya olusturuldu:\n{dest}\n\n"
            f"Algoritma: {ce.algo_name(meta['algo_id'])}\n"
            f"Kopyalama hakki: {meta['copy_limit']}\n"
            f"Tasima hakki: {meta['move_limit']}\n"
            f"Canary ID: {meta['canary_id'][:12]}\n"
        )
        if not self.recovery.text().strip():
            info += f"\nKurtarma kodu (bir yere kaydedin):\n{recovery}"
        QMessageBox.information(self, "Kriptola ✓", info)
        self.accept()
