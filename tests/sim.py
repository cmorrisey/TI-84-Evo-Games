"""Runs the real FLAPPY.py against fake TI modules with a bot at the controls.

usage: python3 tests/sim.py            (needs Pillow)

The fake modules copy what a real TI-84 Evo was measured doing: each draw
call costs about 8 ms whatever its size, set_color included, and a rectangle
that runs past the bottom of the screen is silently not drawn.

Checks: every finished frame matches a perfect from-scratch drawing pixel for
pixel, the bird never blinks out mid-frame, no draw call is dropped, the gaps
are always beatable, and prints how a sloppy human-like player scores.
"""
import multiprocessing, os, pathlib, random, statistics, sys, types
from PIL import Image, ImageChops, ImageDraw, PngImagePlugin

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.environ.get("GAME") or os.path.join(HERE, "..", "FLAPPY.py")
SRC = open(GAME).read()
LINES = SRC.splitlines()
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import make_images


def load(name):
    w, h, pal, px, _ = make_images.parse(pathlib.Path(HERE, "..", "images", name + ".8xv2").read_bytes())
    rgb = [((c >> 11) << 3, (c >> 5 & 63) << 2, (c & 31) << 3) for c in pal]
    im = Image.new("RGB", (w, h))
    im.putdata([rgb[i] for i in px])
    return im


PICS = {n: load(n) for n in ("BIRDUP", "BIRDDN", "BIRDKO")}
NEW = "SLOTS" in SRC          # older versions scroll the pipes instead
COST = dict(color=7.46, fill=9.1, clear=9.1, text=9.0, image=9.1, key=0.12)


BARS = {}


def score_bar(G, score, best):
    """What the bottom of the screen should look like, drawn from scratch."""
    if (score, best) not in BARS:
        GY = G["GY"]
        bar = Image.new("RGB", (320, 210 - GY), G["DIRT"])
        b = ImageDraw.Draw(bar)
        b.rectangle([0, 0, 319, 3], fill=G["GRASS"])
        for x0, words in ((8, "Score %d" % score), (212, "Best %d" % best)):
            for i, ch in enumerate(words):
                b.text((x0 + i * 10, 208 - 18 - GY), ch, fill=(0, 0, 0), font_size=15)
        BARS[score, best] = bar
    return BARS[score, best]


