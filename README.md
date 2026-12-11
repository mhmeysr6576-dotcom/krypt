# 🔐 KRYPT v6 — Dijital Haklar Yönetimi + Korumalı Dosya Sistemi

**Platform:** Windows 10/11 (Python 3.10+)
**Felsefe:** *"Dosya senin, kurallar senin, kontrol senin."*

Krypt, herhangi bir dosyayı (PDF, DOCX, resim, metin, JSON...) kendi şifreli
`.krypt` formatına dönüştürür; dosya **sadece kendi uygulamasıyla**, **sizin
belirlediğiniz katmanlı kurallarla** açılır. İzinsiz kopyalama ve taşıma
engellenir; kurcalama girişiminde dosya kendini imha eder.

---

## 🚀 Hızlı Başlangıç

```bat
python -m pip install -r requirements.txt
python main.py
```

**Derleme (tek exe):**
- `build.bat` — hızlı, orta koruma
- `build_hardened.bat` — PyArmor ile bytecode şifreleme (daha iyi koruma)

**Uzantı kaydı:** `register_ext.bat` (yönetici olarak) → `.krypt` çift tıklanır.

---

## 🔐 Kriptografik Çekirdek

- **11 algoritma:** AES-256/192/128-GCM, AES-256-CCM, AES-256-OCB3,
  ChaCha20-Poly1305, AES-256/128-CBC+HMAC-SHA256, AES-256-CTR+HMAC-SHA256,
  Camellia-256-CBC+HMAC-SHA256, AES-256-CFB+HMAC-SHA256
- **Anahtar türetimi:** HKDF-SHA512 — her dosya için benzersiz anahtar
  (iki kopya asla aynı anahtarla şifrelenmez)
- **Şifre koruması:** PBKDF2-SHA256, 100.000 iterasyon
- **Metadata:** AES-256-GCM ile şifreli; rastgele `meta_key` üç ayrı zarfla
  (dosya şifresi / master şifre / kurtarma kodu) korunur
- **Format:** 43 baytlık header (`KRYPTV6` magic + algo + salt + file_id)
  → şifreli metadata → anahtar zarfları → şifreli veri

## 🚫 İzinsiz Kopyalama / Taşıma Engeli (çekirdek odak)

- `copy_limit` ve `move_limit` metadata'da şifreli tutulur, dışarıdan oynanamaz
- Kopyalama: limit 0 ise **reddedilir** + Telegram alarmı; aksi halde limit
  düşer, kopya **yeni file_id + canary_id + yeni veri anahtarı** alır
- Kopya mirası: `sıfır / orijinal / kalan` — kopyanın taşıma hakkı kontrol edilir
- Taşıma: farklı cihaza taşırken hak düşer, hak bittiyse **reddedilir**
- Tamper: anchor path/mtime izlenir, eşik aşılırsa dosya **3 geçişli rastgele
  veriyle imha edilir**
- Device lock: dosya tek cihaza kilitlenebilir

## 🔓 12 Katmanlı Açılış Zinciri

Format → metadata → master bypass → honeytoken → cihaz → USB dongle →
context (WiFi/saat dilimi/dil/saat) → time capsule (NTP) → geofence →
tanık şifresi → kurtarma kodu → görüntüleme hakkı

## 🎨 Arayüz

- Modern koyu tema (mor-koyu lacivert gradyanlar, kart tabanlı düzen, sidebar)
- **10 sekmeli oluşturma paneli** (Sınırlar → Gelişmiş)
- **Güvenli önizleme:** içerik resim olarak render edilir (seçilemez/kopyalanamaz),
  `SetWindowDisplayAffinity` ile ekran görüntüsü koruması (Win10 2004+),
  Spotlight ve kelime-kelime OCR modları, progressive degradation,
  görünür + görünmez (LSB / zero-width) filigran, live decoy, hidden mode
  (Ctrl+Shift+K), screenshot filigranı (1.5 sn)
- Master Mod: tüm limitler sınırsız, metadata sonradan düzenlenebilir

## 📦 Proje Yapısı

```
main.py                     giriş noktası
krypt/crypto_engine.py      11 algoritma, HKDF, PBKDF2
krypt/file_format.py        .krypt binary format + zarflar
krypt/vault.py              oluşturma/açma/kopyalama/taşıma/duzenle/imha
krypt/guards (vault içinde) 12 katmanlı kontrol zinciri
krypt/device.py             cihaz kimliği, sürücüler, WiFi/TZ/dil
krypt/state.py              tamper/açılış sayaçları (APPDATA)
krypt/notify.py             Telegram + webhook alarmları
krypt/watermark.py          LSB steganografi + zero-width
krypt/usb.py                USB dongle (.kryptkey) üretimi
krypt/ui/                   tema, ana pencere, sihirbaz, güvenli önizleme
tests/test_core.py          çekirdek testler (python tests/test_core.py)
```

## ⚠️ Bilinen Sınırlamalar

| Özellik | Sınır |
| --- | --- |
| Ekran görüntüsü | Fiziksel kamera aşar |
| OCR koruma | OCR + screenshot aşar (yavaşlatır) |
| Anti-over-shoulder | OpenCV 4.x gerekir (yüklü değilse sessizce atlanır) |
| USB dongle | USB kopyalanabilir; hash eşleşmezse çalışmaz |
| Context | WiFi spoof ile atlatılabilir |
| Honeytoken | İnternet + Telegram gerekir |

*Not: anti-over-shoulder, davranış biyometrisi ve flicker isteğe bağlıdır;
OpenCV kurulu değilse uygulama diğer korumalarla normal çalışır.*
