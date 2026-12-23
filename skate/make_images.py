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


COIN = 14
ART_W, ART_H = 208, 40         # wall art, in the part of the wall nothing crosses

# Graffiti letters as strokes on a 10 x 14 grid.
LETTERS = {
    "T": [[(0, 1), (10, 1)], [(5, 1), (5, 13)]],
    "A": [[(0, 13), (5, 0), (10, 13)], [(3, 9), (7, 9)]],
    "N": [[(0, 13), (0, 1), (10, 13), (10, 1)]],
    "K": [[(0, 0), (0, 13)], [(9, 0), (1, 7), (10, 13)]],
    "I": [[(5, 0), (5, 13)]],
    "G": [[(11, 1), (4, 0), (0, 4), (0, 9), (4, 13), (11, 13), (11, 8), (7, 8)]],
    "S": [[(10, 1), (4, 0), (0, 3), (3, 6), (8, 7), (10, 10), (6, 13), (0, 12)]],
    "8": [[(5, 6), (1, 3), (5, 0), (9, 3), (5, 6), (0, 10), (5, 13), (10, 10), (5, 6)]],
    "E": [[(9, 0), (0, 0), (0, 13), (10, 13)], [(0, 6), (7, 6)]],
    "R": [[(0, 13), (0, 0), (7, 0), (9, 3), (7, 6), (1, 7), (10, 13)]],
    "D": [[(0, 0), (0, 13), (6, 12), (10, 7), (6, 1), (0, 0)]],
    "O": [[(5, 0), (0, 4), (0, 9), (5, 13), (10, 9), (10, 4), (5, 0)]],
    "B": [[(0, 0), (0, 13), (7, 13), (9, 10), (7, 7), (0, 6), (6, 6), (8, 3), (6, 0), (0, 0)]],
    "M": [[(0, 13), (0, 0), (5, 8), (10, 0), (10, 13)]],
    "!": [[(5, 0), (5, 8)], [(5, 13), (5, 13)]],
}


def stroke(d, pts, color, r):
    d.line(pts, fill=color, width=r * 2, joint="curve")
    for x, y in pts:
        d.ellipse([x - r, y - r, x + r - 1, y + r - 1], fill=color)


def tag(d, words, x, y, size, step, fill, shine, shadow, r=4):
    """Fat bubble letters: drop shadow, outline, color, then a shine line."""
    spots = []
    for i, ch in enumerate(words):
        lift = (0, 3, -1, 2, 0, 3)[i % 6]
        for line in LETTERS.get(ch, []):
            spots.append([(x + i * step + round(a * size), y + lift + round(b * size)) for a, b in line])
    for grow, color, off in ((r + 2, shadow, 3), (r + 2, INK, 0), (r, fill, 0)):
        for pts in spots:
            stroke(d, [(a + off, b + off) for a, b in pts], color, grow)
    for pts in spots:
        d.line([(a - 1, b - 2) for a, b in pts], fill=shine, width=1)


def star(d, x, y, r, color):
    import math
    pts = []
    for i in range(10):
        q = r if i % 2 == 0 else r * 0.45
        a = math.pi * (i / 5 - 0.5)
        pts.append((x + q * math.cos(a), y + q * math.sin(a)))
    d.polygon(pts, fill=color, outline=INK)


def drips(d, spots, color):
    for x, y, n in spots:
        d.line([(x, y), (x, y + n)], fill=color, width=2)