def run(seed, goal, human=False, cost=COST, film=None, check=True, images=True, pen_bug=False, held=False):
    img = Image.new("RGB", (320, 210), "white")
    d = ImageDraw.Draw(img)
    rng = random.Random(seed + 999)
    s = dict(c=(0, 0, 0), t=5000.0, keys=0, printed=[], bad=0, dropped=0, blink=0, text=0, starts=[], pen_bug=pen_bug,
             over=False, seen=0, aim=0, calls=0, most=0, dts=[])

    def play_locals(depth):
        f = sys._getframe(depth)
        while f and f.f_code.co_name != "play":
            f = f.f_back
        return f

    def tick(kind):
        s["t"] += cost[kind]
        s["calls"] += kind != "key"

    def snap():
        if film is not None:
            film.append((s["t"], img.copy()))

    def rect(x, y, w, h, c):
        """Exactly x..x+w-1, y..y+h-1; dropped if it leaves the screen."""
        if x < -1 or y < -1 or x + w > 321 or y + h > 210:
            s["dropped"] += 1
        elif w > 0 and h > 0:
            d.rectangle([x, y, x + w - 1, y + h - 1], fill=c)
        snap()

    def solid(L):
        """How much of the bird's box is showing something other than sky."""
        x, y = L["ix"], L["iy"]
        return sum(img.getpixel((x + i, y + j)) != G["SKY"] for i in (8, 12) for j in (5, 8, 11))

    def native_fill(x, y, w, h):
        tick("fill")
        rect(x, y - 30, w, h, s["c"])
        f = play_locals(2)
        if check and f and f.f_locals.get("frames") and "fresh" in f.f_locals:
            if solid(f.f_locals) < 6:
                s["blink"] += 1      # the bird must be whole after every wipe

    def draw_image(name, x, y):
        tick("image")
        if not images:
            raise OSError("no image")
        assert 0 <= x <= 296 and 30 <= y <= 224, (x, y)
        img.paste(PICS[name], (x, y - 30))
        if s["pen_bug"]:
            s["c"] = (255, 0, 255)
        snap()

    def fill_rect(x, y, w, h):
        tick("fill")
        assert w >= 2 and h >= 2
        rect(x + 1, y + 1, w - 1, h - 1, s["c"])

    def clear_rect(x, y, w, h):
        tick("clear")
        rect(x + 1, y + 1, w - 1, h - 1, (255, 255, 255))

    def set_color(r, g, b):
        tick("color")
        s["c"] = (r, g, b)

    def draw_text(x, y, t):
        tick("text")
        for i, ch in enumerate(t):
            d.text((x + i * 10, y - 18), ch, fill=s["c"], font_size=15)
        snap()

    def compare(L):
        """The play area must equal a from-scratch drawing of the game state."""
        want = Image.new("RGB", (320, G["GY"]), G["SKY"])
        w = ImageDraw.Draw(want)
        got = img.crop((0, 0, 320, G["GY"]))
        PW, LH, GY = G["PW"], G["LH"], G["GY"]
        for p in L["pipes"]:
            if not p:
                continue
            if p is L["fresh"]:       # half painted on purpose, far from the bird
                box = [p[0], 0, p[0] + PW - 1, GY]
                w.rectangle(box, fill="white")
                ImageDraw.Draw(got).rectangle(box, fill="white")
                continue
            for a, b, c in ((0, p[1] - LH, "PIPE"), (p[1] - LH, p[1], "LIP"),
                            (p[2], p[2] + LH, "LIP"), (p[2] + LH, GY, "PIPE")):
                w.rectangle([p[0], a, p[0] + PW - 1, b - 1], fill=G[c])
        x, y = L["ix"], L["iy"]
        if G["pics"]:
            want.paste(PICS["BIRDDN" if L["vy"] < 0 else "BIRDUP"], (x, y))
        else:
            w.rectangle([x, y, x + G["BW"] - 1, y + G["BH"] - 1], fill=G["BIRD"])
            w.rectangle([x + 15, y + 3, x + 19, y + 7], fill=G["SKY"])
        if not L["jobs"]:             # score bar: text must match, nothing left over
            bar = score_bar(G, L["score"], L["best"])
            if ImageChops.difference(bar, img.crop((0, GY, 320, 210))).getbbox():
                s["text"] += 1
        if ImageChops.difference(want, got).getbbox():
            s["bad"] += 1
            s.setdefault("why", (L["frames"], x, y, ImageChops.difference(want, got).getbbox()))

    def get_key(mode):
        tick("key")
        f = play_locals(2)
        if not f or "dt" not in f.f_locals:      # menus: let go, let go, tap
            if held and s["over"]:
                # key never let go: 0.45 s to the first repeat, then every 0.1 s
                s["starts"].append(s["t"])
                if s["t"] - s["starts"][0] > 20000:
                    raise TimeoutError
                if s["t"] >= s.setdefault("next", s["t"] + 450):
                    s["next"] = s["t"] + 100
                    return 105
                return 0
            s["keys"] += 1
            if s["keys"] % 4000:
                return 0
            return 45 if s["over"] else 105
        L = f.f_locals
        if "# frame done" in LINES[f.f_lineno - 1] and s["seen"] != L["frames"]:
            s["seen"] = L["frames"]
            s["dts"].append(s["t"] - s.get("last", s["t"]))
            s["last"] = s["t"]
            s["most"] = max(s["most"], s["calls"])
            s["calls"] = 0
            if NEW and check:
                compare(L)
        if L["score"] >= goal:
            return 45
        if NEW:
            p = L["pipes"][L["ahead"]]
            limit = p[2] if p else 120
        else:
            q = [p for p in L["pipes"] if p[0] + G["PW"] > G["BX"] - 2]
            limit = min(q, key=lambda p: p[0])[2]
        BH = G["BH"]
        dt, v = L["dt"], L["vy"]
        g = G["GRAVITY"]
        if human:
            # aims a bit above the lower lip, misjudging by a few pixels each flap
            low = L["iy"] + BH + v * 0.03
            if low > limit - 14 + s["aim"] and v > -40:
                s["aim"] = rng.gauss(0, float(os.environ.get("SLOPPY", 5)))
                return 25
            return 0
        if L["iy"] + BH + v * 1.6 * dt + g * dt * dt > limit - 2 and v > -50:
            return 25
        return 0

    td = types.ModuleType("ti_draw")
    td.__dict__.update(fill_rect=fill_rect, clear_rect=clear_rect, set_color=set_color,
                       draw_text=draw_text, clear=lambda: None)
    tg = types.ModuleType("ti_graphics")
    tg.fillRect, tg.drawImage = native_fill, draw_image
    tg.getPixel = lambda x, y: img.getpixel((x, y - 30))
    ts = types.ModuleType("ti_system")

    def recall(n):
        return [7.0]

    def disp_clr():
        s["over"] = s["seen"] > 0
    ts.__dict__.update(get_key=get_key, disp_clr=disp_clr, recall_list=recall,
                       store_list=lambda n, l: None)
    tm = types.ModuleType("time")
    WRAP = 1 << 29                          # starts just before it wraps
    tm.ticks_ms = lambda: (int(s["t"]) + WRAP - 9000) % WRAP
    tm.ticks_diff = lambda a, b: (a - b + WRAP // 2) % WRAP - WRAP // 2
    tm.monotonic = lambda: s["t"] / 1000

    def sleep(x):
        s["t"] += x * 1000
        if s["seen"]:
            s["over"] = True
    tm.sleep = sleep
    sys.modules.update(ti_draw=td, ti_system=ts, ti_graphics=tg)
    real = sys.modules["time"]
    sys.modules["time"] = tm
    random.seed(seed)
    G = {"__name__": "__main__", "print": lambda *a: s["printed"].append(a)}
    try:
        exec(compile(SRC, "FLAPPY.py", "exec"), G)
    finally:
        sys.modules["time"] = real
    s["score"], s["fps"] = s["printed"][0][1], s["printed"][1][1]
    return s


KEEP = ("score", "fps", "bad", "text", "dropped", "blink", "most", "why", "t")


def job(a):
    kind, seed = a
    s = run(seed, 60 if kind != "human" else 80, human=kind == "human", check=kind != "human", images=kind != "plain", pen_bug=kind == "images" and seed % 6 == 5)
    out = {k: s.get(k) for k in KEEP}
    out["slow"] = sorted(s["dts"])[int(len(s["dts"]) * .95)] if s["dts"] else 0
    out["mid"] = statistics.median(s["dts"]) if s["dts"] else 0
    return out


def main():
    n = {"images": 24, "plain": 24, "human": 120}
    work = [(k, i) for k in n for i in range(n[k])]
    with multiprocessing.Pool() as pool:
        out = pool.map(job, work, chunksize=4)
    fail = False
    for kind, ex in (("images", out[:24]), ("plain", out[24:48])):
        print("%s: fps %d-%d, typical frame %.0f ms, slowest 5%% over %.0f ms, expert bot reached 60: %d/24" % (
            kind, min(o["fps"] for o in ex), max(o["fps"] for o in ex), statistics.median(o["mid"] for o in ex),
            statistics.median(o["slow"] for o in ex), sum(o["score"] >= 60 for o in ex)))
        totals = {k: sum(o[k] for o in ex) for k in ("bad", "text", "dropped", "blink")}
        print("   wrong frames, wrong text, dropped calls, bird blinks:", totals, next((o["why"] for o in ex if o["why"]), ""))
        # without the images it runs at half speed, so only the drawing must be right
        fail |= any(totals.values()) or (kind == "images" and any(o["score"] < 60 for o in ex))
    sc = sorted(o["score"] for o in out[48:])
    print("sloppy player: median", statistics.median(sc), "mean %.1f" % statistics.mean(sc),
          "quartiles", sc[len(sc) // 4], sc[len(sc) * 3 // 4])
    try:
        run(1, 60, human=True, check=False, held=True)
        print("held key at game over: RESTARTED BY ITSELF")
        fail = True
    except TimeoutError:
        print("held key at game over: waits, good")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
