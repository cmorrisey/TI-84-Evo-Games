# SKATE for the TI-84 Evo (Python App)
# ENTER = jump.  ARROWS = tricks, in the air, on the ground and on
# ledges. Tap one arrow and flick to the opposite one for a big trick.
# Any arrow on the title shows the list.  CLEAR = quit.
# DEL on the title = speed test.
#
# Every trick, grind and coin adds one to your chain, and the chain
# multiplies your points. It carries over from jump to jump, but a plain
# jump with nothing in it loses it. Land in the middle of a trick, or
# hold a manual too long, and you bail. A chain of 20 is TANK MODE.
#
# Needs the 31 SK... images, sent to ARCHIVE. See PLAYBOOK.md for why it
# draws the way it does: every drawing call takes about 8 to 11 ms, so
# a frame is one picture for the skater and one per obstacle, and each
# picture carries the strips of wall that wipe its own trail.
from ti_draw import *
from ti_system import *
from random import randint
import ti_graphics as gr
import time

# ---- EASY STUFF TO CHANGE ----
NAME = "TANK"
TITLE = "PRO SKATER"
GRAVITY = 600   # pull down, pixels/sec/sec
OLLIE = -230    # jump speed, pixels/sec
SPEED = 110     # rolling speed at the start, pixels/sec
MAXSPEED = 180  # top speed, never over 200 (see LONGEST)
RAMP_FROM = 8   # obstacles passed before it starts to speed up
RAMP_TO = 60    # obstacles passed when it hits top speed
COIN_PTS = 100  # what a coin is worth, before the chain
TOPCHAIN = 20   # highest multiplier, turns on TANK MODE
FLICK = 340     # ms after an arrow that the opposite one still counts
WOBBLE = 1300   # ms on two wheels before it gets shaky
TIPOVER = 2000  # ms on two wheels before you fall

ENTER = 105
UP = 25
DOWN = 34
LEFT = 24
RIGHT = 26
OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}
# In the air. key: (name, milliseconds, points, pictures)
AIR = {
  LEFT: ("KICKFLIP", 360, 100, ("SKFLIP1", "SKFLIP2", "SKHEEL")),
  RIGHT: ("HEELFLIP", 360, 100, ("SKHEEL", "SKFLIP2", "SKFLIP1")),
  UP: ("SHOVE-IT", 300, 80, ("SKSHOVE", "SKHOVER", "SKSHOVE")),
  DOWN: ("INDY GRAB", 260, 60, ("SKGRAB",)),
}
# The same, for the first arrow of a flick to the opposite one.
BIG = {
  LEFT: ("360 FLIP", 540, 250, ("SKTRE1", "SKFLIP2", "SKTRE2", "SKFLIP1")),
  RIGHT: ("LASER FLIP", 540, 250, ("SKTRE2", "SKSHOVE", "SKTRE1", "SKHEEL")),
  UP: ("360 SPIN", 500, 200, ("SKSPIN", "SKSPIN2", "SKSPIN3")),
  DOWN: ("CHRIST AIR", 560, 300, ("SKXAIR",)),
}
# Rolling. 0 milliseconds = lasts while you hold the arrow.
STREET = {
  LEFT: ("REVERT", 360, 60, ("SKREV1", "SKREV2", "SKREV3")),
  RIGHT: ("POWERSLIDE", 400, 60, ("SKSLIDE",)),
  UP: ("NOSE MANUAL", 0, 40, ("SKNOSE", "SKNOSEW")),
  DOWN: ("MANUAL", 0, 40, ("SKMAN", "SKMANW")),
}
# On a ledge. These last until you leave it.
RAIL = {
  LEFT: ("BOARDSLIDE", 0, 60, ("SKSLIDE",)),
  RIGHT: ("BOARDSLIDE", 0, 60, ("SKSLIDE",)),
  UP: ("NOSEGRIND", 0, 60, ("SKNOSE",)),
  DOWN: ("5-0 GRIND", 0, 60, ("SKMAN",)),
}
NOLLIE = 50     # points for jumping out of a nose manual
# ------------------------------

