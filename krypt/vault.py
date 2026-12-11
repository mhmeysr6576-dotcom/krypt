import base64
import json
import os
import secrets

from . import crypto_engine as ce
from . import file_format as ff
from . import device as devmod
from . import state as statemod
from . import notify
from . import watermark as wm


class VaultError(Exception):
    pass


class DestroyedError(VaultError):
    pass


def _b64(b):
    return base64.b64encode(b).decode()


def _ub64(s):
    return base64.b64decode(s)


def now_iso():
    import datetime

    return datetime.datetime.now().isoformat(timespec="seconds")


def uuid_hex():
    import uuid

    return uuid.uuid4().hex


def default_meta():
    return {
        "version": 6,
        "created": now_iso(),
        "orig_name": "",
        "copy_limit": 3,
        "move_limit": 3,
        "view_limit": -1,
        "copy_inherit": "kalan",
        "usb_decrements": False,
        "open_confirm": False,
        "device_lock": None,
        "algo_id": ce.DEFAULT_ALGO,
        "password_hash": None,
        "master_hash": None,
        "recovery_hash": None,
        "witness_hash": None,
        "post_mod": False,
        "ocr_mode": "yok",
        "spotlight_radius": 120,
        "degradation": False,
        "screenshot_mode": "serbest",
        "screenshot_limit": 3,
        "screenshot_watermark": False,
        "personal_watermark": "",
        "watermark_visible": False,
        "watermark_invisible": False,
        "tamper_enabled": False,
        "tamper_threshold": 3,
        "burn_after_read": False,
        "allow_external": True,
        "allow_save": True,
        "hidden_mode": False,
        "decoy_seconds": 0,
        "time_before": None,
        "time_after": None,
        "trusted_time": False,
        "geofence_countries": None,
        "notify": {},
        "notify_events": [],
        "usb_dongle_hash": None,
        "context": {},
        "honeytoken": False,
        "campaign": "",
        "anti_shoulder": 0,
        "flicker": False,
        "biometrics": False,
    }


def apply_options(meta, opts):
    simple = [
        "orig_name", "copy_limit", "move_limit", "view_limit", "copy_inherit",
        "usb_decrements", "open_confirm", "device_lock", "post_mod",
        "ocr_mode", "spotlight_radius", "degradation", "screenshot_mode",
        "screenshot_limit", "screenshot_watermark", "personal_watermark",
        "watermark_visible", "watermark_invisible", "tamper_enabled",
        "tamper_threshold", "burn_after_read", "allow_external", "allow_save",
        "hidden_mode", "decoy_seconds", "time_before", "time_after",
        "trusted_time", "geofence_countries", "usb_dongle_hash", "honeytoken",
        "campaign", "anti_shoulder", "flicker", "biometrics",
    ]
    for key in simple:
        if key in opts:
            meta[key] = opts[key]
    for key in ("notify", "context", "notify_events"):
        if opts.get(key):
            meta[key] = opts[key]


def generate_recovery_code():
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(32))


def trusted_now():
    import struct
    import socket
    import datetime

    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        client.settimeout(3)
        client.sendto(b"\x1b" + 47 * b"\0", ("pool.ntp.org", 123))
        data, _ = client.recvfrom(48)
        seconds = struct.unpack(">I", data[40:44])[0] - 2208988800
        client.close()
        return datetime.datetime.utcfromtimestamp(seconds) + datetime.timedelta(hours=3)
    except Exception:
        return datetime.datetime.now()


def check_time_capsule(meta):
    before, after = meta.get("time_before"), meta.get("time_after")
    if not before and not after:
        return True
    now = trusted_now() if meta.get("trusted_time") else now_iso()
    if before and now < before:
        return False
    if after and now > after:
        return False
    return True


def check_geofence(meta):
    countries = meta.get("geofence_countries")
    if not countries:
        return True
    try:
        import urllib.request

        with urllib.request.urlopen("https://ipapi.co/json/", timeout=5) as resp:
            data = json.loads(resp.read().decode())
        return data.get("country_code", "").upper() in [
            c.strip().upper() for c in countries
        ]
    except Exception:
        return False


