"""The one still picture behind SKATE: a sunset skyline over a painted wall.

usage: python3 skate/backdrop.py OUT.png      (4x preview, needs Pillow)

Everything is drawn SS times too big in flat colors, shrunk, then snapped to a
short palette, so edges come out soft like old paint. The parts of the wall
that moving things cross stay exactly `wall`; check() proves it.
"""
import math, random, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H, SS = 320, 160, 6
FADE = 1.0                     # strength of the graffiti: 0 is bare wall
INK = (40, 32, 56)
WALLTOP = 44                   # first row of the dark line; the wall is from 46
LIMIT = 40                     # how far graffiti may be from the wall color
MAXCOLORS = 60
# Where paint is allowed: x0, y0, x1, y1, all inclusive.
PAINT = ((91, 46, 319, 89), (91, 108, 319, 131), (0, 46, 53, 89), (0, 108, 53, 131))

# Paint, written for a (208, 204, 200) wall.
LINE = (168, 164, 176)         # outlines
SHADE = (184, 180, 192)        # the 3D side of the letters
PINK = (208, 184, 184)
ROSE = (200, 172, 180)
OCHRE = (216, 200, 172)
CREAM = (232, 228, 216)        # shines
TEAL = (184, 200, 200)
TEALD = (176, 188, 192)
VIOLET = (192, 184, 200)
BUFF = (192, 192, 192)         # roller paint, a bit off the wall color
BUFFD = (200, 196, 196)
OLD = (192, 188, 192)          # the oldest, most washed out tags
RUST = (208, 180, 172)
PAPER = (224, 220, 208)
SEAM = (192, 188, 184)
DUST = (200, 196, 192)
BRICK = (208, 188, 180)
BRICKD = (200, 180, 172)
LAYERS = (LINE, SHADE, PINK, ROSE, OCHRE, CREAM, TEAL, TEALD, VIOLET, BUFF, BUFFD,
          OLD, RUST, PAPER, SEAM, DUST, BRICK, BRICKD)

# Sky, top to bottom, then the city from far to near.
SKY = ((56, 48, 88), (72, 56, 104), (104, 68, 112), (136, 80, 120), (168, 92, 112),
       (192, 108, 104), (216, 128, 104), (224, 152, 112), (232, 176, 120), (240, 200, 144))
CLOUDS = ((88, 64, 112), (200, 116, 112), (232, 164, 128))
SUN = (248, 232, 184)
FAR, MID, NEAR = (160, 100, 112), (104, 72, 104), (56, 44, 80)
MIDLIT, LIT, LITD = (160, 108, 112), (240, 200, 128), (136, 96, 104)


def snap(c):
    """The nearest color the calculator can store exactly."""
    return (min(255, c[0] + 4 & ~7), min(255, c[1] + 2 & ~3), min(255, c[2] + 4 & ~7))


# ---------------------------------------------------------------- tools

def curve(pts, closed=False, tight=6):
    """A smooth line through every point (Catmull-Rom)."""
    n, out = len(pts), []
    for i in range(n if closed else n - 1):
        if closed:
            a, b, c, d = (pts[(i + k) % n] for k in (-1, 0, 1, 2))
        else:
            a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        for s in range(tight):
            t = s / tight
            out.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t
                                    + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
                                    + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    return out + ([] if closed else [pts[-1]])


def soften(pts, cut=0.18, times=2):
    """Round the corners of a shape but keep its straight sides."""
    for _ in range(times):
        out = []
        for i, a in enumerate(pts):
            b = pts[(i + 1) % len(pts)]
            out.append((a[0] + (b[0] - a[0]) * cut, a[1] + (b[1] - a[1]) * cut))
            out.append((b[0] - (b[0] - a[0]) * cut, b[1] - (b[1] - a[1]) * cut))
        pts, cut = out, 0.25
    return pts


