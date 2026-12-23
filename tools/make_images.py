"""Builds the pictures the game draws on the calculator.

usage: python3 tools/make_images.py          writes images/*.8xv2 + preview
       python3 tools/make_images.py --check DIR
           re-encodes every .8xv2 found in DIR and compares it byte for byte

File layout (.8xv2 image variable): a CBOR map around "IM8C", then width,
height, palette (RGB565) and run-length coded pixels, then an XOR checksum.
"""
import pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
SKY = (120, 200, 232)          # must match SKY in FLAPPY.py
COLORS = {
    ".": SKY, "k": (88, 56, 64), "y": (255, 224, 96), "o": (248, 184, 72),
    "c": (255, 248, 208), "w": (255, 255, 255), "p": (255, 128, 152),
    "r": (255, 136, 48), "d": (224, 96, 40), "f": (255, 244, 176),
}
# The chick, 24 x 20. The dots are sky, so it looks round.
OPEN = """
.........k..k...........
..........kk............
..........yy............
........kkkkkkkk........
.....kkkyyyyyyyykkk.....
kkk.kyyyyyyyyyyyyyyk....
kffkkyyyykkyyyyyykkyk...
kfffykyykwkkyyyykwkkyk..
.kffykyykkkkyyyykkkkyk..
.kkkkyyykkwkyyyykkwkyok.
.kyyyyyyykkyyrryykkyyok.
.kyyyyyyyyyyrrrryyyyyok.
.kyyyypppyyyyddyyyypppk.
.kyyyypppyyyyyyyyyyppok.
..kyyyyyyyyycccccyyook..
..koyyyyyycccccccccook..
...koooyyccccccccccck...
....koooccccccccccck....
.....kkkcccccccckkk.....
........kkkkkkkk........
"""
HAPPY = """
.........k..k...........
..........kk............
..........yy............
........kkkkkkkk........
.....kkkyyyyyyyykkk.....
....kyyyyyyyyyyyyyyk....
...kyyyyyyyyyyyyyyyyk...
..kyyyyyyyyyyyyyyyyyyk..
..kyyyyyykkyyyyyykkyyk..
.kyyyyyykyykyyyykyykyok.
.kyyyyyyyyyyyrryyyyyyok.
.kykkkyyyyyyrrrryyyyyok.
.kkfyykppyyyyddyyyypppk.
.kfffykppyyyyyyyyyyppok.
.kffkkyyyyyycccccyyook..
.kkkyyyyyycccccccccook..
...koooyyccccccccccck...
....koooccccccccccck....
.....kkkcccccccckkk.....
........kkkkkkkk........
"""
CRASHED = """
.........k..k...........
..........kk............
..........yy............
........kkkkkkkk........
.....kkkyyyyyyyykkk.....
kkk.kyyyyyyyyyyyyyyk....
kffkkyyyyyyyyyyyyyyyk...
kfffykyykyyyyyyyyykyyk..
.kffykyyykyyyyyyykyyyk..
.kkkkyyyyykyyyyykyyyyok.
.kyyyyyyykyyyrryykyyyok.
.kyyyyyykyyyrrrryykyyok.
.kyyyypppyyyyddyyyypppk.
.kyyyypppyyyyyyyyyyppok.
..kyyyyyyyyycccccyyook..
..koyyyyyycccccccccook..
...koooyyccccccccccck...
....koooccccccccccck....
.....kkkcccccccckkk.....
........kkkkkkkk........
"""


def sprite(art):
    rows = [list(r) for r in art.split()]
    assert len(rows) == 20 and all(len(r) == 24 for r in rows), [len(r) for r in rows]
    return rows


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


# ---- pipes: these numbers must match FLAPPY.py ----
GY, PW, LH = 186, 30, 12
GAP = 86
TOPS = (12, 31, 50, 69, 88)    # where the gap starts, one picture each
PAD = 10                       # sky behind the pipe, wipes its own trail
EDGE = 15                      # left part only, for sliding in at the right
TRAIL = 12                     # sky above or below the bird, same idea
PIPE_COLORS = {
    " ": SKY, ".": SKY, "k": (136, 56, 96), "h": (255, 240, 248),
    "b": (255, 160, 200), "s": (240, 112, 168), "H": (255, 255, 255), "B": (255, 208, 228), "S": (248, 160, 200),
}
# Columns 5 to 22 are plain body, so a partly shown pipe looks right. EDGE
# must stop inside them and reach at least PAD columns past the start.
BODY_ROW = "..khh" + "b" * 18 + "ssss" + "k.."
LIP_ROW = "kBHHB" + "B" * 20 + "SSSS" + "k"
LINE_ROW = "k" * PW


def pipe(top, width):
    """The pair of pipes; ' ' is the gap and stays see-through."""
    lip = [LINE_ROW] + [LIP_ROW] * (LH - 2) + [LINE_ROW]
    rows = [BODY_ROW] * (top - LH) + lip
    rows += [" " * PW] * GAP
    rows += lip + [BODY_ROW] * (GY - top - GAP - LH)
    assert len(rows) == GY and all(len(r) == PW for r in rows)
    if width < PW:
        return [list(r[:width]) for r in rows]
    return [list(r + (" " if r[0] == " " else ".") * PAD) for r in rows]


def save(folder, name, rows, colors, see_through=False):
    flat = [c for r in rows for c in r]
    used = sorted(set(flat), key=flat.index)
    if see_through:                       # the clear color has to be number 0
        used.remove(" ")
        used.insert(0, " ")
    px = [used.index(c) for c in flat]
    blob = build(name, len(rows[0]), len(rows), [rgb565(colors[c]) for c in used], px, int(see_through))
    assert parse(blob)[3] == px
    (folder / (name + ".8xv2")).write_bytes(blob)
    print(name, "%dx%d" % (len(rows[0]), len(rows)), len(blob), "bytes")


def main():
    out = HERE.parent / "images"
    for f in out.glob("*.8xv2"):
        f.unlink()
    sky = [["."] * 24 for _ in range(TRAIL)]
    save(out, "BIRDFALL", sky + sprite(OPEN), COLORS)
    save(out, "BIRDRISE", sprite(HAPPY) + sky, COLORS)
    save(out, "BIRDKO", sprite(CRASHED), COLORS)
    for n, top in enumerate(TOPS):
        save(out, "PIPE%d" % n, pipe(top, PW), PIPE_COLORS, True)
        save(out, "EDGE%d" % n, pipe(top, EDGE), PIPE_COLORS, True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--check"]:
        check(sys.argv[2])
    else:
        main()
