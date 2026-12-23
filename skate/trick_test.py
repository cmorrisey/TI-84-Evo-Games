"""Presses exact buttons at exact times and checks what the game calls it.

usage: python3 skate/trick_test.py            (needs Pillow)
"""
import sys
import sim

E, U, D, L, R = 105, 25, 34, 24, 26


def hold(start, key, ms):
    """A held key reports again after 450 ms, then every 100."""
    return [(start, key)] + [(start + t, key) for t in range(450, ms, 100)]


# name: (button presses, what should happen, starts with a ledge?)
CASES = {
    "plain jump": ([(500, E)], ""),
    "kickflip, then a plain jump": ([(500, E), (600, L), (1700, E)], "KICKFLIP 1 > LOST 0"),
    "left to right": ([(500, E), (560, L), (700, R)], "KICKFLIP 1 > 360 FLIP 2"),
    "right to left": ([(500, E), (560, R), (700, L)], "HEELFLIP 1 > LASER FLIP 2"),
    "up to down": ([(500, E), (560, U), (700, D)], "SHOVE-IT 1 > 360 SPIN 2"),
    "down to up": ([(500, E), (560, D), (700, U)], "INDY GRAB 1 > CHRIST AIR 2"),
    "flick after a short trick ended": ([(500, E), (540, D), (850, U)], "INDY GRAB 1 > CHRIST AIR 2"),
    "too slow for a flick": ([(500, E), (560, L), (930, R)], "KICKFLIP 1 > HEELFLIP 2"),
    "flick started too late": ([(500, E), (800, L), (950, R)], "KICKFLIP 1 > 360 FLIP 2 > BAIL 0"),
    "two tricks in one jump": ([(500, E), (540, L), (800, U)], "KICKFLIP 1 > SHOVE-IT 2"),
    "manual held too long": (hold(500, D, 4000), "MANUAL 1 > BAIL 0"),
    "manual, nose manual, nollie": (hold(500, D, 700) + hold(1300, U, 600) + [(1900, E)],
                                    "MANUAL 1 > NOSE MANUAL 2 > NOLLIE 3"),
    "no repeats on one stretch": ([(500, L), (1000, R), (1600, L)], "REVERT 1 > POWERSLIDE 2"),
    "manual pressed just before landing": ([(500, E), (560, L), (1220, D)], "KICKFLIP 1 > MANUAL 2"),
    "still holding down on landing": ([(500, E)] + hold(600, D, 2000), "INDY GRAB 1 > MANUAL 2"),
    "ledge tricks": ([(2750, E), (3650, D), (3850, U), (4050, L)],
                     "GRIND 1 > 5-0 GRIND 2 > NOSEGRIND 3 > BOARDSLIDE 4", True),
    "nollie off a ledge": ([(2750, E), (3650, U), (3900, E)], "GRIND 1 > NOSEGRIND 2 > NOLLIE 3", True),
}


def play(source, presses, ledge):
    first = "last = [430, LEDGE, True]" if ledge else "last = [2500, 0, True]"
    for a, b in (("last = [330, 0, True]", first),
                 ("def shout(what, chain):", "def shout(what, chain):\n  LOG(what, chain)"),
                 ('label[4] = "CHAIN LOST"', 'label[4] = "CHAIN LOST"; LOG("LOST", 0)'),
                 ('stamp("SKBAIL", SX, iy - SH)\n', 'stamp("SKBAIL", SX, iy - SH); LOG("BAIL", passed)\n')):
        assert source.count(a) == 1, a
        source = source.replace(a, b)
    sim.SRC, sim.LINES[:] = source, source.splitlines()
    log = []
    sim.run(1, script=presses, log=log)
    return log


def main():
    source, wrong = sim.SRC, 0
    for name, (presses, want, *ledge) in CASES.items():
        log = play(source, presses, bool(ledge))
        # Nobody jumps the next obstacle, so every run ends in one more bail.
        got = " > ".join(log if want.endswith("BAIL 0") else log[:-1])
        wrong += got != want
        print("ok  " if got == want else "BAD ", name, "" if got == want else "wanted %s, got %s" % (want, got))
    print("FAIL" if wrong else "PASS")
    sys.exit(wrong > 0)


if __name__ == "__main__":
    main()