class Pen:
    """Draws in screen pixels on a canvas SS times larger."""
    def __init__(self, im):
        self.im, self.d = im, ImageDraw.Draw(im)

    def poly(self, pts, c):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=c)

    def rect(self, x, y, w, h, c):
        self.d.rectangle([round(x * SS), round(y * SS), round((x + w) * SS) - 1, round((y + h) * SS) - 1], fill=c)

    def dot(self, x, y, r, c):
        self.d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=c)

    def line(self, pts, c, w=1.4, end=None):
        """A stroke that goes from width w to width end."""
        end = w if end is None else end
        n = max(1, len(pts) - 1)
        for i in range(n):
            (x0, y0), (x1, y1) = pts[i], pts[min(i + 1, len(pts) - 1)]
            steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 3))
            for s in range(steps + 1):
                t = s / steps
                self.dot(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, (w + (end - w) * (i + t) / n) / 2, c)

    def loop(self, pts, c, w=1.2):
        self.line(list(pts) + [pts[0]], c, w)

    def stamp(self, mask, c):
        self.im.paste(c, (0, 0), mask)


def blank():
    return Image.new("L", (W * SS, H * SS), 0)


def grow(mask, r):
    """Fatten a mask by r screen pixels, with round corners."""
    r = r * SS
    out = mask
    for k in range(16):
        a = k * math.pi / 8
        out = ImageChops.lighter(out, ImageChops.offset(mask, round(r * math.cos(a)), round(r * math.sin(a))))
    return out


def shift(mask, x, y):
    return ImageChops.offset(mask, round(x * SS), round(y * SS))


def both(a, b):
    return ImageChops.darker(a, b)


def minus(a, b):
    return ImageChops.subtract(a, b)


# ---------------------------------------------------------------- skyline

def skyline(p):
    tops = (0, 4, 8, 12, 16, 20, 24, 28, 32, 36)
    for y, c in zip(tops, SKY):
        p.rect(0, y, W, 46 - y, c)
    p.dot(226, 27, 14.5, SKY[9])
    p.dot(226, 27, 11, SUN)
    # Long flat clouds, thin at both ends.
    for x, y, w, h, c in ((12, 9, 66, 3, 0), (58, 6.5, 50, 2.4, 0), (150, 5, 74, 3, 0), (252, 10, 64, 3, 0),
                          (96, 15.5, 62, 2.4, 1), (20, 19, 46, 2, 1), (178, 21, 40, 2, 1), (246, 18.5, 58, 2.4, 1),
                          (200, 26, 46, 1.8, 2), (118, 25, 34, 1.6, 2)):
        p.poly(curve([(x, y), (x + w * .3, y - h * .5), (x + w * .6, y - h * .3), (x + w, y),
                      (x + w * .7, y + h * .4), (x + w * .35, y + h * .5)], True), CLOUDS[c])
    # A bridge far off on the left.
    p.rect(0, 38, 118, 1.3, FAR)
    for x in (26, 82):
        p.rect(x, 22, 2, 24, FAR)
        p.rect(x + 4, 22, 2, 24, FAR)
        p.rect(x, 26, 6, 1, FAR)
        p.rect(x, 31, 6, 1, FAR)
    for x0, x1, a, b in ((-27, 29, 1, 1), (29, 85, 1, 1), (85, 141, 1, 1)):
        cable = [(x0 + (x1 - x0) * t / 20, 37 - 14 * (2 * t / 20 - 1) ** 2) for t in range(21)]
        p.line(cable, FAR, 1)
        for t in range(2, 20, 2):
            p.rect(round(cable[t][0]), cable[t][1], .6, 38 - cable[t][1], FAR)
    # Far towers.
    for x, w, y in ((108, 10, 30), (117, 8, 25), (124, 12, 32), (140, 9, 22), (148, 12, 28), (163, 9, 19),
                    (171, 11, 27), (186, 10, 31), (199, 9, 34), (238, 12, 33), (249, 9, 24), (257, 12, 29),
                    (272, 9, 20), (280, 12, 28), (296, 10, 23), (305, 15, 30)):
        p.rect(x, y, w, 46 - y, FAR)
    p.poly([(163, 19), (167.5, 14), (172, 19)], FAR)
    p.rect(276, 14, 1, 7, FAR)
    # The middle row, with a few dim windows.
    for x, w, y in ((96, 11, 35), (106, 13, 29), (129, 14, 27), (142, 8, 33), (155, 13, 24), (167, 8, 31),
                    (179, 13, 26), (191, 9, 36), (243, 11, 31), (262, 12, 25), (273, 9, 33), (287, 13, 27), (308, 12, 32)):
        p.rect(x, y, w, 46 - y, MID)
        for i in range(2, w - 2, 3):
            for j in range(y + 3, 44, 4):
                if (i * 7 + j * 5 + x * 3) % 11 < 4:
                    p.rect(x + i, j, 1, 2, MIDLIT)
    p.rect(161, 18, 1, 7, MID)
    p.poly([(262, 25), (274, 25), (274, 21)], MID)
    # The near row: rooftops just behind the wall.
    for x, w, y in ((0, 18, 34), (18, 11, 38), (50, 15, 36), (65, 9, 40), (112, 18, 36), (130, 10, 40), (146, 15, 33),
                    (161, 12, 38), (184, 17, 37), (253, 13, 35), (266, 9, 39), (281, 17, 34), (298, 22, 38)):
        p.rect(x, y, w, 46 - y, NEAR)
        for i in range(2, w - 2, 4):
            for j in range(y + 2, 43, 4):
                k = (i * 5 + j * 3 + x) % 7
                if k < 3:
                    p.rect(x + i, j, 2, 2, LIT if k < 2 else LITD)
    # Water tank, aerials and a crane.
    p.rect(151, 26, 7, 5, NEAR)
    p.poly([(150, 26), (154.5, 23), (159, 26)], NEAR)
    for x in (151, 154, 157):
        p.rect(x, 31, 1, 2, NEAR)
    p.rect(5, 29, 1, 5, NEAR)
    p.rect(3, 30, 5, 1, NEAR)
    p.rect(289, 28, 1, 6, NEAR)
    p.rect(210, 13, 1.6, 33, NEAR)
    p.rect(203, 15, 34, 1.2, NEAR)
    p.line([(204, 15), (211, 11), (236, 15)], NEAR, .8)
    p.rect(203, 16, 4, 3, NEAR)
    p.rect(231, 16, .7, 9, NEAR)
    # Two palms, leaning.
    for x, y, lean, r in ((41, 20, 3, 8), (98, 25, -3, 7)):
        p.line(curve([(x - lean, 46), (x - lean * .7, y + 12), (x, y)]), NEAR, 1.8, 1.2)
        for dx, dy, bend in ((-1, .35, -.5), (-.85, -.25, -.45), (-.35, -.6, -.2), (.4, -.6, -.2), (.9, -.2, -.45), (1, .4, -.5)):
            p.line(curve([(x, y), (x + dx * r * .55, y + dy * r * .5 + bend * r * .4), (x + dx * r, y + dy * r + 1)]), NEAR, 1.9, .5)
    p.rect(0, WALLTOP, W, 2, INK)


