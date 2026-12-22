"""Runs the real FLAPPY.py against fake TI modules with a bot at the controls.

usage: python3 tests/sim.py            (needs Pillow)
Checks, at several draw speeds and pipe detail levels:
the game is winnable, no stale pixels get left behind, and quitting works.
"""
import multiprocessing, os, random, sys, types
from PIL import Image, ImageDraw, PngImagePlugin

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.environ.get("GAME") or os.path.join(HERE, "..", "FLAPPY.py")).read()
LINES = SRC.splitlines()


class Quit(Exception):
    pass


def run(call_ms, detail, seed, goal, bot=True, shot=None):
    img = Image.new("RGB", (320, 210), "white")
    d = ImageDraw.Draw(img)
    s = dict(c=(0, 0, 0), t=5000.0, calls=0, keys=0, printed=[], stored=None, bad=0)

    def tick():
        s["t"] += call_ms
        s["calls"] += 1

    def fill_rect(x, y, w, h):
        tick()
        assert w >= 2 and h >= 2, ("tiny rect", x, y, w, h)
        a, b = 1, -1   # the Evo fills only the interior
        if w + b >= a and h + b >= a:
            d.rectangle([x + a, y + a, x + w + b, y + h + b], fill=s["c"])

    def set_color(r, g, b):
        tick()
        s["c"] = (r, g, b)

    def draw_text(x, y, t):
        tick()
        d.text((x, y - 11), t, fill=s["c"])

    def find_play():
        f = sys._getframe(2)
        s["line"] = f.f_lineno
        return f.f_locals if f.f_code.co_name == "play" else None

    def check(L):
        """Screen must match a from-scratch drawing (sky/pipe columns)."""
        px = img.load()
        for p in L["pipes"]:
            if 0 <= p[0] < 286 and not BX - 40 < p[0] < BX + 28:
                for xx in range(p[0] + 2 if detail else 999, p[0] + PW - 1, 3):
                    for yy in (p[1] - 7, p[1] - 3, p[2] + 3, p[2] + 7):
                        s["bad"] += px[xx, yy] != G["LIP"]
            for edge, want in ((p[0] - 3, G["SKY"]), (p[0] + 16, G["PIPE"]), (p[0] + PW + 3, G["SKY"])):
                if 0 <= edge < 320 and not BX - 3 < edge < BX + 28:
                    for yy in list(range(2, p[1] - 14, 7)) + list(range(p[2] + 14, 184, 7)):
                        if px[edge, yy] != want:
                            s["bad"] += 1
                            s.setdefault("why", ("edge", edge, yy, L["iy"], [list(p) for p in L["pipes"]], px[edge, yy]))
        # around the bird only sky is allowed inside the gap
        for xx in range(BX, BX + 22, 3):
            near = [p for p in L["pipes"] if p[0] < BX + 30 and p[0] + PW > BX - 6]
            lo, hi = (near[0][1] + 2, near[0][2] - 2) if near else (2, 184)
            for yy in range(lo, hi):
                if not L["iy"] - 2 <= yy <= L["iy"] + 16 and px[xx, yy] != G["SKY"]:
                    s["bad"] += 1
                    s.setdefault("why", ("gap", xx, yy, L["iy"], L["old"] if "old" in L else None, [list(p) for p in L["pipes"]], px[xx, yy]))

    def get_key(mode):
        tick()
        L = find_play()
        if L is None or "dt" not in L:                       # menus: tap, release, tap
            s["keys"] += 1
            if s["keys"] % 3:
                return 0
            return 45 if s.get("over") else 105
        s["over"] = True
        # the screen is only complete at this line, and only changes once a frame
        if "# frame done" in LINES[s["line"] - 1] and s.get("seen") != L["frames"]:
            s["seen"] = L["frames"]
            check(L)
        if shot and L["score"] == 6 and L["p1"][0] in range(150, 200):
            img.resize((960, 630), 0).save(shot)
        if L["score"] >= goal:
            return 45
        if not bot:
            return 0
        nxt = min((p for p in L["pipes"] if p[0] + PW > BX - 2), key=lambda p: p[0])
        v, dt = L["vy"], L["dt"]
        # flap if one more frame of falling would touch the lower pipe
        if L["iy"] + 14 + v * 1.2 * dt + 375 * dt * dt > nxt[2] - 2 and v > -60:
            return 0 if L.get("last_key") else 25
        return 0

    td = types.ModuleType("ti_draw")
    td.__dict__.update(fill_rect=fill_rect, set_color=set_color, draw_text=draw_text, clear=lambda: d.rectangle([0, 0, 320, 210], fill="white"))
    ts = types.ModuleType("ti_system")

    def recall(n):
        raise Exception("no list")
    ts.__dict__.update(get_key=get_key, disp_clr=lambda: None, recall_list=recall, store_list=lambda n, l: s.update(stored=(n, l)))
    tm = types.ModuleType("time")
    tm.monotonic = lambda: s["t"] / 1000

    def sleep(x):
        assert x >= 0
        s["t"] += x * 1000
    tm.sleep = sleep
    sys.modules.update(ti_draw=td, ti_system=ts)
    real = sys.modules["time"]
    sys.modules["time"] = tm
    random.seed(seed)
    G = {"__name__": "__main__", "print": lambda *a: s["printed"].append(a)}
    BX, PW = 70, 34
    try:
        exec(compile(SRC.replace("detail = pick_detail()", "detail = %d" % detail), "FLAPPY.py", "exec"), G)
    finally:
        sys.modules["time"] = real
    return s


def job(a):
    detail, call_ms, seed = a
    shot = os.environ.get("SHOT")
    s = run(call_ms, detail, seed, 40, shot=shot and seed == 0 and "%s%d.png" % (shot, detail))
    return s["printed"][0][1], s["bad"], s["printed"][1][1], s.get("why")


def main():
    fail = 0
    # (pipe detail, ms per TI call): each detail level at speeds it is meant for
    combos = [(0, 1.3), (0, 2.0), (0, 3.0), (1, 0.7), (1, 1.3), (2, 0.3), (2, 0.7)]
    with multiprocessing.Pool() as pool:
        out = pool.map(job, [(r, c, n) for r, c in combos for n in range(12)], chunksize=1)
    for i, (detail, call_ms) in enumerate(combos):
        part = out[i * 12:i * 12 + 12]
        wins = sum(p[0] >= 40 for p in part)
        bad = sum(p[1] for p in part)
        fps = [p[2] for p in part]
        print("detail", detail, "ms/call", call_ms, "fps", min(fps), "-", max(fps),
              "reached 40:", wins, "/ 12  stale pixels:", bad)
        if bad or wins < 12:
            print("   scores", [p[0] for p in part], "first stale:", next((p[3] for p in part if p[3]), None))
        fail += bad > 0 or wins < 10
    s = run(0.3, 2, 1, 5, bot=False)
    print("no input: score", s["printed"][0][1], "(should die early)")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
