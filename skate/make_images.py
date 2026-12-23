"""Draws the skater and obstacles for SKATE and writes images/*.8xv2.

usage: python3 skate/make_images.py [preview.png]      (needs Pillow)

Every number in CAPITALS here that also exists in SKATE.py must match it.
"""
import pathlib, sys
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from make_images import build, parse, rgb565

WALL = (184, 200, 224)         # the plain wall everything moves in front of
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


def make():
    pics = {"SKROLL": skater("ROLL"), "SKGRIND": skater("GRIND"), "SKBAIL": skater("BAIL"),
            "SKLOW": around(skater("AIR"), TRAIL, 0)}
    for name, pose in (("SKAIR", "AIR"), ("SKFLIP1", "FLIP1"), ("SKFLIP2", "FLIP2"),
                       ("SKSPIN", "SPIN"), ("SKGRAB", "GRAB")):
        pics[name] = around(skater(pose), TRAIL, TRAIL)
    pics["SKCONE"] = eraser(cone())
    pics["SKHYDR"] = eraser(hydrant())
    pics["SKLEDGE"] = eraser(ledge())
    pics["SKLEDGL"] = ledge().crop((0, 0, EDGE, LEDGE_H))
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
        sheet = Image.new("RGB", (1000, 620), WALL)
        x = y = 10
        for pose in ("ROLL", "AIR", "FLIP1", "FLIP2", "SPIN", "GRAB", "GRIND", "BAIL"):
            sheet.paste(skater(pose).resize((SW * 7, SH * 7), 0), (x, y))
            x += 240
            if x > 900:
                x, y = 10, y + 262
        x = 10
        for f in (cone, hydrant, ledge):
            sheet.paste(f().resize([v * 4 for v in f().size], 0), (x, 530 - (20 if f is hydrant else 0)))
            x += 120
        sheet.save(sys.argv[1])
