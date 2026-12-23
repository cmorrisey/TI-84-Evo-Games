"""Draws the skater and obstacles for SKATE and writes images/*.8xv2.

usage: python3 skate/make_images.py [preview.png]      (needs Pillow)

Every number in CAPITALS here that also exists in SKATE.py must match it.
"""
import pathlib, sys
from PIL import Image, ImageDraw, ImageOps

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from evo_image import build, parse, rgb565
from backdrop import backdrop

WALL = (208, 204, 200)         # the plain wall everything moves in front of
SW, SH = 32, 36                # skater
TRAIL = 12                     # rows of wall above and below the skater
PAD = 9                        # columns of wall behind an obstacle
LEDGE_W, LEDGE_H, EDGE = 120, 18, 20
CLEAR = (255, 0, 255)          # stands for see-through

INK = (40, 32, 56)
SKIN = (248, 200, 160)
CAP = (232, 56, 56)
CAPD = (176, 32, 48)
HOOD = (255, 168, 40)
HOODD = (224, 120, 24)
JEAN = (56, 88, 176)
JEAND = (40, 56, 120)
SHOE = (255, 255, 255)
DECK = (136, 72, 40)
GRIP = (40, 32, 56)
UNDER = (72, 208, 168)         # bright underside, so flips are easy to see
WHEEL = (255, 232, 96)


def limb(d, pts, color, w=4):
    d.line(pts, fill=INK, width=w + 2, joint="curve")
    for x, y in (pts[0], pts[-1]):
        r = (w + 2) / 2 - .5
        d.ellipse([x - r, y - r, x + r, y + r], fill=INK)
    d.line(pts, fill=color, width=w, joint="curve")


def head(d, x, y, back=False, hurt=False):
    d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=INK)
    d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=SKIN)
    d.pieslice([x - 6, y - 6, x + 6, y + 6], 180, 360, fill=CAP)
    d.rectangle([x - 6, y - 1, x + 6, y], fill=CAPD)
    s = -1 if back else 1
    a, b = sorted((x + 4 * s, x + 10 * s))
    d.rectangle([a, y - 2, b, y + 1], fill=INK)
    d.rectangle([a + 1, y - 1, b - 1, y], fill=CAPD)
    if back:
        d.rectangle([x - 5, y + 1, x + 4, y + 3], fill=(96, 56, 40))
    elif hurt:
        for ex in (x, x + 4):
            d.line([ex - 1, y + 2, ex + 1, y + 4], fill=INK)
            d.line([ex - 1, y + 4, ex + 1, y + 2], fill=INK)
    else:
        d.rectangle([x, y + 2, x + 1, y + 4], fill=INK)
        d.rectangle([x + 4, y + 2, x + 5, y + 4], fill=INK)


def wheels(d, xs, y):
    for x in xs:
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=INK)
        d.point([(x, y), (x - 1, y), (x, y - 1), (x + 1, y), (x, y + 1)], fill=WHEEL)


def board(d, y=31):
    wheels(d, (8, 23), y + 2)
    d.line([(1, y - 2), (4, y), (27, y), (30, y - 2)], fill=INK, width=3)
    d.line([(5, y + 1), (26, y + 1)], fill=UNDER)


