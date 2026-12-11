import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from krypt import vault
from krypt import crypto_engine as ce
from krypt import state as statemod

TMP = tempfile.mkdtemp()
PASS = "sifre123"
DATA = "Merhaba KRYPT v6 — Türkçe karakter testi ğüşıöç. " * 200

opts = {
    "orig_name": "test.txt",
    "copy_limit": 2,
    "move_limit": 1,
    "view_limit": 5,
    "copy_inherit": "kalan",
    "algo_id": 1,
    "degradation": True,
    "watermark_visible": True,
    "personal_watermark": "GIZLI — Test",
    "post_mod": True,
}

src = os.path.join(TMP, "test.krypt")
meta = vault.create_file(src, DATA.encode(), opts, PASS, master_password="master123", recovery_code=vault.generate_recovery_code())
print("create ok:", os.path.getsize(src), "bytes")

from krypt import file_format as ffmod
hdr, enc_meta, wraps, enc_data = ffmod.read_file(src)
assert hdr["algo_id"] == 1

data, m, bypass, tampered, count = vault.open_file(src, password=PASS)
assert data.decode() == DATA, "roundtrip fail"
print("open ok")

try:
    vault.open_file(src, password="yanlis")
    assert False, "wrong password accepted"
except vault.VaultError:
    print("wrong password rejected ok")

cp1 = os.path.join(TMP, "kopya1.krypt")
new_meta, orig = vault.copy_file(src, cp1, password=PASS)
assert orig["copy_limit"] == 1, orig["copy_limit"]
assert new_meta["parent_id"] == meta["file_id"]
print("copy ok, orig limit:", orig["copy_limit"])

cp2 = os.path.join(TMP, "kopya2.krypt")
_, orig2 = vault.copy_file(src, cp2, password=PASS)
assert orig2["copy_limit"] == 0
print("copy 2 ok, limit 0")

cp3 = os.path.join(TMP, "kopya3.krypt")
try:
    vault.copy_file(src, cp3, password=PASS)
    assert False, "copy beyond limit accepted"
except vault.VaultError as e:
    print("copy blocked ok:", str(e)[:60])

data2, m2, b2, _, _ = vault.open_file(cp1, password=PASS)
assert data2.decode() == DATA
print("copy opens ok")

mv = os.path.join(TMP, "tasindi.krypt")
mmeta = vault.move_file(cp1, mv, other_device=True, password=PASS)
assert mmeta["move_limit"] == 0
print("move ok, remaining:", mmeta["move_limit"])

mv2 = os.path.join(TMP, "tasindi2.krypt")
try:
    vault.move_file(mv, mv2, other_device=True, password=PASS)
    assert False, "move beyond limit accepted"
except vault.VaultError:
    print("move blocked ok")

edited = vault.edit_metadata(src, {"copy_limit": 7}, master="master123")
assert edited["copy_limit"] == 7
print("edit with master ok")

data3, m3, bypass3, _, _ = vault.open_file(src, master="master123")
assert bypass3
print("master bypass ok")

rec_meta = vault.edit_metadata(src, {"view_limit": 3}, master=None, recovery=None) if False else None
_, m4, _, _, _ = vault.open_file(mv, master="master123")
print("master on moved file ok")

for aid in ce.available_algo_ids():
    blob = ce.encrypt(b"0" * 32, b"test-data" * 10, aid)
    assert ce.decrypt(b"0" * 32, blob, aid) == b"test-data" * 10, f"algo {aid} fail"
print("all", len(ce.available_algo_ids()), "algorithms roundtrip ok")

from krypt import watermark as wm
enc = wm.zero_width_encode("merhaba", "test-imza")
assert wm.zero_width_decode(enc) == "test-imza"
print("zero-width watermark ok")

tamper_path = os.path.join(TMP, "tamper.krypt")
topts = dict(opts)
topts["tamper_enabled"] = True
topts["tamper_threshold"] = 2
vault.create_file(tamper_path, b"t", topts, PASS)
os.utime(tamper_path, (time.time() + 5000, time.time() + 5000))
vault.open_file(tamper_path, password=PASS)
os.utime(tamper_path, (time.time() + 9999, time.time() + 9999))
try:
    vault.open_file(tamper_path, password=PASS)
    assert False, "tamper threshold not enforced"
except vault.DestroyedError:
    assert not os.path.exists(tamper_path)
    print("tamper self-destruct ok")

vault.self_destruct(cp2)
assert not os.path.exists(cp2)
print("manual destroy ok")

print("ALL CORE TESTS PASSED")
