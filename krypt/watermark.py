ZW_CHARS = ["\u200b", "\u200c", "\u200d", "\u2060"]


def zero_width_encode(text, payload):
    bits = "".join(format(b, "08b") for b in payload.encode("utf-8"))
    encoded = "".join(ZW_CHARS[int(bit)] for bit in bits)
    return text + encoded


def zero_width_decode(text):
    bits = "".join(str(ZW_CHARS.index(ch)) for ch in text if ch in ZW_CHARS)
    if not bits or len(bits) % 8:
        return None
    out = bytearray()
    for i in range(0, len(bits), 8):
        out.append(int(bits[i : i + 8], 2))
    try:
        return out.decode("utf-8")
    except Exception:
        return None


def lsb_embed(image_bytes, payload):
    try:
        import io
        from PIL import Image

        img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
        data = b"KWM1" + payload.encode("utf-8") + b"\x00"
        bits = "".join(format(b, "08b") for b in data)
        px = img.load()
        width, height = img.size
        idx = 0
        for y in range(height):
            for x in range(width):
                if idx >= len(bits):
                    break
                r, g, b, a = px[x, y]
                b = (b & 0xFE) | int(bits[idx])
                idx += 1
                px[x, y] = (r, g, b, a)
            if idx >= len(bits):
                break
        out = io.BytesIO()
        img.save(out, format="PNG")
        return out.getvalue()
    except Exception:
        return None


def lsb_extract(image_bytes):
    try:
        import io
        from PIL import Image

        img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
        px = img.load()
        width, height = img.size
        bits = []
        for y in range(height):
            for x in range(width):
                bits.append(px[x, y][2] & 1)
                if len(bits) >= 8 * 4096:
                    break
        data = bytearray()
        for i in range(0, len(bits) - 7, 8):
            data.append(int("".join(map(str, bits[i : i + 8])), 2))
            if data.endswith(b"\x00"):
                break
        if data.startswith(b"KWM1"):
            return data[4:].rstrip(b"\x00").decode("utf-8", "replace")
        return None
    except Exception:
        return None
