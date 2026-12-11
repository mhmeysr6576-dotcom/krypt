import os
import hmac
import hashlib

from cryptography.hazmat.primitives.ciphers.aead import (
    AESGCM,
    AESCCM,
    ChaCha20Poly1305,
)
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

try:
    from cryptography.hazmat.decrepit.ciphers.algorithms import Camellia
    from cryptography.hazmat.decrepit.ciphers.modes import CFB
except ImportError:
    from cryptography.hazmat.primitives.ciphers.algorithms import Camellia
    from cryptography.hazmat.primitives.ciphers.modes import CFB as _CFB
    CFB = _CFB
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESOCB3

    AESOCB3(b"\x00" * 32)
    OCB_AVAILABLE = True
except Exception:
    AESOCB3 = None
    OCB_AVAILABLE = False

AEAD = "aead"
MAC = "mac"

ALGORITHMS = {
    1: ("AES-256-GCM", AEAD, "aesgcm", 32),
    2: ("AES-192-GCM", AEAD, "aesgcm", 24),
    3: ("AES-128-GCM", AEAD, "aesgcm", 16),
    4: ("AES-256-CCM", AEAD, "aesccm", 32),
    5: ("AES-256-OCB3", AEAD, "aesocb", 32),
    6: ("ChaCha20-Poly1305", AEAD, "chacha", 32),
    7: ("AES-256-CBC + HMAC-SHA256", MAC, "cbc", 32),
    8: ("AES-256-CTR + HMAC-SHA256", MAC, "ctr", 32),
    9: ("AES-128-CBC + HMAC-SHA256", MAC, "cbc", 16),
    10: ("Camellia-256-CBC + HMAC-SHA256", MAC, "camellia", 32),
    11: ("AES-256-CFB + HMAC-SHA256", MAC, "cfb", 32),
}

DEFAULT_ALGO = 1
PBKDF2_ITERATIONS = 100_000


def algo_name(algo_id):
    return ALGORITHMS.get(int(algo_id), ("Bilinmeyen",))[0]


def available_algo_ids():
    return [i for i in ALGORITHMS if i != 5 or OCB_AVAILABLE]


def _mac_key(key):
    return hashlib.sha256(key + b"KRYPT-v6-mac").digest()


def random_bytes(n):
    return os.urandom(n)


def derive_password_key(password, salt):
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=PBKDF2_ITERATIONS,
    )
    return kdf.derive(password.encode("utf-8"))


def derive_file_key(file_secret, file_id):
    hkdf = HKDF(
        algorithm=hashes.SHA512(),
        length=32,
        salt=file_id,
        info=b"KRYPT-v6-data-key",
    )
    return hkdf.derive(file_secret)


def aead_encrypt(key, plaintext, aad=None):
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, plaintext, aad)
    return nonce + ct


def aead_decrypt(key, blob, aad=None):
    nonce, ct = blob[:12], blob[12:]
    return AESGCM(key).decrypt(nonce, ct, aad)


def _encrypt_mac_mode(key, plaintext, impl):
    iv = os.urandom(16)
    algo = Camellia(key) if impl == "camellia" else algorithms.AES(key)
    if impl == "ctr":
        enc = Cipher(algo, modes.CTR(iv)).encryptor()
        ct = enc.update(plaintext) + enc.finalize()
    elif impl == "cfb":
        enc = Cipher(algo, CFB(iv)).encryptor()
        ct = enc.update(plaintext) + enc.finalize()
    else:
        padder = padding.PKCS7(128).padder()
        padded = padder.update(plaintext) + padder.finalize()
        enc = Cipher(algo, modes.CBC(iv)).encryptor()
        ct = enc.update(padded) + enc.finalize()
    tag = hmac.new(_mac_key(key), iv + ct, hashlib.sha256).digest()
    return iv + ct + tag


def _decrypt_mac_mode(key, blob, impl):
    iv, ct, tag = blob[:16], blob[16:-32], blob[-32:]
    expected = hmac.new(_mac_key(key), iv + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected):
        raise ValueError("HMAC dogrulamasi basarisiz")
    algo = Camellia(key) if impl == "camellia" else algorithms.AES(key)
    if impl == "ctr":
        mode = modes.CTR(iv)
    elif impl == "cfb":
        mode = CFB(iv)
    else:
        mode = modes.CBC(iv)
    dec = Cipher(algo, mode).decryptor()
    data = dec.update(ct) + dec.finalize()
    if impl in ("cbc", "camellia"):
        unpadder = padding.PKCS7(128).unpadder()
        data = unpadder.update(data) + unpadder.finalize()
    return data


def encrypt(key, plaintext, algo_id):
    algo_id = int(algo_id)
    name, kind, impl, key_len = ALGORITHMS[algo_id]
    if len(key) != key_len:
        hkdf = HKDF(algorithm=hashes.SHA512(), length=key_len, salt=b"KRYPT-algo", info=b"k")
        key = hkdf.derive(key)
    if kind == AEAD:
        nonce = os.urandom(12)
        if impl == "aesgcm":
            ct = AESGCM(key).encrypt(nonce, plaintext, None)
        elif impl == "aesccm":
            ct = AESCCM(key).encrypt(nonce, plaintext, None)
        elif impl == "aesocb":
            ct = AESOCB3(key).encrypt(nonce, plaintext, None)
        else:
            ct = ChaCha20Poly1305(key).encrypt(nonce, plaintext, None)
        return nonce + ct
    return _encrypt_mac_mode(key, plaintext, impl)


def decrypt(key, blob, algo_id):
    algo_id = int(algo_id)
    name, kind, impl, key_len = ALGORITHMS[algo_id]
    if len(key) != key_len:
        hkdf = HKDF(algorithm=hashes.SHA512(), length=key_len, salt=b"KRYPT-algo", info=b"k")
        key = hkdf.derive(key)
    if kind == AEAD:
        nonce, ct = blob[:12], blob[12:]
        if impl == "aesgcm":
            return AESGCM(key).decrypt(nonce, ct, None)
        if impl == "aesccm":
            return AESCCM(key).decrypt(nonce, ct, None)
        if impl == "aesocb":
            return AESOCB3(key).decrypt(nonce, ct, None)
        return ChaCha20Poly1305(key).decrypt(nonce, ct, None)
    return _decrypt_mac_mode(key, blob, impl)


def make_secret_hash(secret):
    salt = os.urandom(16)
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=60_000)
    digest = kdf.derive(secret.encode("utf-8"))
    return {"salt": salt.hex(), "hash": digest.hex()}


def verify_secret_hash(secret, record):
    if not record:
        return False
    salt = bytes.fromhex(record["salt"])
    expected = bytes.fromhex(record["hash"])
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=60_000)
    digest = kdf.derive(secret.encode("utf-8"))
    return hmac.compare_digest(digest, expected)