def tilted(d, a, b, wheel_side=1, color=UNDER):
    """A board from a to b, at any angle, wheels on one side of it."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = (dx * dx + dy * dy) ** .5
    nx, ny = -dy / n * wheel_side, dx / n * wheel_side
    for f in (.24, .76):
        wheels(d, (round(a[0] + dx * f + nx * 2.4),), round(a[1] + dy * f + ny * 2.4))
    d.line([a, b], fill=INK, width=4)
    d.line([(a[0] + dx * .1 + nx, a[1] + dy * .1 + ny), (b[0] - dx * .1 + nx, b[1] - dy * .1 + ny)], fill=color, width=1)


def sparks(d, spots):
    for x, y in spots:
        d.point((x, y), fill=(255, 176, 32))


def front_head(d, x, y):
    head(d, x, y)
    d.rectangle([x + 7, y - 2, x + 10, y + 1], fill=WALL)
    d.rectangle([x - 6, y - 2, x + 6, y + 1], fill=INK)
    d.rectangle([x - 5, y - 1, x + 5, y], fill=CAPD)
    d.rectangle([x - 5, y + 2, x + 5, y + 4], fill=SKIN)
    d.rectangle([x - 3, y + 2, x - 2, y + 4], fill=INK)
    d.rectangle([x + 2, y + 2, x + 3, y + 4], fill=INK)


def body(d, hip, neck, feet, hands):
    limb(d, [neck, hands[0]], HOODD, 3)
    for f in feet:
        knee = ((hip[0] + f[0]) // 2 + 3, (hip[1] + f[1]) // 2 - 1)
        limb(d, [hip, knee, f], JEAN if f is feet[1] else JEAND, 4)
        d.rectangle([f[0] - 2, f[1], f[0] + 4, f[1] + 2], fill=INK)
        d.rectangle([f[0] - 1, f[1], f[0] + 3, f[1] + 1], fill=SHOE)
    limb(d, [hip, neck], HOOD, 8)
    limb(d, [neck, hands[1]], HOOD, 3)
    d.ellipse([hands[1][0] - 1, hands[1][1] - 1, hands[1][0] + 2, hands[1][1] + 2], fill=SKIN)


def skater(pose):
    im = Image.new("RGB", (SW, SH), WALL)
    d = ImageDraw.Draw(im)
    if pose == "ROLL":
        board(d)
        body(d, (14, 21), (15, 16), ((8, 28), (20, 28)), ((7, 20), (24, 20)))
        head(d, 16, 8)
    elif pose == "GRIND":
        board(d)
        body(d, (15, 22), (14, 17), ((8, 28), (21, 28)), ((3, 13), (27, 14)))
        head(d, 15, 9)
        for x, y in ((1, 34), (3, 32), (4, 35), (0, 31), (13, 34), (15, 35)):
            d.point((x, y), fill=WHEEL)
    elif pose == "AIR":
        board(d)
        body(d, (14, 23), (15, 18), ((8, 27), (21, 27)), ((5, 14), (26, 15)))
        head(d, 16, 10)
    elif pose == "FLIP1":           # board on its edge, underside showing
        d.rounded_rectangle([1, 26, 30, 34], 3, fill=INK)
        d.rounded_rectangle([2, 27, 29, 33], 3, fill=UNDER)
        wheels(d, (8, 23), 30)
        body(d, (14, 18), (15, 15), ((9, 22), (20, 22)), ((4, 11), (27, 11)))
        head(d, 16, 7)
    elif pose == "FLIP2":           # upside down
        d.line([(1, 34), (4, 32), (27, 32), (30, 34)], fill=UNDER, width=3)
        d.line([(3, 34), (28, 34)], fill=INK)
        wheels(d, (8, 23), 29)
        body(d, (14, 17), (15, 15), ((8, 21), (21, 21)), ((3, 13), (28, 13)))
        head(d, 16, 7)
    elif pose == "SPIN":            # seen from behind, board end on
        wheels(d, (12, 20), 33)
        d.rectangle([10, 29, 22, 31], fill=INK)
        d.line([(12, 30), (20, 30)], fill=UNDER)
        body(d, (16, 22), (16, 17), ((12, 26), (17, 26)), ((25, 21), (6, 21)))
        head(d, 16, 9, back=True)
    elif pose == "GRAB":
        board(d)
        body(d, (13, 24), (16, 19), ((8, 27), (20, 27)), ((5, 11), (27, 28)))
        head(d, 18, 11)
    elif pose == "HEEL":            # rolled toward us, wood showing
        d.rounded_rectangle([1, 26, 30, 34], 3, fill=INK)
        d.rounded_rectangle([2, 27, 29, 33], 3, fill=DECK)
        d.line([(5, 30), (26, 30)], fill=(200, 120, 64))
        body(d, (14, 18), (15, 15), ((9, 22), (20, 22)), ((4, 11), (27, 11)))
        head(d, 16, 7)
    elif pose == "HOVER":           # flat, but feet off it
        board(d)
        body(d, (14, 18), (15, 15), ((7, 22), (22, 22)), ((3, 12), (28, 12)))
        head(d, 16, 7)
    elif pose == "SHOVE":           # swung round, end on
        wheels(d, (13, 19), 33)
        d.rounded_rectangle([10, 28, 22, 32], 2, fill=INK)
        d.line([(12, 30), (20, 30)], fill=UNDER)
        body(d, (14, 18), (15, 15), ((6, 22), (23, 22)), ((3, 12), (28, 12)))
        head(d, 16, 7)
    elif pose == "TRE1":            # corkscrewing: up to the right
        tilted(d, (5, 34), (27, 25), -1)
        body(d, (14, 17), (15, 14), ((7, 20), (21, 19)), ((3, 9), (28, 9)))
        head(d, 16, 7)
    elif pose == "TRE2":            # and down to the right
        tilted(d, (5, 25), (27, 33), 1, (200, 120, 64))
        body(d, (14, 17), (15, 14), ((7, 19), (21, 20)), ((3, 9), (28, 9)))
        head(d, 16, 7)
    elif pose == "AIRL":            # half way round, facing back
        return ImageOps.mirror(skater("AIR"))
    elif pose == "FRONT":           # facing us, board end on
        wheels(d, (12, 20), 33)
        d.rectangle([10, 29, 22, 31], fill=INK)
        d.line([(12, 30), (20, 30)], fill=UNDER)
        body(d, (16, 22), (16, 17), ((11, 26), (18, 26)), ((25, 21), (6, 21)))
        front_head(d, 16, 9)
    elif pose == "CHRIST":          # arms wide, legs straight, board in hand
        limb(d, [(15, 21), (14, 31)], JEAND, 4)
        limb(d, [(16, 21), (17, 31)], JEAN, 4)
        d.rectangle([11, 32, 20, 34], fill=INK)
        d.rectangle([12, 32, 19, 33], fill=SHOE)
        limb(d, [(16, 16), (3, 15)], HOOD, 3)
        limb(d, [(16, 16), (26, 15)], HOOD, 3)
        limb(d, [(16, 21), (16, 17)], HOOD, 8)
        d.ellipse([1, 14, 4, 17], fill=SKIN)
        tilted(d, (28, 3), (28, 28), 1)
        d.ellipse([25, 14, 28, 17], fill=SKIN)
        head(d, 15, 8)
    elif pose in ("MANUAL", "MANUALW"):       # back wheels only
        w = pose[-1] == "W"
        wheels(d, (8,), 33)
        wheels(d, (24,), 24 if w else 26)
        d.line([(3, 33), (29, 21 if w else 23)], fill=INK, width=4)
        d.line([(8, 32), (26, 24 if w else 26)], fill=UNDER)
        body(d, (12, 21), (11 if w else 12, 16), ((9, 27), (20, 22 if w else 23)),
             ((3, 7), (25, 9)) if w else ((3, 13), (26, 16)))
        head(d, 11 if w else 13, 8)
    elif pose in ("NOSE", "NOSEW"):           # front wheels only
        w = pose[-1] == "W"
        wheels(d, (24,), 33)
        wheels(d, (8,), 24 if w else 26)
        d.line([(2, 21 if w else 23), (28, 33)], fill=INK, width=4)
        d.line([(5, 24 if w else 26), (23, 32)], fill=UNDER)
        body(d, (16, 21), (19 if w else 18, 16), ((9, 22 if w else 23), (20, 27)),
             ((6, 7), (29, 8)) if w else ((6, 15), (29, 17)))
        head(d, 20 if w else 19, 8)
    elif pose == "SLIDE":           # board turned sideways, leaning back
        d.rounded_rectangle([10, 29, 25, 34], 2, fill=INK)
        d.line([(12, 32), (23, 32)], fill=UNDER)
        wheels(d, (13, 22), 33)
        body(d, (11, 22), (9, 17), ((13, 27), (19, 27)), ((2, 25), (22, 12)))
        head(d, 10, 9)
        sparks(d, ((27, 33), (29, 31), (28, 35), (31, 33), (30, 35), (26, 35)))
    elif pose == "FAKIE":
        return ImageOps.mirror(skater("ROLL"))
    elif pose == "BAIL":
        d.line([(1, 16), (6, 6)], fill=INK, width=4)
        d.line([(2, 16), (7, 6)], fill=UNDER, width=1)
        wheels(d, (8,), 8)
        wheels(d, (4,), 16)
        limb(d, [(4, 32), (12, 31)], JEAND, 4)
        limb(d, [(3, 27), (12, 30)], JEAN, 4)
        limb(d, [(12, 30), (18, 30)], HOOD, 8)
        head(d, 23, 27, hurt=True)
    return im


def around(im, above, below):
    out = Image.new("RGB", (im.width, im.height + above + below), WALL)
    out.paste(im, (0, above))
    return out


def eraser(im):
    """Add wall just right of every painted pixel, and nothing else, so the
    picture wipes its own trail but never touches what is beside it."""
    out = Image.new("RGB", (im.width + PAD, im.height), CLEAR)
    for y in range(im.height):
        last = -99
        for x in range(out.width):
            c = im.getpixel((x, y)) if x < im.width else CLEAR
            if c != CLEAR:
                last = x
                out.putpixel((x, y), c)
            elif x - last <= PAD:
                out.putpixel((x, y), WALL)
    return out


def cone():
    im = Image.new("RGB", (18, 18), CLEAR)
    d = ImageDraw.Draw(im)
    d.polygon([(8, 0), (9, 0), (14, 15), (3, 15)], fill=(255, 112, 32), outline=INK)
    d.line([(6, 8), (11, 8)], fill=SHOE, width=3)
    d.rectangle([0, 14, 17, 17], fill=INK)
    d.rectangle([1, 15, 16, 16], fill=(255, 112, 32))
    return im


def hydrant():
    im = Image.new("RGB", (18, 26), CLEAR)
    d = ImageDraw.Draw(im)
    d.rectangle([3, 6, 14, 25], fill=INK)
    d.rectangle([4, 7, 13, 24], fill=(224, 48, 56))
    d.rectangle([4, 7, 5, 24], fill=(255, 128, 120))
    d.pieslice([3, 0, 14, 12], 180, 360, fill=(224, 48, 56), outline=INK)
    d.rectangle([1, 5, 16, 8], fill=INK)
    d.rectangle([2, 6, 15, 7], fill=(255, 208, 72))
    d.rectangle([0, 12, 17, 17], fill=INK)
    d.rectangle([1, 13, 16, 16], fill=(176, 32, 48))
    d.rectangle([6, 13, 11, 16], fill=(255, 208, 72))
    d.rectangle([1, 22, 16, 25], fill=INK)
    d.rectangle([2, 23, 15, 24], fill=(176, 32, 48))
    return im


def ledge():
    """Plain from column 6 to 6 before the end, like FLAPPY's pipes."""
    im = Image.new("RGB", (LEDGE_W, LEDGE_H), INK)
    d = ImageDraw.Draw(im)
    d.rectangle([1, 1, LEDGE_W - 2, 3], fill=(255, 208, 72))
    d.rectangle([1, 5, LEDGE_W - 2, LEDGE_H - 2], fill=(136, 128, 152))
    d.rectangle([1, 5, 3, LEDGE_H - 2], fill=(176, 168, 192))
    d.rectangle([LEDGE_W - 5, 5, LEDGE_W - 2, LEDGE_H - 2], fill=(104, 96, 120))
    return im


