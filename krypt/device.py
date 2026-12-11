import ctypes
import hashlib
import platform
import subprocess
import uuid


def device_id():
    parts = [platform.node(), str(uuid.getnode())]
    if platform.system() == "Windows":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Cryptography",
            ) as k:
                parts.append(winreg.QueryValueEx(k, "MachineGuid")[0])
        except Exception:
            pass
    raw = "|".join(parts).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:32]


def short_device_id():
    did = device_id()
    return f"{did[:4]}...{did[-4:]}"


def list_drives():
    drives = []
    if platform.system() == "Windows":
        bitmask = ctypes.windll.kernel32.GetLogicalDrives()
        for i, letter in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
            if bitmask & (1 << i):
                drive = f"{letter}:\\"
                dtype = ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(drive))
                drives.append((drive, dtype))
    else:
        drives = [("/media/", 4), ("/mnt/", 4), ("/run/media/", 4)]
    return drives


def removable_drives():
    return [d for d, t in list_drives() if t in (2, 4)]


def wifi_ssid():
    if platform.system() != "Windows":
        return None
    try:
        out = subprocess.run(
            ["netsh", "wlan", "show", "interfaces"],
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout
        for line in out.splitlines():
            if "SSID" in line and "BSSID" not in line and ":" in line:
                return line.split(":", 1)[1].strip()
    except Exception:
        pass
    return None


def timezone_name():
    if platform.system() == "Windows":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SYSTEM\CurrentControlSet\Control\TimeZoneInformation",
            ) as k:
                return winreg.QueryValueEx(k, "TimeZoneKeyName")[0]
        except Exception:
            pass
    import time

    return time.tzname[0] if time.tzname else ""


def system_language():
    import locale

    lang = locale.getdefaultlocale()[0]
    return (lang or "").split("_")[0].lower()