def check_context(meta):
    ctx = meta.get("context") or {}
    if not any(v for v in ctx.values() if v is not None):
        return True, ""
    problems = []
    if ctx.get("ssid"):
        current = devmod.wifi_ssid()
        if current != ctx["ssid"]:
            problems.append(f"WiFi ({current or 'yok'} != {ctx['ssid']})")
    if ctx.get("tz"):
        if devmod.timezone_name() != ctx["tz"]:
            problems.append(f"Saat dilimi ({devmod.timezone_name()})")
    if ctx.get("lang"):
        if devmod.system_language() != ctx["lang"]:
            problems.append(f"Dil ({devmod.system_language()})")
    if ctx.get("hour_start") is not None and ctx.get("hour_end") is not None:
        hour = int(now_iso()[11:13])
        if not (ctx["hour_start"] <= hour < ctx["hour_end"]):
            problems.append(f"Saat araligi ({hour}:00)")
    return (len(problems) == 0), ", ".join(problems)


def find_usb_key(meta):
    expected = meta.get("usb_dongle_hash")
    if not expected:
        return True
    import hashlib

    for drive in devmod.removable_drives():
        try:
            for entry in os.scandir(drive):
                if entry.name.lower().endswith(".kryptkey"):
                    with open(entry.path, "rb") as f:
                        digest = hashlib.sha256(f.read()).hexdigest()
                    if digest == expected:
                        return True
        except Exception:
            continue
    return False


def self_destruct(path):
    try:
        size = os.path.getsize(path)
        with open(path, "r+b") as f:
            for _ in range(3):
                f.seek(0)
                remaining = size
                while remaining > 0:
                    chunk = os.urandom(min(65536, remaining))
                    f.write(chunk)
                    remaining -= len(chunk)
                f.flush()
                os.fsync(f.fileno())
    except Exception:
        pass
    try:
        os.remove(path)
    except Exception:
        pass


def run_tamper_check(path, meta, fid, bypass):
    st = statemod.get(fid)
    anchor_path = st.get("anchor_path")
    anchor_mtime = st.get("anchor_mtime")
    mtime = os.path.getmtime(path)
    touched = False
    if anchor_path and os.path.normcase(anchor_path) != os.path.normcase(path):
        touched = True
    if anchor_mtime is not None and abs(mtime - anchor_mtime) > 1.0:
        touched = True
    if not touched:
        return False, st.get("tamper", 0)
    count = st.get("tamper", 0) + 1
    statemod.update(fid, tamper=count)
    if (
        meta.get("tamper_enabled")
        and not bypass
        and count >= meta.get("tamper_threshold", 3)
    ):
        self_destruct(path)
        statemod.remove(fid)
        notify.send_alert(meta, "tamper", f"Tamper esigi asildi, dosya imha edildi: {path}")
        raise DestroyedError("Kurcalama esigi asildi. Dosya guvenli bicimde IMHA EDILDI.")
    return True, count


def run_guard_chain(path, meta, fid, bypass, state):
    if not bypass and meta.get("device_lock"):
        if meta["device_lock"] != devmod.device_id():
            notify.send_alert(meta, "device", "Yanlis cihazdan acilma denemesi")
            raise VaultError("Bu dosya baska bir cihaza kilitli. Bu cihazda acilamaz.")
    if not bypass and meta.get("usb_dongle_hash"):
        if not find_usb_key(meta):
            notify.send_alert(meta, "usb", "USB dongle bulunamadi")
            raise VaultError(
                "USB dongle takili degil. Dosyayi acmak icin dogru USB anahtari takin."
            )
    if not bypass:
        ok, problem = check_context(meta)
        if not ok:
            notify.send_alert(meta, "context", f"Baglam kontrolu basarisiz: {problem}")
            raise VaultError(f"Baglam kontrolu basarisiz: {problem}")
    if not bypass and (meta.get("time_before") or meta.get("time_after")):
        if not check_time_capsule(meta):
            raise VaultError("Zaman kilidi aktif. Bu dosya su anda acilamaz (Time Capsule).")
    if not bypass and meta.get("geofence_countries"):
        if not check_geofence(meta):
            raise VaultError("Cografi sinir disinda. Bu ulkeden acilamaz (Geofence).")
    if meta.get("honeytoken"):
        notify.send_alert(
            meta,
            "honeytoken",
            f"Yem kopya acildi! Canary: {meta.get('canary_id', '?')[:12]} "
            f"Cihaz: {devmod.short_device_id()} Zaman: {now_iso()}",
        )