# ---------------------------------------------------------------- the big piece

# Each letter: outside shape, then holes, in screen pixels from its corner.
TANK = (
    (122, 52, [[(-3, 3), (3, -1), (20, 2), (39, -3), (47, 1), (42, 11), (30, 10), (28, 19), (33, 32), (12, 34),
                (17, 20), (17, 12), (7, 12), (2, 17), (-5, 13)]]),
    (152, 52, [[(17, -1), (31, -3), (37, 11), (47, 31), (32, 34), (28, 26), (19, 27), (15, 33), (-2, 34), (9, 17)],
               [(21, 19), (24, 10), (27.5, 18)]]),
    (194, 51, [[(-2, 1), (12, -1), (26, 15), (25, 0), (39, -3), (39, 16), (43, 33), (29, 36), (14, 20), (16, 34),
                (0, 35), (2, 17)]]),
    (233, 52, [[(0, -1), (14, -3), (14, 10), (27, -4), (43, -3), (27, 14), (41, 25), (52, 22), (50, 17), (63, 25),
                (53, 35), (53, 30), (39, 34), (28, 33), (15, 20), (17, 32), (0, 34), (2, 16)]]),
)


def flakes(seed, x0, y0, x1, y1, n, big=2.6):
    """Spots where the paint has come off: small, jagged, always the same."""
    r, m = random.Random(seed), blank()
    q = Pen(m)
    for _ in range(n):
        x, y, s = r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(.8, big)
        k = r.randint(5, 7)
        q.poly([(x + 1.5 * s * r.uniform(.5, 1.1) * math.cos(i * 2 * math.pi / k),
                 y + s * r.uniform(.5, 1.1) * math.sin(i * 2 * math.pi / k)) for i in range(k)], 255)
    return m


