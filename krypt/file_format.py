import struct
import json

from . import crypto_engine as ce

MAGIC = b"KRYPTV6"
VERSION = 6
HEADER_FMT = ">7sBB16s16s2B"
HEADER_SIZE = struct.calcsize(HEADER_FMT)
LEN_FMT = ">I"
LEN_SIZE = struct.calcsize(LEN_FMT)

WRAP_PASSWORD = 1
WRAP_MASTER = 2
WRAP_RECOVERY = 3


class FormatError(Exception):
    pass


def build_header(algo_id, salt, file_id):
    return struct.pack(HEADER_FMT, MAGIC, VERSION, int(algo_id), salt, file_id, 0, 0)


def parse_header(blob):
    if len(blob) < HEADER_SIZE:
        raise FormatError("Dosya cok kucuk: gecerli bir .krypt dosyasi degil")
    magic, version, algo_id, salt, file_id, _r1, _r2 = struct.unpack(
        HEADER_FMT, blob[:HEADER_SIZE]
    )
    if magic != MAGIC:
        raise FormatError("Gecersiz dosya: KRYPT imzasi bulunamadi")
    if version != VERSION:
        raise FormatError(f"Desteklenmeyen surum: {version}")
    if algo_id not in ce.ALGORITHMS:
        raise FormatError(f"Desteklenmeyen algoritma: {algo_id}")
    return {
        "version": version,
        "algo_id": algo_id,
        "salt": salt,
        "file_id": file_id,
    }


def encrypt_metadata(key, meta, file_id):
    raw = json.dumps(meta, ensure_ascii=False).encode("utf-8")
    return ce.aead_encrypt(key, raw, aad=file_id)


def decrypt_metadata(key, blob, file_id):
    raw = ce.aead_decrypt(key, blob, aad=file_id)
    return json.loads(raw.decode("utf-8"))


def encode_wraps(wraps):
    out = b""
    for kind, blob in wraps:
        out += struct.pack(">BH", int(kind), len(blob)) + blob
    return out


def decode_wraps(blob):
    wraps = []
    offset = 0
    while offset < len(blob):
        kind, length = struct.unpack(">BH", blob[offset : offset + 3])
        offset += 3
        wraps.append((kind, blob[offset : offset + length]))
        offset += length
    return wraps


def write_file(path, algo_id, salt, file_id, enc_meta, wraps, enc_data):
    wrap_blob = encode_wraps(wraps)
    with open(path, "wb") as f:
        f.write(build_header(algo_id, salt, file_id))
        f.write(struct.pack(LEN_FMT, len(enc_meta)))
        f.write(enc_meta)
        f.write(struct.pack(LEN_FMT, len(wrap_blob)))
        f.write(wrap_blob)
        f.write(enc_data)


def read_file(path):
    with open(path, "rb") as f:
        blob = f.read()
    header = parse_header(blob)
    offset = HEADER_SIZE
    if len(blob) < offset + LEN_SIZE:
        raise FormatError("Bozuk dosya: metadata uzunlugu okunamadi")
    (meta_len,) = struct.unpack(LEN_FMT, blob[offset : offset + LEN_SIZE])
    offset += LEN_SIZE
    enc_meta = blob[offset : offset + meta_len]
    offset += meta_len
    if len(blob) < offset + LEN_SIZE:
        raise FormatError("Bozuk dosya: zarf uzunlugu okunamadi")
    (wrap_len,) = struct.unpack(LEN_FMT, blob[offset : offset + LEN_SIZE])
    offset += LEN_SIZE
    wraps = decode_wraps(blob[offset : offset + wrap_len])
    offset += wrap_len
    enc_data = blob[offset:]
    if len(enc_meta) != meta_len:
        raise FormatError("Bozuk dosya: metadata eksik")
    return header, enc_meta, wraps, enc_data
