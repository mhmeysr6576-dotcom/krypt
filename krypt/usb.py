import hashlib
import os
import secrets

KEY_FILE = ".kryptkey"


def create_key_on_usb(drive):
    key = secrets.token_bytes(32)
    path = os.path.join(drive, KEY_FILE)
    with open(path, "wb") as f:
        f.write(key)
    digest = hashlib.sha256(key).hexdigest()
    return path, digest


def read_key_hash(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()