def _unwrap(wraps, kind, secret, salt):
    derived = ce.derive_password_key(secret, salt)
    for k, blob in wraps:
        if k == kind:
            try:
                return ce.aead_decrypt(derived, blob)
            except Exception:
                return None
    return None


def load_for_operation(path, password=None, master=None, recovery=None):
    header, enc_meta, wraps, enc_data = ff.read_file(path)
    fid = header["file_id"].hex()
    salt = header["salt"]
    if recovery:
        meta_key = _unwrap(wraps, ff.WRAP_RECOVERY, recovery, salt)
        if meta_key is None:
            raise VaultError("Kurtarma kodu hatali.")
        try:
            meta = ff.decrypt_metadata(meta_key, enc_meta, header["file_id"])
        except Exception:
            raise VaultError("Kurtarma kodu hatali.")
        if not ce.verify_secret_hash(recovery, meta.get("recovery_hash")):
            raise VaultError("Kurtarma kodu hatali.")
        bypass = True
    elif master:
        meta_key = _unwrap(wraps, ff.WRAP_MASTER, master, salt)
        if meta_key is None:
            raise VaultError("Master sifresi hatali.")
        try:
            meta = ff.decrypt_metadata(meta_key, enc_meta, header["file_id"])
        except Exception:
            raise VaultError("Master sifresi hatali.")
        if not ce.verify_secret_hash(master, meta.get("master_hash")):
            raise VaultError("Master sifresi hatali.")
        bypass = True
    else:
        if not password:
            raise VaultError("Dosya sifresi gerekli.")
        meta_key = _unwrap(wraps, ff.WRAP_PASSWORD, password, salt)
        if meta_key is None:
            raise VaultError("Dosya sifresi hatali.")
        try:
            meta = ff.decrypt_metadata(meta_key, enc_meta, header["file_id"])
        except Exception:
            raise VaultError("Dosya sifresi hatali.")
        if not ce.verify_secret_hash(password, meta.get("password_hash")):
            raise VaultError("Dosya sifresi hatali.")
        bypass = False
    return header, meta, meta_key, wraps, enc_data, bypass, fid


def open_file(path, password=None, master=None, recovery=None, witness=None):
    header, meta, meta_key, wraps, enc_data, bypass, fid = load_for_operation(
        path, password, master, recovery
    )
    if meta.get("witness_hash"):
        if not witness or not ce.verify_secret_hash(witness, meta["witness_hash"]):
            raise VaultError(
                "Tanik sifresi gerekli veya hatali. Iki kisi birlikte ayni sifreyi girmeli."
            )
    st = statemod.get(fid)
    tampered, count = run_tamper_check(path, meta, fid, bypass)
    run_guard_chain(path, meta, fid, bypass, st)
    view_limit = meta.get("view_limit", -1)
    opens = st.get("opens", 0)
    if not bypass and view_limit >= 0 and opens >= view_limit:
        raise VaultError(
            f"Goruntuleme hakki doldu ({view_limit} kez). Bu dosya artik acilamaz."
        )
    data_key = ce.derive_file_key(_ub64(meta["file_secret"]), header["file_id"])
    data = ce.decrypt(data_key, enc_data, header["algo_id"])
    statemod.update(
        fid,
        opens=opens + 1,
        anchor_path=os.path.abspath(path),
        anchor_mtime=os.path.getmtime(path),
    )
    return data, meta, bypass, tampered, count


def _write_with_meta(path, header, meta, meta_key, wraps, enc_data):
    enc_meta = ff.encrypt_metadata(meta_key, meta, header["file_id"])
    ff.write_file(
        path, header["algo_id"], header["salt"], header["file_id"],
        enc_meta, wraps, enc_data,
    )


