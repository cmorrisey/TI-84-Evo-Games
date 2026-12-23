"""Runs the real SKATE.py against fake TI modules with a bot at the controls.

usage: python3 skate/sim.py            (needs Pillow)

Timings are from a real TI-84 Evo. Checks: every finished frame against a
clean drawing of the same moment, nothing drawn off screen, the skater never
missing between two calls, the words on the road, and that a careful bot can
always survive. Also prints how a human-like bot does.
"""
import math, multiprocessing, os, pathlib, random, re, statistics, sys, types
from PIL import Image, ImageChops, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import evo_image
SRC = (HERE / "SKATE.py").read_text()
WALL = eval(re.search(r"^WALL = (.*)", SRC, re.M).group(1))
LINES = SRC.splitlines()
LOGIC = 3.0                    # ms of plain Python per frame, a guess
CALL = dict(color=7.5, fill=8.1, text=6.7, key=0.1)


def load(f):
    w, h, pal, px, clear = evo_image.parse(f.read_bytes())
    rgb = [((c >> 11) << 3, (c >> 5 & 63) << 2, (c & 31) << 3) for c in pal]
    im = Image.new("RGBA", (w, h))
    im.putdata([rgb[i] + (0 if clear and i == 0 else 255,) for i in px])
    return im


PICS = {f.stem: load(f) for f in (HERE / "images").glob("*.8xv2")}


GLYPHS = {}


def write(im, x, y, words, color):
    """Text the way draw_text places it: 10 pixels a letter."""
    for i, ch in enumerate(words):
        if ch not in GLYPHS:
            g = Image.new("L", (12, 18))
            ImageDraw.Draw(g).text((0, 0), ch, fill=255, font_size=15)
            GLYPHS[ch] = g.point(lambda v: 255 if v > 110 else 0)
        im.paste(color, (x + i * 10, y - 18), GLYPHS[ch])


def cutout(im, wall):
    out = im.convert("RGBA")
    out.putdata([(p[0], p[1], p[2], 0 if p[:3] == wall else p[3]) for p in im.getdata()])
    return out