# These are built into the images (skate/make_images.py)
WALL = (208, 204, 200)
SW = 32         # skater size
SH = 36
TRAIL = 12      # rows of wall above and below the skater
PAD = 9         # columns of wall behind an obstacle
EDGE = 20       # width of SKLEDGL, the left end of the ledge
NAMES = ("SKCONE", "SKHYDR", "SKLEDGE", "SKCOIN")
WIDE = (18, 18, 120, 14)
HIGH = (18, 26, 18, 14)
ROWS = (142, 134, 142, 92)      # top row of each
LEDGE = 2       # its place in the lists above
COIN = 3
GROUND = 160    # the wheels touch here
WALLTOP = 46
SX = 56         # skater's left edge, only moves up and down
MAXFALL = 250
LONGEST = 45    # ms. A longer step could outrun PAD or TRAIL
FPS = 36        # frame rate cap
ROAD = (64, 64, 72)
CURB = (232, 232, 240)
INK = (40, 32, 56)
WHITE = (255, 255, 255)
GOLD = (255, 208, 72)
CLEAR = 45
DEL = 23
TOP = 30        # ti_graphics counts rows from above the status bar


def make_clock():
  # Milliseconds since the game started. ticks_ms() wraps around, so
  # add up the differences. monotonic() alone gets coarse once the
  # calculator has been on for a day or so.
  try:
    ticks = time.ticks_ms
    diff = time.ticks_diff
    seen = [ticks(), 0]

    def clock():
      t = ticks()
      seen[1] += diff(t, seen[0])
      seen[0] = t
      return seen[1]
    clock()
    return clock
  except Exception:
    g = time.monotonic
    return lambda: int(g() * 1000)


now = make_clock()
pen = [None]    # the color set_color was last given


def col(c):
  # Even set_color takes 7 ms, so skip it when nothing would change.
  if c != pen[0]:
    pen[0] = c
    set_color(c[0], c[1], c[2])


def box(x, y, w, h):
  gr.fillRect(x, y + TOP, w, h)


def stamp(name, x, y):
  gr.drawImage(name, x, y + TOP)


def center(s, y):
  draw_text(160 - len(s) * 5, y, s)


def load_best():
  try:
    return int(recall_list("SKATE")[0])
  except Exception:
    return 0


def save_best(b):
  try:
    store_list("SKATE", [b])
  except Exception:
    pass


def wait_tap():
  # A key that is still held down reports again every 0.1 seconds, so
  # wait for a longer quiet spell before counting a press as new.
  t = now()
  while now() - t < 600:
    get_key(0)
  t = now()
  while now() - t < 200:
    if get_key(0):
      t = now()
  while True:
    k = get_key(0)
    if k:
      return k


PROBES = (    # a painted spot in each picture
  ("SKAIR", 11, 36), ("SKBACK", 129, 4), ("SKBAIL", 5, 8),
  ("SKCOIN", 9, 6), ("SKCONE", 7, 11), ("SKFLIP1", 11, 31),
  ("SKFLIP2", 21, 23), ("SKGRAB", 9, 36), ("SKGRIND", 20, 13),
  ("SKHEEL", 11, 31), ("SKHOVER", 21, 23), ("SKHYDR", 2, 14),
  ("SKLEDGE", 116, 6), ("SKLEDGL", 5, 6), ("SKLOW", 11, 36),
  ("SKMAN", 8, 14), ("SKMANW", 7, 15), ("SKNOSE", 13, 22),
  ("SKNOSEW", 25, 12), ("SKREV1", 12, 16), ("SKREV2", 19, 22),
  ("SKREV3", 12, 16), ("SKROLL", 11, 22), ("SKSHOVE", 21, 23),
  ("SKSLIDE", 5, 16), ("SKSPIN", 12, 28), ("SKSPIN2", 19, 36),
  ("SKSPIN3", 12, 28), ("SKTRE1", 20, 26), ("SKTRE2", 20, 26),
  ("SKXAIR", 29, 16),
)