def piece(p):
    bare = p.im.copy()
    # A washed cloud behind everything, dripping.
    cloud = blank()
    q = Pen(cloud)
    for x, y, r in ((112, 71, 7), (124, 74, 8), (143, 74, 10), (163, 58, 9), (190, 76, 9), (212, 58, 9),
                    (236, 76, 9), (266, 60, 9), (279, 64, 9), (293, 71, 7), (301, 77, 4.5)):
        q.dot(x, y, r, 255)
    q.rect(118, 58, 160, 20, 255)
    p.stamp(cloud, TEAL)
    p.stamp(minus(cloud, shift(cloud, -.6, -2)), TEALD)
    for x, y, n in ((108, 76, 7), (114, 76, 10), (127, 80, 5), (303, 79, 6)):
        drip(p, x, y, n, TEALD)
    masks = []
    for x, y, rings in TANK:
        m = blank()
        q = Pen(m)
        for i, ring in enumerate(rings):
            q.poly(soften([(x + a, y - .8 + b) for a, b in ring]), 0 if i else 255)
        masks.append(m)
    word = blank()
    for m in masks:
        word = ImageChops.lighter(word, m)
    # The 3D side, pulled down and to the left.
    block = blank()
    for k in range(15):
        block = ImageChops.lighter(block, shift(grow(word, 1.2), -k * .25, k * .16))
    p.stamp(grow(block, .5), LINE)
    p.stamp(block, SHADE)
    low, deep = blank(), blank()          # two steps darker towards the feet
    for m, y in ((low, 69), (deep, 77)):
        Pen(m).poly(curve([(112, y), (130, y + 2), (150, y - 2), (172, y + 2), (196, y - 2), (220, y + 2),
                           (246, y - 2), (272, y + 2), (300, y - 1)]) + [(300, 95), (112, 95)], 255)
    for m in (masks[0], masks[2], masks[1], masks[3]):
        p.stamp(grow(m, 1.4), LINE)
        p.stamp(m, OCHRE)
        p.stamp(both(m, low), PINK)
        p.stamp(both(m, deep), ROSE)
        p.stamp(minus(m, shift(m, 1.2, 1.4)), CREAM)       # shine, top left
    # Cuts where one bar of a letter crosses another.
    for pts in (((147, 63), (151, 58), (152, 52)), ((171, 78), (178, 74), (184, 78)),
                ((205, 70), (207, 63), (205, 57)), ((222, 60), (220, 66), (223, 72)),
                ((247, 70), (250, 66), (247, 60)), ((262, 70), (266, 75), (273, 78))):
        p.line(curve(pts), LINE, 1.3, .7)
    # Paint runs out of the low corners of the letters.
    for x, y, n, c in ((121, 67, 10, LINE), (124.5, 67, 5, LINE), (178, 78, 6, LINE), (218, 72, 9, LINE)):
        drip(p, x, y, n, c)
    # Age: the wall shows through in spots.
    old = ImageChops.lighter(flakes(4, 128, 74, 290, 88, 26, 3), flakes(9, 118, 49, 290, 70, 9, 1.8))
    p.im.paste(bare, (0, 0), old)


# ---------------------------------------------------------------- hand styles

# One-line letters on a 10 x 12 grid, with the hooks and tails of a fast hand.
HAND = {
    "A": [[(-1, 13), (5, -1), (9, 13)], [(-1, 9), (11, 7)]],
    "D": [[(1, 1), (0, 12)], [(-2, 1), (6, 0), (10, 5), (7, 11), (-1, 12)]],
    "E": [[(9, 0), (2, 1), (1, 6), (7, 5)], [(1, 6), (0, 12), (10, 11)]],
    "H": [[(1, -1), (0, 13)], [(9, -2), (8, 12)], [(-2, 7), (11, 5)]],
    "I": [[(4, 0), (3, 12)]],
    "K": [[(1, -1), (0, 13)], [(9, -1), (1, 7), (11, 13)]],
    "L": [[(1, -1), (0, 11), (10, 11)]],
    "N": [[(0, 13), (1, 0), (8, 12), (10, -2)]],
    "O": [[(5, 0), (0, 5), (2, 12), (9, 9), (8, 2), (4, 0)]],
    "P": [[(1, 0), (0, 14)], [(-2, 1), (7, -1), (9, 4), (1, 8)]],
    "S": [[(10, 0), (3, 0), (1, 4), (8, 7), (7, 12), (-2, 12)]],
    "T": [[(-2, 1), (11, -1)], [(5, 0), (3, 13)]],
    "U": [[(0, 0), (0, 10), (5, 12), (9, 8), (10, -1)]],
    "V": [[(-1, 0), (4, 12), (10, -2)]],
    "4": [[(7, -1), (-1, 8), (11, 7)], [(8, 3), (6, 14)]],
    "8": [[(5, 6), (1, 3), (5, -1), (9, 2), (1, 9), (4, 13), (9, 10), (5, 6)]],
}


