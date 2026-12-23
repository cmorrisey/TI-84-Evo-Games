"""Reads and writes .8xv2 pictures for the TI-84 Evo. Used by every game here.

usage: python3 tools/evo_image.py DIR
           re-encodes every .8xv2 found in DIR and compares it byte for byte

File layout: a CBOR map around "IM8C", then width, height, palette (RGB565)
and run-length coded pixels, then an XOR checksum.
"""
import pathlib, sys


def head(major, n):
    if n < 24:
        return bytes([major << 5 | n])
    if n < 256:
        return bytes([major << 5 | 24, n])
    return bytes([major << 5 | 25]) + n.to_bytes(2, "big")


def text(s):
    return head(3, len(s)) + s.encode()


def le(*values):
    return b"".join(v.to_bytes(2, "little") for v in values)


def rgb565(c):
    return (c[0] >> 3) << 11 | (c[1] >> 2) << 5 | c[2] >> 3


def pack(px):
    """Runs of 2-128: 0x80 + n - 2, colour. Loose pixels: n - 1, colours."""
    out, loose, i = bytearray(), bytearray(), 0

    def spill():
        for a in range(0, len(loose), 128):
            part = loose[a:a + 128]
            out.append(len(part) - 1)
            out.extend(part)
        loose.clear()
    while i < len(px):
        n = 1
        while n < 128 and i + n < len(px) and px[i + n] == px[i]:
            n += 1
        if n > 1:
            spill()
            out.extend((0x80 + n - 2, px[i]))
        else:
            loose.append(px[i])
        i += n
    spill()
    return bytes(out)


def unpack(data, count):
    px, i = [], 0
    while len(px) < count:
        c = data[i]
        if c & 0x80:
            px += [data[i + 1]] * ((c & 0x7F) + 2)
            i += 2
        else:
            px += data[i + 1:i + 2 + c]
            i += 2 + c
    return px, i


def build(name, w, h, palette565, px, clear=0):
    codes = [0xE800 + ord(c) - 65 if c.isalpha() else 0xE401 + ord(c) - 48 for c in name]
    pic = b"IM8C" + le(2, w, h, clear, len(palette565)) + le(*palette565) + pack(px)
    data = le(len(pic)) + pic
    var = le(*codes, 0)
    body = (b"\xbf" + text("metaData") + b"\xbf" + text("type") + head(0, 8)
            + text("version") + head(0, 1) + text("flags") + head(0, 1)
            + text("name") + head(2, len(var)) + var + b"\xff"
            + text("version") + head(0, 1) + text("size") + head(0, len(data))
            + text("data") + head(2, len(data)) + data + b"\xff")
    n = len(body) - 3
    words = n // 2 - (1 if n % 2 and n > 1 else 0)
    x = 0
    for i in range(words):
        x ^= body[2 * i] | body[2 * i + 1] << 8
    return body + x.to_bytes(2, "big")


def parse(blob):
    i = blob.index(b"IM8C")
    ver, w, h, clear, n = (int.from_bytes(blob[i + 4 + 2 * k:i + 6 + 2 * k], "little") for k in range(5))
    p = i + 14
    pal = [int.from_bytes(blob[p + 2 * k:p + 2 * k + 2], "little") for k in range(n)]
    px, _ = unpack(blob[p + 2 * n:], w * h)
    return w, h, pal, px, clear


def check(folder):
    good = bad = 0
    for f in sorted(pathlib.Path(folder).rglob("*.8xv2")):
        blob = f.read_bytes()
        if b"IM8C" not in blob:
            continue
        w, h, pal, px, clear = parse(blob)
        if build(f.stem, w, h, pal, px, clear) == blob:
            good += 1
        else:
            bad += 1
            print("differs:", f)
    print("identical:", good, "different:", bad)


if __name__ == "__main__":
    check(sys.argv[1])
