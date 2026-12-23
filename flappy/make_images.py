"""Draws the bird and pipes for FLAPPY and writes images/*.8xv2.

usage: python3 flappy/make_images.py
"""
import pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from evo_image import build, parse, rgb565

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
    out = HERE / "images"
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
    main()