def hand(p, words, x, y, size, c, w=1.4, slant=.18, step=11, climb=0.0):
    for ch in words:
        for line in HAND.get(ch, ()):
            pts = [(x + (a + (12 - b) * slant) * size, y + b * size) for a, b in line]
            p.line(curve(pts, tight=5) if ch in "OSU8D" else pts, c, w, w * .75)
        x += (7 if ch == "I" else step) * size
        y += climb * size
    return x


def star(p, x, y, r, c, w=1.2):
    """The five-line star everyone draws without lifting the can."""
    pts = [(x + r * math.sin(k * 4 * math.pi / 5 + .15), y - r * math.cos(k * 4 * math.pi / 5 + .15)) for k in range(6)]
    p.line(pts, c, w)


def crown(p, x, y, s, c, w=1.3):
    p.line([(x, y + 9 * s), (x - 2 * s, y + s), (x + 5 * s, y + 6 * s), (x + 8 * s, y - 2 * s), (x + 11 * s, y + 6 * s),
            (x + 18 * s, y + s), (x + 16 * s, y + 9 * s), (x, y + 9 * s)], c, w)
    p.line([(x + s, y + 11.5 * s), (x + 15.5 * s, y + 11.5 * s)], c, w)


def arrow(p, pts, c, w=1.3, size=4):
    pts = curve(pts)
    p.line(pts, c, w)
    (x0, y0), (x1, y1) = pts[-4], pts[-1]
    a = math.atan2(y1 - y0, x1 - x0)
    for s in (2.5, -2.5):
        p.line([(x1, y1), (x1 + size * math.cos(a + s), y1 + size * math.sin(a + s))], c, w)


def drip(p, x, y, n, c, w=1.2):
    p.rect(x, y, w, n, c)
    p.dot(x + w / 2, y + n, w * .75, c)


def roller(p, x, y, w, h, c, ends):
    """A patch painted out with a roller: upright strokes, uneven ends."""
    step = w / len(ends)
    for i, (a, b) in enumerate(ends):
        p.rect(x + i * step, y + a, step + .2, h + b - a, c)


def streak(p, x, n, c, w=2.4):
    """Rain stain running down from the top of the wall."""
    p.poly([(x - w / 2, 46), (x + w / 2, 46), (x + w * .2, 46 + n), (x - w * .1, 46 + n)], c)


def throwie(p, words, x, y, size, fill, line, fat=4):
    """Quick balloon letters: one fill, one outline, each over the last."""
    for i, ch in enumerate(words):
        m = blank()
        for part in HAND[ch]:
            Pen(m).line(curve([(x + a * size * (1.25 if ch == "O" else 1), y + (0, 2.4, .4, 2, .2)[i % 5] + b * size) for a, b in part]), 255, fat)
        p.stamp(grow(shift(m, -1.2, 1), 1), SHADE)
        p.stamp(grow(m, 1), line)
        p.stamp(m, fill)
        p.stamp(minus(m, shift(m, .9, 1.1)), CREAM)
        x += {"I": 7.5, "O": 14.5, "L": 11.5}.get(ch, 12) * size


def bricks(p, edge):
    """Where the skin of the wall has fallen off and brick shows."""
    m = blank()
    Pen(m).poly(edge, 255)
    x0, y0 = min(a for a, b in edge), min(b for a, b in edge)
    p.stamp(shift(m, -.8, -.9), SEAM)
    face = Image.new("RGB", p.im.size, DUST)
    q = Pen(face)
    for j in range(7):
        for i in range(-1, 9):
            q.rect(x0 + i * 9 + (j % 2) * 4.5, y0 + j * 4, 8, 3, BRICKD if (i * 3 + j) % 4 == 0 else BRICK)
    p.im.paste(face, (0, 0), m)