COIN = 14


def coin():
    im = Image.new("RGB", (COIN, COIN), CLEAR)
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, 13, 13], fill=INK)
    d.ellipse([1, 1, 12, 12], fill=(255, 200, 24))
    d.ellipse([3, 3, 10, 10], fill=(216, 136, 16))
    d.ellipse([4, 3, 10, 9], fill=(255, 224, 88))
    d.line([(6, 4), (6, 9)], fill=SHOE, width=2)
    return im


GROUND_POSES = {"SKROLL": "ROLL", "SKGRIND": "GRIND", "SKBAIL": "BAIL", "SKMAN": "MANUAL", "SKMANW": "MANUALW",
                "SKNOSE": "NOSE", "SKNOSEW": "NOSEW", "SKSLIDE": "SLIDE", "SKREV1": "SPIN", "SKREV2": "FAKIE",
                "SKREV3": "FRONT"}
AIR_POSES = {"SKAIR": "AIR", "SKFLIP1": "FLIP1", "SKFLIP2": "FLIP2", "SKHEEL": "HEEL", "SKHOVER": "HOVER",
             "SKSHOVE": "SHOVE", "SKTRE1": "TRE1", "SKTRE2": "TRE2", "SKSPIN": "SPIN", "SKSPIN2": "AIRL",
             "SKSPIN3": "FRONT", "SKGRAB": "GRAB", "SKXAIR": "CHRIST"}