def art(n):
    im = Image.new("RGB", (ART_W, ART_H), WALL)
    d = ImageDraw.Draw(im)
    PINK, LIME, SKY, SUN, PLUM = (255, 64, 152), (120, 232, 56), (48, 176, 255), (255, 208, 48), (120, 56, 200)
    if n == 0:                            # his name, big
        d.ellipse([4, 2, 70, 38], fill=SUN)
        d.ellipse([130, 4, 204, 38], fill=SUN)
        drips(d, ((58, 30, 8), (96, 30, 8), (150, 30, 9)), PINK)
        tag(d, "TANK", 36, 8, 1.75, 38, PINK, (255, 192, 224), PLUM, 5)
        star(d, 16, 18, 11, LIME)
        star(d, 192, 20, 11, LIME)
    elif n == 1:                          # a tank, for TANK MODE
        d.ellipse([140, 0, 206, 39], fill=(255, 112, 32), outline=INK)
        star(d, 173, 20, 19, SUN)
        d.rectangle([84, 11, 138, 17], fill=INK)
        d.rectangle([84, 13, 136, 15], fill=LIME)
        d.rectangle([132, 9, 140, 19], fill=INK)
        d.rounded_rectangle([44, 3, 90, 22], 7, fill=INK)
        d.rounded_rectangle([46, 5, 88, 20], 6, fill=LIME)
        d.rounded_rectangle([20, 17, 112, 28], 4, fill=INK)
        d.rounded_rectangle([22, 19, 110, 26], 3, fill=(72, 176, 48))
        d.rounded_rectangle([14, 26, 118, 39], 6, fill=INK)
        for x in range(20, 108, 13):
            d.ellipse([x, 28, x + 9, 37], fill=(176, 168, 192))
            d.ellipse([x + 3, 31, x + 6, 34], fill=INK)
        d.ellipse([54, 7, 65, 18], fill=SHOE, outline=INK)
        d.ellipse([70, 7, 81, 18], fill=SHOE, outline=INK)
        d.rectangle([60, 11, 63, 15], fill=INK)
        d.rectangle([76, 11, 79, 15], fill=INK)
        d.line([(53, 5), (65, 9)], fill=INK, width=2)
        d.line([(82, 5), (70, 9)], fill=INK, width=2)
    elif n == 2:                          # crown and KING
        d.polygon([(8, 33), (4, 8), (17, 19), (27, 3), (37, 19), (50, 8), (46, 33)], fill=SUN, outline=INK)
        d.line([(9, 33), (45, 33)], fill=INK, width=3)
        for x, c in ((14, PINK), (26, SKY), (38, PINK)):
            d.ellipse([x - 2, 23, x + 3, 28], fill=c, outline=INK)
        drips(d, ((76, 30, 8), (146, 30, 8)), SKY)
        tag(d, "KING", 66, 8, 1.75, 36, SKY, (200, 240, 255), PLUM, 4)
    elif n == 3:                          # SK8 and a spray can
        tag(d, "SK8", 14, 8, 1.75, 38, LIME, (224, 255, 192), (24, 112, 88), 5)
        drips(d, ((30, 32, 6), (100, 32, 7)), LIME)
        for x, y, r, c in ((140, 20, 17, PINK), (160, 13, 9, SKY), (158, 30, 8, SUN)):
            d.ellipse([x - r, y - r, x + r, y + r], fill=c)
        d.rounded_rectangle([178, 11, 197, 38], 3, fill=INK)
        d.rectangle([180, 13, 195, 36], fill=(224, 48, 56))
        d.rectangle([180, 20, 195, 28], fill=SHOE)
        d.rectangle([183, 4, 192, 11], fill=INK)
        d.rectangle([185, 6, 190, 9], fill=(176, 168, 192))
        d.rectangle([176, 6, 183, 9], fill=INK)
    elif n == 4:                          # one-eyed monster yelling SEND IT
        d.rounded_rectangle([4, 4, 48, 39], 12, fill=INK)
        d.rounded_rectangle([6, 6, 46, 39], 10, fill=PLUM)
        d.polygon([(10, 8), (6, 0), (18, 5)], fill=SUN, outline=INK)
        d.polygon([(42, 8), (46, 0), (34, 5)], fill=SUN, outline=INK)
        d.ellipse([16, 7, 36, 24], fill=SHOE, outline=INK)
        d.ellipse([24, 11, 32, 20], fill=INK)
        d.rectangle([28, 13, 29, 14], fill=SHOE)
        d.rounded_rectangle([12, 27, 40, 36], 4, fill=INK)
        for x in (15, 22, 29, 35):
            d.polygon([(x, 28), (x + 4, 28), (x + 2, 32)], fill=SHOE)
        tag(d, "SEND", 62, 11, 1.25, 24, SUN, (255, 248, 200), PINK, 4)
        tag(d, "IT!", 160, 11, 1.25, 17, SUN, (255, 248, 200), PINK, 4)
    return im


def coin():
    im = Image.new("RGB", (COIN, COIN), CLEAR)
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, 13, 13], fill=INK)
    d.ellipse([1, 1, 12, 12], fill=(255, 200, 24))
    d.ellipse([3, 3, 10, 10], fill=(216, 136, 16))
    d.ellipse([4, 3, 10, 9], fill=(255, 224, 88))
    d.line([(6, 4), (6, 9)], fill=SHOE, width=2)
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
    pics["SKCOIN"] = eraser(coin())
    for n in range(5):
        pics["SKART%d" % n] = art(n)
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
        wall = Image.new("RGB", (ART_W * 4 + 20, 5 * (ART_H * 4 + 12)), WALL)
        for n in range(5):
            wall.paste(art(n).resize((ART_W * 4, ART_H * 4), 0), (10, 6 + n * (ART_H * 4 + 12)))
        wall.save(sys.argv[1].replace(".png", "-art.png"))