def crack(p, pts):
    p.line(pts, SEAM, 1.3, .5)


def poster(p, x, y):
    """A pasted-up skate jam poster with a corner torn away."""
    p.poly([(x, y + 1), (x + 11, y), (x + 13, y + 4), (x + 16, y + 5), (x + 17, y + 21), (x + 9, y + 20.4), (x + 6, y + 22), (x + 1, y + 21)], PAPER)
    p.line([(x + 11, y), (x + 13, y + 4), (x + 16, y + 5)], OLD, .9)
    p.line([(x + 1, y + 21.4), (x + 6, y + 22), (x + 9, y + 20.6), (x + 17, y + 21)], OLD, .9)
    p.dot(x + 7.5, y + 9, 5, PINK)
    p.line([(x + 2.5, y + 11), (x + 5, y + 12.5), (x + 11, y + 9), (x + 13.5, y + 6.5)], LINE, 1.7)
    p.dot(x + 6.3, y + 14, 1.1, LINE)
    p.dot(x + 11, y + 11.5, 1.1, LINE)
    p.rect(x + 3, y + 17, 11, 1.6, VIOLET)


def sticker(p, x, y):
    """A name tag somebody signed."""
    p.poly(soften([(x, y + 2), (x + 19, y), (x + 20, y + 12), (x + 1, y + 14)], .06, 1), RUST)
    p.poly([(x + 1.4, y + 6), (x + 18.6, y + 4.4), (x + 19, y + 9.8), (x + 1.8, y + 11.5)], CREAM)
    p.line(curve([(x + 4, y + 9.5), (x + 6, y + 6.5), (x + 7.5, y + 9.5), (x + 10, y + 6), (x + 11.5, y + 9), (x + 16, y + 6.5)]), LINE, 1.2)


def monster(p, x, y):
    """A one-eyed monster, somebody's signature character."""
    m = blank()
    q = Pen(m)
    q.dot(x, y + 1, 7.6, 255)
    q.rect(x - 7.6, y + 1, 15.2, 5, 255)
    for k in (-1, 1):
        q.poly([(x + k * 7.4, y - 1), (x + k * 7.6, y - 8.6), (x + k * 2, y - 5.5)], 255)     # horns
        q.rect(x + k * 4.2 - 2, y + 5, 4, 4, 255)                                      # feet
    p.stamp(grow(m, 1.1), LINE)
    p.stamp(m, PINK)
    p.stamp(minus(m, shift(m, 1.2, 1.2)), CREAM)
    p.dot(x + 1, y - 1.5, 4.2, LINE)
    p.dot(x + 1, y - 1.5, 3.2, CREAM)
    p.dot(x + 2.2, y - 1.2, 1.5, LINE)
    p.line([(x - 3, y + 4.4), (x + 4.5, y + 4.4)], LINE, 1.3)


def wall_art(p):
    # Concrete first: stains and form holes, which end by themselves.
    for x, n in ((97, 26), (102, 13), (110, 8), (308, 30), (313, 14), (299, 9)):
        streak(p, x, n, DUST)
    roller(p, 272, 48, 45.5, 18, BUFF, ((2, 0), (0, 3), (1, 1), (0, 4), (2, 2), (1, 5), (3, 1)))
    hand(p, "SOUL", 95, 51, .75, OLD, 1.5)
    piece(p)
    crown(p, 300, 75.5, .8, LINE, 1.4)
    hand(p, "SK8", 285, 50, .9, LINE, 1.6)


def left_side(p):
    for x, n in ((8, 14), (46, 24), (50, 10)):
        streak(p, x, n, DUST)
    crown(p, 19, 50, .8, OLD, 1.4)
    hand(p, "EVO", 8, 63, 1.1, LINE, 1.7)
    arrow(p, [(7, 82), (22, 80.5), (34, 81), (44, 78)], LINE, 1.4)
    roller(p, 3, 111, 27, 13, BUFF, ((2, 1), (0, 4), (1, 2), (3, 0), (1, 3)))
    star(p, 13, 120, 6.5, LINE, 1.4)
    hand(p, "84", 23, 115, 1.05, VIOLET, 2.2)