def create_file(
    path,
    data,
    opts,
    password,
    master_password=None,
    recovery_code=None,
    witness_password=None,
):
    salt = os.urandom(16)
    file_id = os.urandom(16)
    file_secret = os.urandom(32)
    meta_key = os.urandom(32)
    meta = default_meta()
    meta["file_id"] = file_id.hex()
    meta["canary_id"] = uuid_hex()
    meta["file_secret"] = _b64(file_secret)
    apply_options(meta, opts)
    meta["algo_id"] = int(opts.get("algo_id", ce.DEFAULT_ALGO))
    meta["password_hash"] = ce.make_secret_hash(password)
    if master_password:
        meta["master_hash"] = ce.make_secret_hash(master_password)
    if recovery_code:
        meta["recovery_hash"] = ce.make_secret_hash(recovery_code)
    if witness_password:
        meta["witness_hash"] = ce.make_secret_hash(witness_password)
    wraps = [(ff.WRAP_PASSWORD, ce.aead_encrypt(ce.derive_password_key(password, salt), meta_key))]
    if master_password:
        wraps.append((ff.WRAP_MASTER, ce.aead_encrypt(ce.derive_password_key(master_password, salt), meta_key)))
    if recovery_code:
        wraps.append((ff.WRAP_RECOVERY, ce.aead_encrypt(ce.derive_password_key(recovery_code, salt), meta_key)))
    data_key = ce.derive_file_key(file_secret, file_id)
    enc_data = ce.encrypt(data_key, data, meta["algo_id"])
    enc_meta = ff.encrypt_metadata(meta_key, meta, file_id)
    ff.write_file(path, meta["algo_id"], salt, file_id, enc_meta, wraps, enc_data)
    statemod.update(
        file_id.hex(),
        opens=0,
        tamper=0,
        anchor_path=os.path.abspath(path),
        anchor_mtime=os.path.getmtime(path),
    )
    return meta


def copy_file(path, dest_path, password=None, master=None, recovery=None):
    header, meta, meta_key, wraps, enc_data, bypass, fid = load_for_operation(
        path, password, master, recovery
    )
    if not bypass and meta.get("copy_limit", 0) == 0:
        notify.send_alert(meta, "tamper", "Izinsiz kopyalama denemesi engellendi")
        raise VaultError(
            "KOPYALAMA REDDEDILDI: Bu dosyanin kopyalama hakki yok (limit: 0)."
        )
    data_key = ce.derive_file_key(_ub64(meta["file_secret"]), header["file_id"])
    data = ce.decrypt(data_key, enc_data, header["algo_id"])

    new_file_id = os.urandom(16)
    new_secret = os.urandom(32)
    new_meta = dict(meta)
    new_meta["file_id"] = new_file_id.hex()
    new_meta["canary_id"] = uuid_hex()
    new_meta["parent_id"] = fid
    new_meta["created"] = now_iso()
    new_meta["file_secret"] = _b64(new_secret)
    inherit = meta.get("copy_inherit", "kalan")
    if inherit == "sifir":
        new_meta["move_limit"] = 0
        new_meta["copy_limit"] = 0
    else:
        new_meta["move_limit"] = meta.get("move_limit", 0)
        new_meta["copy_limit"] = meta.get("copy_limit", 0)

    statemod.update(
        new_file_id.hex(), opens=0, tamper=0, anchor_path=os.path.abspath(dest_path), anchor_mtime=0
    )
    new_data_key = ce.derive_file_key(new_secret, new_file_id)
    new_enc_data = ce.encrypt(new_data_key, data, header["algo_id"])
    new_header = dict(header)
    new_header["file_id"] = new_file_id
    new_enc_meta = ff.encrypt_metadata(meta_key, new_meta, new_file_id)
    ff.write_file(
        dest_path, header["algo_id"], header["salt"], new_file_id,
        new_enc_meta, wraps, new_enc_data,
    )

    if not bypass:
        meta["copy_limit"] = meta.get("copy_limit", 0) - 1
        _write_with_meta(path, header, meta, meta_key, wraps, enc_data)
        statemod.update(fid, anchor_mtime=os.path.getmtime(path))
    return new_meta, meta


