import json
import os
import sys


def state_dir():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
        return os.path.join(base, "KryptV6")
    return os.path.expanduser("~/.kryptv6")


def state_path():
    return os.path.join(state_dir(), "state.json")


def load():
    try:
        with open(state_path(), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save(data):
    os.makedirs(state_dir(), exist_ok=True)
    tmp = state_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, state_path())


def get(file_id):
    return load().get(file_id, {})


def update(file_id, **kwargs):
    data = load()
    entry = data.get(file_id, {})
    entry.update(kwargs)
    data[file_id] = entry
    save(data)


def remove(file_id):
    data = load()
    data.pop(file_id, None)
    save(data)
