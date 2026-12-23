"""Runs the real FLAPPY.py against fake TI modules with a bot at the controls.

usage: python3 tests/sim.py            (needs Pillow)

The fake modules copy what a real TI-84 Evo was measured doing: each draw
call costs about 8 ms whatever its size, set_color included, and a rectangle
that runs past the bottom of the screen is silently not drawn.

Pictures that would hang off the screen stop the test, because nobody has
documented what drawImage does with them.

Checks: every finished frame matches a perfect from-scratch drawing, the bird
is never missing between calls, no draw call is dropped, the gaps are always
beatable, and prints how a sloppy human-like player scores.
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
    w, h, pal, px, clear = make_images.parse(pathlib.Path(HERE, "..", "images", name + ".8xv2").read_bytes())
    rgb = [((c >> 11) << 3, (c >> 5 & 63) << 2, (c & 31) << 3) for c in pal]
    im = Image.new("RGBA", (w, h))
    im.putdata([rgb[i] + (0 if clear and i == 0 else 255,) for i in px])
    return im


PICS = {f.stem: load(f.stem) for f in pathlib.Path(HERE, "..", "images").glob("*.8xv2")}
# Measured on a real Evo, where the last version ran at 28 fps.
COST = dict(color=7.3, fill=8.3, clear=8.3, text=6.7, image=9.3, pipe=11.6, edge=9.9, key=0.2)
LOGIC = 2.5                   # ms of plain Python per frame, set to match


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
                b.text((x0 + i * 10, 208 - 18 - GY), ch, fill=G["INK"], font_size=15)
        BARS[score, best] = bar
    return BARS[score, best]


REACT = 250                   # ms for the human-like bot


def run(seed, goal, human=False, top=False, cost=COST, film=None, check=True, held=False):
    img = Image.new("RGB", (320, 210), "white")
    d = ImageDraw.Draw(img)
    rng = random.Random(seed + 999)
    s = dict(c=(0, 0, 0), t=5000.0, keys=0, printed=[], bad=0, dropped=0, blink=0, text=0, starts=[],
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

    def bird_whole():
        """Between any two calls the bird must be on screen, all of it."""
        f = play_locals(3)
        if not (check and f and f.f_locals.get("frames")):
            return
        L = f.f_locals
        x = G["BX"]
        for y in {L["iy"], L["old"]}:
            if all(img.getpixel((x + i, y + j)) != G["SKY"] for i in (8, 12) for j in (5, 10, 15)):
                return
        s["blink"] += 1

    def native_fill(x, y, w, h):
        tick("fill")
        rect(x, y - 30, w, h, s["c"])
        bird_whole()

    def draw_image(name, x, y):
        pic = PICS[name]
        tick({"P": "pipe", "E": "edge"}.get(name[0], "image"))
        assert x >= 0 and y >= 30 and x + pic.width <= 320 and y - 30 + pic.height <= 210, (name, x, y)
        img.paste(pic, (x, y - 30), pic)
        snap()
        bird_whole()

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
        GY, PW = G["GY"], G["PW"]
        want = Image.new("RGB", (320, GY), G["SKY"])
        got = img.crop((0, 0, 320, GY))
        for x, n, _ in L["pipes"]:
            pic = PICS["PIPE%d" % n]
            if x >= 0:
                if x + PW + G["PAD"] <= 320:
                    want.paste(pic, (x, 0), pic)
                elif x + G["EDGE"] <= 320:
                    # Coming in: left part, then its last column stretched
                    e = PICS["EDGE%d" % n]
                    want.paste(e, (x, 0), e)
                    last = e.crop((e.width - 1, 0, e.width, GY))
                    for i in range(x + e.width, min(320, x + PW)):
                        want.paste(last, (i, 0), last)
            elif x + PW - 2 > 0:
                # Leaving: whatever is left must reach exactly this far.
                edge = x + PW - 2
                row = [got.getpixel((i, 3)) != G["SKY"] for i in range(40)]
                if any(row[edge:]) or not all(row[min(3, edge):edge]):
                    s["bad"] += 1
                    s.setdefault("why", ("leaving", x, row))
                box = [0, 0, edge - 1, GY]
                ImageDraw.Draw(want).rectangle(box, fill="white")
                ImageDraw.Draw(got).rectangle(box, fill="white")
        x, y = G["BX"], L["iy"]
        bird = PICS["BIRDKO"].convert("RGB")
        for name, top in (("BIRDFALL", 12), ("BIRDRISE", 0)):
            pic = PICS[name].crop((0, top, 24, top + 20)).convert("RGB")
            if not ImageChops.difference(pic, got.crop((x, y, x + 24, y + 20))).getbbox():
                bird = pic
        want.paste(bird, (x, y))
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
            s["t"] += LOGIC
            if check:
                compare(L)
        if L["score"] >= goal:
            return 45
        if held and L["score"] >= 2:
            return 0              # let it crash
        ahead = min((p for p in L["pipes"] if p[0] + G["PW"] > G["BX"] - 1), key=lambda p: p[0])
        if human and ahead[1:2] + [id(ahead)] != s.get("target"):
            # People need a moment to take in the next gap.
            s.setdefault("noticed", s["t"] + REACT)
            if s["t"] >= s["noticed"]:
                s["target"] = ahead[1:2] + [id(ahead)]
                s["limit"] = G["TOPS"][ahead[1]] + G["GAP"]
                del s["noticed"]
        limit = s.get("limit", 120) if human else G["TOPS"][ahead[1]] + G["GAP"]
        if ahead[0] > 250:
            limit = min(limit, 120)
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
    src = SRC
    if top:                     # full speed from the second pipe on
        src = src.replace("RAMP_FROM = 30", "RAMP_FROM = 0").replace("RAMP_TO = 125", "RAMP_TO = 1")
        assert src != SRC
    G = {"__name__": "__main__", "print": lambda *a: s["printed"].append(a)}
    try:
        exec(compile(src, "FLAPPY.py", "exec"), G)
    finally:
        sys.modules["time"] = real
    s["score"], s["fps"] = s["printed"][0][1], s["printed"][1][1]
    return s


KEEP = ("score", "fps", "bad", "text", "dropped", "blink", "most", "why", "t")


def job(a):
    kind, seed = a
    cost = dict(COST, pipe=18, edge=15) if kind == "slow" else COST
    s = run(seed, 80 if kind == "human" else 60, human=kind == "human", top=kind == "top", check=kind != "human", cost=cost)
    out = {k: s.get(k) for k in KEEP}
    out["slow"] = sorted(s["dts"])[int(len(s["dts"]) * .95)] if s["dts"] else 0
    out["mid"] = statistics.median(s["dts"]) if s["dts"] else 0
    return out


def main():
    work = [(k, i) for k, n in (("bot", 12), ("top", 12), ("slow", 12), ("human", 60)) for i in range(n)]
    with multiprocessing.Pool() as pool:
        out = pool.map(job, work, chunksize=4)
    fail = False
    for kind, ex in (("normal", out[:12]), ("top speed", out[12:24]), ("if pipe pictures take 18 ms", out[24:36])):
        print("%s: fps %d-%d, typical frame %.0f ms, slowest 5%% over %.0f ms, expert bot reached 60: %d/12" % (
            kind, min(o["fps"] for o in ex), max(o["fps"] for o in ex), statistics.median(o["mid"] for o in ex),
            statistics.median(o["slow"] for o in ex), sum(o["score"] >= 60 for o in ex)))
        totals = {k: sum(o[k] for o in ex) for k in ("bad", "text", "dropped", "blink")}
        print("   wrong frames, wrong text, dropped calls, bird blinks:", totals, next((o["why"] for o in ex if o["why"]), ""))
        fail |= any(totals.values()) or any(o["score"] < 60 for o in ex)
    sc = sorted(o["score"] for o in out[36:])
    print("sloppy player: median", statistics.median(sc), "mean %.1f" % statistics.mean(sc),
          "quartiles", sc[len(sc) // 4], sc[len(sc) * 3 // 4])
    try:
        run(1, 60, human=True, check=False, held=True)
        print("held key at game over: RESTARTED BY ITSELF")
        fail = True
    except TimeoutError:
        print("held key at game over: waits, good")
    print("FAIL" if fail else "PASS")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