def move_file(path, dest_path, other_device=False, password=None, master=None, recovery=None):
    header, meta, meta_key, wraps, enc_data, bypass, fid = load_for_operation(
        path, password, master, recovery
    )
    if other_device:
        if not bypass:
            if meta.get("move_limit", 0) == 0:
                notify.send_alert(meta, "tamper", "Izinsiz tasima denemesi engellendi")
                raise VaultError(
                    "TASIMA REDDEDILDI: Bu dosyanin tasima hakki kalmadi (limit: 0)."
                )
            meta["move_limit"] = meta.get("move_limit", 0) - 1
        meta["device_lock"] = None
    _write_with_meta(dest_path, header, meta, meta_key, wraps, enc_data)
    if os.path.abspath(dest_path) != os.path.abspath(path):
        try:
            os.remove(path)
        except Exception:
            pass
    statemod.update(
        fid,
        anchor_path=os.path.abspath(dest_path),
        anchor_mtime=os.path.getmtime(dest_path),
    )
    if other_device:
        statemod.update(fid, opens=0, tamper=0)
    return meta


def edit_metadata(path, updates, master=None, recovery=None):
    if not (master or recovery):
        raise VaultError("Duzenleme icin master sifresi veya kurtarma kodu gerekli.")
    header, meta, meta_key, wraps, enc_data, bypass, fid = load_for_operation(
        path, None, master, recovery
    )
    allowed = [
        "copy_limit", "move_limit", "view_limit", "screenshot_mode",
        "screenshot_limit", "allow_external", "allow_save", "open_confirm",
        "personal_watermark", "watermark_visible", "watermark_invisible",
        "ocr_mode", "spotlight_radius", "degradation", "burn_after_read",
        "tamper_threshold", "screenshot_watermark",
    ]
    for key, value in updates.items():
        if key in allowed:
            meta[key] = value
    _write_with_meta(path, header, meta, meta_key, wraps, enc_data)
    statemod.update(fid, anchor_mtime=os.path.getmtime(path))
    return meta


def embed_watermark_payload(data, meta):
    if not (meta.get("watermark_invisible") and meta.get("personal_watermark")):
        return data
    name = (meta.get("orig_name") or "").lower()
    if name.endswith((".png", ".jpg", ".jpeg", ".bmp", ".webp")):
        return wm.lsb_embed(data, meta["personal_watermark"]) or data
    if name.endswith(".txt"):
        return wm.zero_width_encode(
            data.decode("utf-8", "replace"), meta["personal_watermark"]
        ).encode("utf-8")
    return data


def save_external(path, data, meta, dest_path):
    if not meta.get("allow_save", True):
        raise VaultError(
            "KAYDETME ENGELLI: Bu dosyanin diske kaydedilmesine izin verilmiyor."
        )
    with open(dest_path, "wb") as f:
        f.write(embed_watermark_payload(data, meta))


def open_external(path, data, meta, fid):
    if not meta.get("allow_external", True):
        raise VaultError(
            "HARICI ACILIS ENGELLI: Bu dosya sadece Krypt icinde acilabilir."
        )
    mode = meta.get("screenshot_mode", "serbest")
    if mode == "yasak":
        raise VaultError("Ekran goruntusu korumasi yuzunden harici acilis engelli.")
    if mode == "sinirli":
        st = statemod.get(fid)
        used = st.get("external_opens", 0)
        if used >= meta.get("screenshot_limit", 3):
            raise VaultError("Sinirli harici acilis hakki doldu.")
        statemod.update(fid, external_opens=used + 1)
    import tempfile
    import subprocess
    import sys

    name = meta.get("orig_name") or "krypt_output.bin"
    ext = os.path.splitext(name)[1] or ".bin"
    fd, tmp = tempfile.mkstemp(suffix=ext)
    os.close(fd)
    with open(tmp, "wb") as f:
        f.write(embed_watermark_payload(data, meta))
    if sys.platform == "win32":
        os.startfile(tmp)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", tmp])
    else:
        subprocess.Popen(["xdg-open", tmp])
    return tmp