def missing_images():
  # Stamp each one on plain color and look for a pixel that changed.
  gone = []
  col(WALL)
  for name, x, y in PROBES:
    a = 0 if name == "SKBACK" else 100      # it only fits at the edge
    try:
      box(a, 60, 130, 60)
      plain = gr.getPixel(a + x, 60 + y + TOP)
      stamp(name, a, 60 if a else 0)
      if gr.getPixel(a + x, 60 + y + TOP) == plain:
        gone.append(name)
    except Exception:
      gone.append(name)
  return gone


def draw_street(score, best):
  # The backdrop never changes, so it is only drawn once per run. It is
  # plain wall everywhere that something moves.
  stamp("SKBACK", 0, 0)
  col(CURB)
  box(0, GROUND, 320, 4)
  col(ROAD)
  box(0, GROUND + 4, 320, 46)
  col(WHITE)
  draw_text(8, 207, "Score " + str(score))
  draw_text(200, 207, "Best " + str(best))
  col(WALL)


def draw_skater(y, old, pose, floor, rolling, got):
  # y and old are where the wheels are now and were last frame.
  if rolling and y == old:
    stamp(pose, SX, y - SH)
    return
  if y + TRAIL <= floor and (pose != "SKAIR" or y < old or got):
    stamp(pose, SX, y - SH - TRAIL)
    return
  # Going down, or close to the ground: no wall below the wheels.
  stamp("SKLOW", SX, y - SH - TRAIL)
  if y < old:
    col(WALL)
    box(SX, y, SW, old - y)


def wipe_coin(x):
  # The skater's picture just covered the middle, so do the sides.
  for a, b in ((max(x, 0), min(x + WIDE[COIN], SX)),
               (max(x, SX + SW), x + WIDE[COIN])):
    if b > a:
      col(WALL)
      box(a, ROWS[COIN], b - a, HIGH[COIN])


def write_word(j):
  col(ROAD)
  box(j[0], j[1] - 17, j[2], 16)
  col(j[3])
  draw_text(j[0], j[1], j[4])


def draw_thing(x, old, kind):
  # Slide an obstacle from old to x, never hanging off the screen.
  w = WIDE[kind]
  y = ROWS[kind]
  if x >= 0:
    if x + w + PAD <= 320:
      if kind == LEDGE and old + w + PAD > 320:
        stamp("SKLEDGE", 320 - w - PAD, y)
      stamp(NAMES[kind], x, y)
    elif kind == LEDGE and x + EDGE <= 320:
      if old + EDGE > 320:
        stamp("SKLEDGL", 320 - EDGE, y)
      stamp("SKLEDGL", x, y)
      if x + w < 320:
        col(WALL)
        box(x + w, y, 320 - x - w, HIGH[kind])
  else:
    # Leaving: park it flush with the edge, wipe it from its right end.
    if old > 0:
      stamp(NAMES[kind], 0, y)
    a = max(0, x + w)
    if old + w > a:
      col(WALL)
      box(a, y, old + w - a, HIGH[kind])


def shout(what, chain):
  if chain == TOPCHAIN:
    return NAME + " MODE!"
  return what + " x" + str(min(chain, TOPCHAIN))


def speed_at(n):
  n = min(max(n, RAMP_FROM), RAMP_TO) - RAMP_FROM
  return SPEED + (MAXSPEED - SPEED) * n / (RAMP_TO - RAMP_FROM)