def run(seed, passed=60, human=0, tricks=True, top=False, check=True, film=None, slow=1.0, held=False, greedy=True, script=None, log=None):
    img = Image.new("RGB", (320, 210), "white")
    d = ImageDraw.Draw(img)
    rng = random.Random(seed + 999)
    s = dict(c=None, t=5000.0, printed=[], frames=0, bad=0, worst=0, blink=0, text=0, hidden=0, over=False,
             quiet=0, dts=[], bails=None, clean=None, starts=[], keys=[], names=set(), why=None, most=0, calls=0)

    def game(depth=2):
        f = sys._getframe(depth)
        while f and f.f_code.co_name != "play":
            f = f.f_back
        return f if f and "t1" in f.f_locals and "floor" in f.f_locals else None

    def tick(ms, draw=True):
        s["t"] += ms * (slow if draw else 1)
        s["calls"] += draw

    def after():
        if film is not None:
            film.append((s["t"], img.copy()))
        f = game(3)
        if not (check and f):
            return
        L = f.f_locals
        for y in {L["iy"], L["old"]}:           # the red cap marks the skater
            band = img.crop((G["SX"], max(0, y - 36), G["SX"] + 32, y - 14))
            if sum(n for n, c in band.getcolors(999) if c == (232, 56, 56)) > 25:
                return
        s["blink"] += 1

    def rect(x, y, w, h):
        assert w > 0 and h > 0 and x >= 0 and y >= 0 and x + w <= 320 and y + h <= 210, (x, y, w, h)
        d.rectangle([x, y, x + w - 1, y + h - 1], fill=s["c"])

    def native_fill(x, y, w, h):
        tick(CALL["fill"])
        rect(x, y - 30, w, h)
        after()

    def draw_image(name, x, y):
        p = PICS[name]
        tick(9.05 + p.width * p.height * 0.00039)
        assert x >= 0 and y >= 30 and x + p.width <= 320 and y - 30 + p.height <= 210, (name, x, y)
        img.paste(p, (x, y - 30), p)
        after()

    def set_color(*c):
        tick(CALL["color"])
        s["c"] = c

    def draw_text(x, y, t):
        tick(CALL["text"])
        assert x >= 0 and x + len(t) * 10 <= 320, (x, t)
        write(img, x, y, t, s["c"])
        if film is not None:
            film.append((s["t"], img.copy()))

    def compare(L):
        GR, SX = G["GROUND"], G["SX"]
        want = Image.new("RGB", (320, GR - G["WALLTOP"]), G["WALL"])
        top = G["WALLTOP"]
        want.paste(PICS["SKBACK"].convert("RGB").crop((0, top, 320, GR)), (0, 0))

        def thing(p):
            x, kind = p[0], p[1]
            w, h = G["WIDE"][kind], G["HIGH"][kind]
            pic = PICS[G["NAMES"][kind]].crop((0, 0, w, h))
            y = G["ROWS"][kind] - top
            if x < 0:
                if x + w > 0:
                    pic = pic.crop((0, 0, x + w, h))
                    want.paste(pic, (0, y), pic)
            elif x + w + G["PAD"] <= 320:
                want.paste(pic, (x, y), pic)
            elif kind == G["LEDGE"] and x + G["EDGE"] <= 320:
                e = PICS["SKLEDGL"]
                want.paste(e, (x, y))
                last = e.crop((e.width - 1, 0, e.width, h))
                for i in range(x + e.width, min(320, x + w)):
                    want.paste(last, (i, y))
        behind = [p for p in L["things"] if p[1] != G["COIN"] and p[0] + G["WIDE"][p[1]] <= SX + 8]
        for p in L["things"]:
            if p in behind:
                thing(p)
        y = L["iy"] - 36 - top
        # whichever pose is on screen must be there completely
        got = img.crop((0, top, 320, GR))
        best = None
        likely = "SKLOW" if L["pose"] == "SKAIR" else L.get("pose", "SKROLL")
        for n in sorted(SKATERS, key=lambda n: n != likely):
            c = SKATERS[n]
            w2 = want.copy()
            w2.paste(c, (SX, y), c)
            keep = want
            want = w2
            for p in L["things"]:
                if p not in behind:
                    thing(p)
            diff = ImageChops.difference(want, got)
            n_bad = 0
            if diff.getbbox():
                r, g, b = diff.split()
                diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
                n_bad = 320 * diff.height - diff.histogram()[0]
            want = keep
            if best is None or n_bad < best[0]:
                best = (n_bad, n, diff.getbbox())
            if not n_bad:
                break
        s["worst"] = max(s["worst"], best[0])
        if best[0]:
            s["bad"] += 1
            if best[0] == s["worst"]:
                s["why"] = (L["frames"], best, L["iy"], [p[:2] for p in L["things"]])
        if L["job"] is None and not any(j[5] for j in L["words"]):
            road = Image.new("RGB", (320, 46), G["ROAD"])
            for x, y0, t, c in ((8, 207, "Score %d" % L["score"], G["WHITE"]), (200, 207, "Best %d" % L["best"], G["WHITE"]),
                                (8, 186, L["label"][4], G["GOLD"])):
                write(road, x, y0 - 164, t, c)
            strip = img.crop((0, GR, 320, GR + 4)).getcolors()
            if strip != [(1280, L["curb"])]:
                s["text"] += 1
            if ImageChops.difference(road, img.crop((0, 164, 320, 210))).getbbox():
                s["text"] += 1

    def bot(L):
        SX = G["SX"]
        v = L["speed"]
        coins = [p for p in L["things"] if p[1] == G["COIN"] and p[2]]
        ahead = [p for p in L["things"] if p[1] != G["COIN"] and p[0] + G["WIDE"][p[1]] > SX + 4]
        if held and L["frames"] > 60:
            return 0
        if not L["air"]:
            near = coins and SX - 10 < coins[0][0] < SX + 32 + 0.25 * v
            if greedy and near and rng.random() < (0.2 if human else 1):
                return 105
            if not ahead or L["grind"]:
                return 0
            p = ahead[0]
            if s.get("who") is not p:
                s["who"] = p
                s["aim"] = rng.gauss(0, human) / 1000
                s["greed"] = rng.random()
            lead = 0.2 * v + SX + 26 if p[1] == G["LEDGE"] else 0.383 * v + SX + 7
            return 105 if p[0] <= lead + s["aim"] * v else 0
        if tricks and L["trick"] is None and not L["pad"] and not s["keys"] and s["t"] > s.get("next", 0):
            room = L["floor"] if L["grind"] else 142
            fall = (-L["vy"] + math.sqrt(max(0, L["vy"] ** 2 + 2 * G["GRAVITY"] * (room - L["y"])))) / G["GRAVITY"]
            choices = [(G["AIR"], 0)] + [(G["BIG"], 1)] * 2
            table, big = rng.choice(choices)
            k = rng.choice(list(table))
            spare = fall * 1000 - table[k][1]
            if spare > (rng.gauss(90, human * 1.5) if human else 90):
                s["keys"].append((s["t"], k))
                if big:
                    s["keys"].append((s["t"] + rng.uniform(60, 180), G["OPPOSITE"][k]))
            s["next"] = s["t"] + 60
        return 0

    def ground_bot(L):
        """Sometimes tap or hold an arrow while rolling or grinding."""
        if not tricks or L["air"] or s["keys"] or s["t"] < s.get("rest", 0) or rng.random() > 0.15:
            return
        k = rng.choice((24, 25, 26, 34))
        hold = rng.choice((60, 700, 1300)) if k in (25, 34) else 60
        s["keys"].append((s["t"], k))                  # a held key repeats like this
        s["keys"] += [(s["t"] + ms, k) for ms in range(450, hold, 100)]
        s["rest"] = s["t"] + hold + rng.choice((200, 500, 900))

    def get_key(mode):
        tick(CALL["key"], False)
        f = game()
        if not f:
            s["quiet"] += 1
            if held and s["over"]:
                s["starts"].append(s["t"])
                if s["t"] - s["starts"][0] > 15000:
                    raise TimeoutError
                if s["t"] >= s.setdefault("again", s["t"] + 450):
                    s["again"] = s["t"] + 100
                    return 105
                return 0
            s["t"] += 0 if held else 5          # skip through the menus
            return 0 if s["quiet"] % (4000 if held else 300) else (45 if s["over"] else 105)
        L = f.f_locals
        if "# frame done" in LINES[f.f_lineno - 1] and s["frames"] != L["frames"]:
            s["frames"] = L["frames"]
            s["dts"].append(s["t"] - s.get("last", s["t"]))
            s["last"] = s["t"]
            s["most"], s["calls"] = max(s["most"], s["calls"]), 0
            s["t"] += LOGIC
            s["passed"], s["points"] = L["passed"], L["score"]
            s["coins"] = s.get("coins", 0) + (L["got"] is not None)
            s["chain"] = max(s.get("chain", 0), L["chain"])
            if check:
                compare(L)
            if L["passed"] >= passed:
                return 45
            if script is not None and not s["keys"] and L["frames"] == 1:
                s["keys"] = [(s["t"] + ms, key) for ms, key in script]
            if script is not None and s["t"] - 5000 > 60000:
                return 45
            k = bot(L) if script is None else 0
            if k:
                s["keys"].clear()                      # letting go of the arrow
                return k
            if script is None:
                ground_bot(L)
            s["names"].add((L["trick"] or L["stunt"] or ("",))[0])
        if s["keys"] and s["keys"][0][0] <= s["t"]:
            return s["keys"].pop(0)[1]
        return 0

    td = types.ModuleType("ti_draw")
    td.__dict__.update(set_color=set_color, draw_text=draw_text, clear=lambda: None)
    tg = types.ModuleType("ti_graphics")
    tg.fillRect, tg.drawImage = native_fill, draw_image
    tg.getPixel = lambda x, y: img.getpixel((x, y - 30))
    ts = types.ModuleType("ti_system")
    ts.__dict__.update(get_key=get_key, disp_clr=lambda: None, recall_list=lambda n: [500.0], store_list=lambda n, l: None)
    tm = types.ModuleType("time")
    WRAP = 1 << 29
    tm.ticks_ms = lambda: (int(s["t"]) + WRAP - 9000) % WRAP
    tm.ticks_diff = lambda a, b: (a - b + WRAP // 2) % WRAP - WRAP // 2

    def sleep(x):
        s["t"] += x * 1000
        s["over"] = s["frames"] > 0
    tm.sleep = sleep
    sys.modules.update(ti_draw=td, ti_system=ts, ti_graphics=tg)
    real, sys.modules["time"] = sys.modules["time"], tm
    random.seed(seed)
    src = SRC
    if top:
        src = src.replace("RAMP_FROM = 8 ", "RAMP_FROM = 0 ").replace("RAMP_TO = 60 ", "RAMP_TO = 1 ")
        assert src != SRC
    G = {"__name__": "__main__", "LOG": lambda what, n: log.append("%s %s" % (what, n)), "print": lambda *a: s["printed"].append(a)}
    SKATERS = {n: cutout(p.crop((0, p.height - 36 - (12 if p.height == 60 else 0), 32, p.height - (12 if p.height == 60 else 0))), WALL)
               for n, p in PICS.items() if p.width == 32 and n not in ("SKBAIL", "SKAIR")}
    try:
        exec(compile(src, "SKATE.py", "exec"), G)
    finally:
        sys.modules["time"] = real
    assert s["printed"][0][0] == "Best:", s["printed"]
    s["fps"] = s["printed"][1][1]
    return s


def job(a):
    kind, seed = a
    s = run(seed, passed=60 if kind != "human" else 120, human=55 if kind == "human" else 0, top=kind == "top",
            slow=1.4 if kind == "slow" else 1, check=kind != "human")
    out = {k: s.get(k) for k in ("fps", "bad", "worst", "blink", "text", "passed", "points", "why", "most", "t", "coins", "chain", "names")}
    out["mid"] = statistics.median(s["dts"][1:])
    out["slow"] = sorted(s["dts"])[int(len(s["dts"]) * .95)]
    return out


def main():
    n = (("bot", 10), ("top", 10), ("slow", 8), ("human", 60))
    work = [(k, i) for k, c in n for i in range(c)]
    with multiprocessing.Pool() as pool:
        out = pool.map(job, work, chunksize=2)
    fail = False
    for kind, words in (("bot", "normal"), ("top", "top speed"), ("slow", "if everything draws 40% slower")):
        ex = [o for w, o in zip(work, out) if w[0] == kind]
        tot = {k: sum(o[k] for o in ex) for k in ("bad", "text", "blink")}
        print("%s: fps %d-%d, typical frame %.0f ms, slowest 5%% over %.0f ms, survived 60 obstacles: %d/%d" % (
            words, min(o["fps"] for o in ex), max(o["fps"] for o in ex), statistics.median(o["mid"] for o in ex),
            statistics.median(o["slow"] for o in ex), sum(o["passed"] >= 60 for o in ex), len(ex)))
        print("   frames with leftovers, wrong text, skater blinks:", tot, "most wrong pixels:", max(o["worst"] for o in ex))
        print("   coins and longest chain, middle run:", *[statistics.median(o[k] for o in ex) for k in ("coins", "chain")])
        names = set().union(*[o["names"] for o in ex]) - {""}
        print("   tricks landed on screen: %d of 15" % len(names))
        fail |= len(names) < 15 and kind != "slow"
        w = max(ex, key=lambda o: o["worst"])
        if w["why"]:
            print("   worst:", w["why"])
        fail |= tot["text"] > 0 or tot["blink"] > 0 or max(o["worst"] for o in ex) > 40 or any(o["passed"] < 60 for o in ex)
    hu = [o for w, o in zip(work, out) if w[0] == "human"]
    for k in ("passed", "points", "coins", "chain"):
        q = sorted(o[k] for o in hu)
        print("human-like bot,", k, "median", statistics.median(q), "quartiles", q[len(q) // 4], q[len(q) * 3 // 4])
    try:
        run(1, held=True, check=False)
        print("held key at game over: RESTARTED BY ITSELF")
        fail = True
    except TimeoutError:
        print("held key at game over: waits, good")
    print("FAIL" if fail else "PASS")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