def make():
    pics = {"SKBACK": backdrop(WALL)}
    for name, pose in GROUND_POSES.items():
        pics[name] = skater(pose)
    for name, pose in AIR_POSES.items():
        pics[name] = around(skater(pose), TRAIL, TRAIL)
    pics["SKLOW"] = around(skater("AIR"), TRAIL, 0)
    pics["SKCONE"] = eraser(cone())
    pics["SKHYDR"] = eraser(hydrant())
    pics["SKLEDGE"] = eraser(ledge())
    pics["SKLEDGL"] = ledge().crop((0, 0, EDGE, LEDGE_H))
    pics["SKCOIN"] = eraser(coin())
    return pics


def save(name, im):
    px = list(im.getdata())
    used = sorted(set(px), key=px.index)
    clear = CLEAR in used
    if clear:                             # see-through has to be color 0
        used.remove(CLEAR)
        used.insert(0, CLEAR)
    pal = [rgb565(WALL if c == CLEAR else c) for c in used]
    idx = [used.index(c) for c in px]
    blob = build(name, im.width, im.height, pal, idx, int(clear))
    assert parse(blob)[3] == idx
    (HERE / "images" / (name + ".8xv2")).write_bytes(blob)
    print(name, im.size, len(used), "colors", len(blob), "bytes")


if __name__ == "__main__":
    pics = make()
    for f in (HERE / "images").glob("*.8xv2"):
        f.unlink()
    for name, im in pics.items():
        save(name, im)
    if len(sys.argv) > 1:
        poses = list(GROUND_POSES.values()) + list(AIR_POSES.values())
        sheet = Image.new("RGB", (6 * 210, 4 * 236), WALL)
        for i, pose in enumerate(poses):
            sheet.paste(skater(pose).resize((SW * 6, SH * 6), 0), (10 + i % 6 * 210, 10 + i // 6 * 236))
        sheet.save(sys.argv[1])