def lower(p):
    # Left group: a painted-out patch that got tagged and pasted over again.
    roller(p, 112, 109, 66, 17, BUFF, ((3, 0), (0, 4), (1, 2), (0, 5), (2, 1), (0, 3), (1, 5), (0, 0), (2, 3), (4, -2)))
    hand(p, "PUSH", 98, 112.5, .95, LINE, 1.5)
    p.line(curve([(96, 128.6), (118, 127.6), (140, 126), (134, 130)]), LINE, 1.5, .8)
    poster(p, 151, 109)
    sticker(p, 162, 115.5)
    # Right group: a balloon throw-up across bare brick.
    crack(p, [(187, 116), (192, 118), (195, 116), (202, 119)])
    bricks(p, [(201, 121), (203, 116), (209, 115.5), (212, 111), (222, 112), (229, 109), (241, 110.5), (249, 109),
               (257, 111), (264, 110), (270, 113), (281, 112.5), (284, 117), (280, 121), (283, 125), (276, 128),
               (262, 129), (250, 130), (238, 129), (226, 130), (218, 127), (210, 128), (208, 124)])
    throwie(p, "OLLIE", 219, 112.6, 1.04, TEAL, LINE)
    
    monster(p, 304, 119.5)


def paint(p):
    wall_art(p)
    left_side(p)
    lower(p)


# ---------------------------------------------------------------- putting it together

def snapper(colors):
    known = {}

    def near(c):
        if c not in known:
            known[c] = min(colors, key=lambda k: sum((a - b) ** 2 for a, b in zip(c, k)))
        return known[c]
    return near


def allowed(x, y):
    return any(a <= x <= c and b <= y <= d for a, b, c, d in PAINT)


def check(im, wall):
    """Stops the build if anything is painted where moving things go."""
    assert im.size == (W, H) and im.mode == "RGB"
    px = im.load()
    for y in range(WALLTOP, H):
        for x in range(W):
            c = px[x, y]
            if y < 46:
                assert c == INK, ("top edge", x, y, c)
            elif not allowed(x, y):
                assert c == wall, ("must be bare wall", x, y, c)
            else:
                assert max(abs(a - b) for a, b in zip(c, wall)) <= LIMIT, ("too strong", x, y, c)
    for x in range(W):                    # the three rules again, spelled out
        for y in range(46, H):
            if 54 <= x <= 90 or 90 <= y <= 107 or y >= 132:
                assert px[x, y] == wall, (x, y)
    colors = im.getcolors(256)
    assert colors and len(colors) <= MAXCOLORS, "too many colors"
    for _, c in colors:
        assert c == wall or c == snap(c) , ("not a calculator color", c)


def backdrop(wall):
    sky = Image.new("RGB", (W * SS, H * SS), wall)
    skyline(Pen(sky))
    art = Image.new("RGB", (W * SS, H * SS), wall)
    paint(Pen(art))
    sky, art = (i.resize((W, H), Image.BOX) for i in (sky, art))
    tint = [tuple(w + max(-LIMIT, min(LIMIT, round((a - b) * FADE))) for w, a, b in zip(wall, c, (208, 204, 200)))
            for c in LAYERS]
    # Fade by palette, so the drawing code never has to know about FADE.
    plain = snapper((wall,) + LAYERS)
    faded = dict(zip((wall,) + LAYERS, [wall] + [snap(c) for c in tint]))
    dusk = snapper(SKY + CLOUDS + (SUN, FAR, MID, NEAR, MIDLIT, LIT, LITD, INK))
    out = Image.new("RGB", (W, H), wall)
    px, s, a = out.load(), sky.load(), art.load()
    for y in range(H):
        for x in range(W):
            if y >= WALLTOP:
                px[x, y] = INK if y < 46 else faded[plain(a[x, y])]
            else:
                px[x, y] = dusk(s[x, y])
    check(out, wall)
    return out


if __name__ == "__main__":
    im = backdrop((208, 204, 200))
    print(im.size, len(im.getcolors(256)), "colors, all checks pass")
    im.resize((W * 4, H * 4), Image.NEAREST).save(sys.argv[1] if len(sys.argv) > 1 else "backdrop.png")