def add_next(things, last, speed, passed):
  # Puts a new obstacle a fair jump after the last one, maybe with a
  # coin, and returns it. Each is [left edge, kind, still in play].
  x = last[0] + WIDE[last[1]]
  gap = max(150, int(speed * 1.2)) + randint(0, 70)
  if last[1] == LEDGE:
    gap += 60                # room to land after jumping off it
  if passed < 2:
    kind = 0
  else:
    kind = (0, 1, LEDGE, LEDGE, 1, 0)[randint(0, 5)]
    if randint(0, 3) == 0:
      # A coin on its own, with room for one extra jump.
      gap += int(speed * 0.85)
      things.append([x + gap // 2 - 7, COIN, True])
  new = [max(x + gap, 330), kind, True]
  things.append(new)
  if kind == LEDGE and randint(0, 3):
    # Over the middle of the ledge, just too high to reach by grinding.
    things.append([new[0] + 53, COIN, True])
  return new


def play(best):
  # Returns (score, frames per second, quit?)
  key = get_key
  clock = now
  draw_street(0, best)
  curb = CURB
  score = 0
  passed = 0
  speed = SPEED
  last = [330, 0, True]
  things = [last]
  # Words on the road: [x, bottom, width, color, text, needs drawing]
  label = [8, 186, 200, GOLD, "", False]
  points = [68, 207, 90, WHITE, "0", False]
  record = [250, 207, 70, WHITE, "0", False]
  words = (label, points, record)
  job = None         # the one being drawn, a step per frame
  step = 0
  y = float(GROUND)
  iy = GROUND
  vy = 0.0
  air = False
  grind = False
  trick = None       # what the skater is doing in the air
  arrow = 0          # the key that started it
  flick = 0          # ms since then
  left = 0           # ms the trick still needs
  stunt = None       # same, on the ground or a ledge
  since = 0          # ms since it started
  alive = 0          # ms until a manual ends, unless the key is held
  used = []          # stunts already done since the last landing
  bank = False       # time to collect the points
  taps = []
  pad = 0            # an arrow pressed a bit early
  pad_ms = 0
  lastk = 0          # for telling a held key from a new press
  lastt = 0
  floor = GROUND
  chain = 0          # tricks in a row
  combo = 0          # points waiting for a clean landing
  plain = False      # this jump has nothing in it yet
  got = None         # where a coin was when it got picked up
  want = 0           # ms an early jump press stays valid
  move = 0.0
  frame_ms = 1000 // FPS
  frames = 0
  stamp("SKROLL", SX, iy - SH)
  start = clock()
  t0 = start
  while True:
    # Spend spare time watching for taps, never sleeping.
    while True:
      k = key(0)  # frame done
      if k:
        taps.append(k)
      t1 = clock()
      if t1 - t0 >= frame_ms:
        break
    ms = min(t1 - t0, LONGEST)
    dt = ms / 1000
    t0 = t1
    frames += 1

    # ---- buttons ----
    want -= ms
    pad_ms -= ms
    if pad:
      if pad_ms > 0:
        taps.insert(0, -pad)
      pad = 0
    while taps:
      k = taps.pop(0)
      if k == CLEAR:
        return score, frames * 1000 // max(1, t1 - start), True
      if k == ENTER:
        want = 160
        lastk = k
        continue
      early = k < 0          # saved from before, not a new press
      k = abs(k)
      if k not in AIR:
        continue
      if not early:
        held = k == lastk and t1 - lastt < 550
        lastk = k
        lastt = t1
        if held:             # the key repeats while it is down
          alive = max(alive, 300)
          # Still holding up or down after landing: go into a manual.
          if air or grind or stunt or STREET[k][1] or STREET[k][0] in used:
            continue
      new = None
      if not air:
        new = (RAIL if grind else STREET)[k]
        if new[0] in used:     # once each, so it just sets you down
          if stunt and not grind:
            stunt = None
            bank = True
          continue
        used.append(new[0])
        stunt = new
        since = 0
        alive = 650
      elif vy > 0 and floor - y < vy * 0.12:
        pad = k              # about to land: save it for the ground
        if not early:
          pad_ms = 220
        continue
      elif OPPOSITE[k] == arrow and flick < FLICK:
        new = trick = BIG[arrow]       # turns the small trick into this
        left = new[1] - flick
        combo -= AIR[arrow][2]
        arrow = 0
      elif trick:
        pad = k              # save it until this trick is done
        if not early:
          pad_ms = 220
        continue
      else:
        new = trick = AIR[k]
        arrow = k
        flick = 0
        left = trick[1]
      chain += 1
      plain = False
      combo += new[2]
      label[4] = shout(new[0], chain)
      label[5] = True
    if want > 0 and not air:
      want = 0
      air = True
      plain = True
      if stunt and stunt[3][0] == "SKNOSE":
        plain = False        # popped off the front: a trick by itself
        chain += 1
        combo += NOLLIE
        label[4] = shout("NOLLIE", chain)
        label[5] = True
      grind = False
      stunt = None
      vy = float(OLLIE)

    # ---- move ----
    move += speed * dt
    d = int(move)
    move -= d
    old = iy
    dead = False
    floor = GROUND
    for p in things:
      if p[1] == COIN:
        continue
      x = p[0] - d
      if x < SX + 26 and x + WIDE[p[1]] > SX + 4:
        top = GROUND - HIGH[p[1]]
        if p[1] == LEDGE and old <= top + 4:
          floor = top
        elif p[1] == LEDGE or x + WIDE[p[1]] > SX + 8:
          if old > top + 4:
            dead = True
    if not air and floor > iy:
      air = True               # rolled off the end of a ledge
      grind = False
      stunt = None
      vy = 0.0
    if air:
      y += vy * dt + GRAVITY * dt * dt / 2
      vy = min(vy + GRAVITY * dt, MAXFALL)
      flick += ms
      if trick:
        left -= ms
        if left <= 0:
          trick = None
      if y >= floor and vy > 0:
        y = float(floor)
        air = False
        vy = 0.0
        stunt = None
        arrow = 0
        used.clear()
        if trick and left > 60:
          dead = True          # landed in the middle of a trick
        elif floor != GROUND:
          grind = True
          chain += 1
          plain = False
          label[4] = shout("GRIND", chain)
          label[5] = True
        else:
          bank = True
        trick = None
    if stunt and not air:
      since += ms
      if stunt[1]:
        if since >= stunt[1]:
          stunt = None
          bank = True
      elif not grind:          # up on two wheels
        combo += ms // 6
        alive -= ms
        if since > TIPOVER:
          dead = True
        elif alive <= 0:
          stunt = None
          bank = True
    if bank and not dead:
      bank = False
      n = min(chain, TOPCHAIN)
      if combo:
        score = min(score + combo * n, 9999999)
        label[4] = "+" + str(combo * n) + "  CHAIN x" + str(n)
        label[5] = True
        points[5] = True
        combo = 0
      if plain:                # a jump with no trick
        plain = False
        if chain:
          chain = 0
          label[4] = "CHAIN LOST"
          label[5] = True
    iy = int(y)
    got = None
    for p in things:
      if (p[1] == COIN and p[2] and p[0] - d < SX + SW
          and p[0] - d + WIDE[COIN] + PAD > SX
          and iy - SH < ROWS[COIN] + HIGH[COIN] - 1 and iy > ROWS[COIN] + 1):
        got = p[0]
        p[0] = -99
        p[2] = False
        chain += 1
        plain = False
        combo += COIN_PTS
        label[4] = shout("COIN", chain)
        label[5] = True
    if grind:
      combo += ms // 8

    if air:
      pose = "SKAIR"
      if trick:
        n = len(trick[3])
        pose = trick[3][max(0, min(n - 1, (trick[1] - left) * n // trick[1]))]
    elif stunt:
      n = len(stunt[3])
      if stunt[1]:
        pose = stunt[3][min(n - 1, since * n // stunt[1])]
      else:                    # shaky: flap between the two pictures
        pose = stunt[3][n - 1 if since > WOBBLE and since // 90 % 2 else 0]
    else:
      pose = "SKGRIND" if grind else "SKROLL"

    # ---- draw: what is behind the skater, the skater, the rest ----
    waiting = True
    for p in things:
      x = p[0]
      p[0] = x - d
      if waiting and (p[0] + WIDE[p[1]] > SX + 8
                      or p[1] == COIN and x > -WIDE[COIN]):
        draw_skater(iy, old, pose, floor, not air, got is not None)
        waiting = False
        k = key(0)
        if k:
          taps.append(k)
      draw_thing(p[0], x, p[1])
      k = key(0)
      if k:
        taps.append(k)
    if waiting:
      draw_skater(iy, old, pose, floor, not air, got is not None)
    if got is not None:
      wipe_coin(got)
    if dead:
      stamp("SKBAIL", SX, iy - SH)
      points[4] = str(score)
      record[4] = str(max(score, best))
      for j in words:          # finish anything half written
        if j[5] or j is job:
          write_word(j)
      return score, frames * 1000 // max(1, clock() - start), False

    # ---- pass, recycle ----
    for p in things:
      if p[2] and p[1] != COIN and p[0] + WIDE[p[1]] <= SX:
        p[2] = False
        passed += 1
        speed = speed_at(passed)
        score += 10
        points[5] = True
    while things[0][0] <= -WIDE[things[0][1]]:
      things.pop(0)
    if last[0] < 320:
      last = add_next(things, last, speed, passed)

    # ---- words, a step at a time so no frame runs long ----
    if score > best:
      best = score
      record[5] = True
    if job:
      if step == 0:
        col(ROAD)
        box(job[0], job[1] - 17, job[2], 16)
      elif step == 1:
        col(job[3])
      else:
        col(job[3])
        draw_text(job[0], job[1], job[4])
        job = None
      step += 1
    else:
      for j in words:
        if j[5]:
          j[5] = False
          if j is points:
            j[4] = str(score)
          elif j is record:
            j[4] = str(best)
          job = j
          step = 0
          col(ROAD)
          break
      else:
        # Nothing to write: a good time to change the curb.
        c = GOLD if chain >= TOPCHAIN else CURB
        if c != curb:
          if pen[0] != c:
            col(c)
          else:
            box(0, GROUND, 320, 4)
            curb = c
        elif pen[0] != WALL:
          col(WALL)


def panel(lines, y):
  h = len(lines) * 19 + 8
  col(INK)
  box(48, y - 3, 224, h + 6)
  col(WHITE)
  box(51, y, 218, h)
  col(INK)
  y += 21
  for s in lines:
    center(s, y)
    y += 19


def trick_list():
  col(INK)
  box(0, 0, 320, 210)
  y = 24
  for s in ("IN THE AIR:", "L kickflip   R heelflip",
            "U shove-it   D indy grab", "FLICK ACROSS:",
            "L R 360 flip  R L laser flip", "U D 360 spin  D U christ air",
            "ROLLING:", "L revert     R powerslide",
            "HOLD: U nose manual D manual", "LEDGE: any arrow"):
    col(GOLD if s[-1] == ":" else WHITE)
    draw_text(12, y, s)
    y += 19


def speed_test():
  # Prints how many milliseconds each kind of call takes.
  def ms(name, f):
    t = now()
    for i in range(30):
      f()
    t = (now() - t) * 10 // 30
    rows.append(name + " " + str(t // 10) + "." + str(t % 10))
  rows = []
  ms("color", lambda: set_color(184, 200, 224))
  ms("fill", lambda: box(280, 60, 6, 80))
  ms("text", lambda: draw_text(270, 150, "11"))
  ms("skater", lambda: stamp("SKAIR", 200, 60))
  ms("cone", lambda: stamp("SKCONE", 240, 100))
  ms("ledge", lambda: stamp("SKLEDGE", 20, 100))
  ms("coin", lambda: stamp("SKCOIN", 240, 100))
  ms("backdrop", lambda: stamp("SKBACK", 0, 0))
  ms("key", lambda: get_key(0))
  clear()
  disp_clr()
  for s in rows:
    print(s)


def main():
  best = load_best()
  fps = 0
  disp_clr()
  gone = missing_images()
  if gone:
    clear()
    disp_clr()
    print("Send to ARCHIVE:")
    for s in gone:
      print(s)
    return
  k = UP
  while k in AIR:
    draw_street(0, best)
    stamp("SKROLL", 10, GROUND - SH)
    stamp("SKCONE", 288, GROUND - 18)
    panel([NAME + " " + TITLE, "ENTER: play", "ARROWS: trick list"], 91)
    k = wait_tap()
    if k in AIR:
      trick_list()
      wait_tap()
  if k == DEL:
    speed_test()
    return
  while k != CLEAR:
    score, fps, quit = play(best)
    new = score > best
    if new:
      best = score
      save_best(best)
    if quit:
      break
    time.sleep(0.6)
    panel(["NEW BEST, " + NAME + "!" if new else NAME + " BAILED!",
           "Score " + str(score), "Any key: again"], 70)
    k = wait_tap()
  clear()
  disp_clr()
  print("Best:", best)
  print("FPS:", fps)


main()
