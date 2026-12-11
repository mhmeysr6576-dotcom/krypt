import json
import threading
import urllib.request
import urllib.parse


def _send_telegram(token, chat_id, text):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode()
    req = urllib.request.Request(url, data=payload)
    urllib.request.urlopen(req, timeout=6)


def _send_webhook(url, text):
    body = json.dumps({"content": text, "text": text, "message": text}).encode()
    req = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"}
    )
    urllib.request.urlopen(req, timeout=6)


def send_alert(meta, event, details):
    cfg = (meta or {}).get("notify") or {}
    events = (meta or {}).get("notify_events") or []
    if events and event not in events:
        return
    token = cfg.get("telegram_token")
    chat = cfg.get("telegram_chat")
    hook = cfg.get("webhook")
    if not (token and chat) and not hook:
        return
    icon = {
        "password": "\U0001F512",
        "tamper": "\U0001F6A8",
        "device": "\U0001F5A5",
        "honeytoken": "\U0001F36F",
        "usb": "\U0001F50C",
        "context": "\U0001F4E1",
    }.get(event, "\u26A0")
    text = f"{icon} KRYPT ALARMI [{event.upper()}]\n{details}"

    def worker():
        try:
            if token and chat:
                _send_telegram(token, chat, text)
            if hook:
                _send_webhook(hook, text)
        except Exception:
            pass

    threading.Thread(target=worker, daemon=True).start()
