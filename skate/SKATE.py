# SKATE for the TI-84 Evo (Python App)
# UP or ENTER = ollie.  In the air: LEFT = kickflip, RIGHT = spin,
# DOWN = grab.  Land on a ledge to grind it.  CLEAR = quit.
# DEL on the title = speed test.
#
# Tricks and grinds in one go build a combo: points x tricks. It only
# counts when you roll away. Land in the middle of a trick and you bail.
#
# Needs the 13 SK... images, sent to ARCHIVE. See PLAYBOOK.md for why it
# draws the way it does: every drawing call takes about 8 to 11 ms, so
# a frame is one picture for the skater and one per obstacle, and each
# picture carries the strips of wall that wipe its own trail.
from ti_draw import *
from ti_system import *
from random import randint
import ti_graphics as gr
import time

# ---- EASY STUFF TO CHANGE ----
TITLE = "SKATE"
GRAVITY = 600   # pull down, pixels/sec/sec
OLLIE = -230    # jump speed, pixels/sec
SPEED = 110     # rolling speed at the start, pixels/sec
MAXSPEED = 180  # top speed, never over 200 (see LONGEST)
RAMP_FROM = 8   # obstacles passed before it starts to speed up
RAMP_TO = 60    # obstacles passed when it hits top speed
# key: (name, milliseconds, points, pictures)
TRICKS = {
  24: ("KICKFLIP", 360, 100, ("SKFLIP1", "SKFLIP2", "SKFLIP1")),
  26: ("360 SPIN", 480, 150, ("SKSPIN",)),
  34: ("GRAB", 240, 50, ("SKGRAB",)),
}
# ------------------------------

# These are built into the images (skate/make_images.py)
WALL = (184, 200, 224)
SW = 32         # skater size
SH = 36
TRAIL = 12      # rows of wall above and below the skater
PAD = 9         # columns of wall behind an obstacle
EDGE = 20       # width of SKLEDGL, the left end of the ledge
NAMES = ("SKCONE", "SKHYDR", "SKLEDGE")
WIDE = (18, 18, 120)
HIGH = (18, 26, 18)
LEDGE = 2       # its place in the lists above

GROUND = 160    # the wheels touch here
WALLTOP = 46
SX = 56         # skater's left edge, only moves up and down
MAXFALL = 250
LONGEST = 45    # ms. A longer step could outrun PAD or TRAIL
FPS = 36        # frame rate cap
ROAD = (64, 64, 88)
CURB = (232, 232, 240)
INK = (40, 32, 56)
WHITE = (255, 255, 255)
GOLD = (255, 208, 72)
UP = 25
ENTER = 105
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


def missing_images():
  # Stamp each one on plain wall and look for a pixel that changed.
  gone = []
  col(WALL)
  for name, x, y in (("SKROLL", 16, 8), ("SKGRIND", 16, 8),
                     ("SKBAIL", 22, 22), ("SKLOW", 16, 20),
                     ("SKAIR", 16, 20), ("SKFLIP1", 16, 18),
                     ("SKFLIP2", 16, 18), ("SKSPIN", 16, 18),
                     ("SKGRAB", 18, 20), ("SKCONE", 9, 16),
                     ("SKHYDR", 9, 10), ("SKLEDGE", 9, 9),
                     ("SKLEDGL", 9, 9)):
    try:
      box(100, 60, 130, 60)
      plain = gr.getPixel(100 + x, 60 + y + TOP)
      stamp(name, 100, 60)
      if gr.getPixel(100 + x, 60 + y + TOP) == plain:
        gone.append(name)
    except Exception:
      gone.append(name)
  return gone


def draw_city():
  # Only drawn once: nothing ever moves up here.
  col((255, 136, 104))
  box(0, 0, 320, 18)
  col((255, 176, 112))
  box(0, 18, 320, 28)
  col((255, 240, 176))
  box(232, 8, 24, 24)
  box(236, 5, 16, 30)
  box(229, 12, 30, 16)
  col((120, 72, 136))
  for x, y, w in ((0, 22, 34), (34, 10, 26), (72, 26, 40), (118, 14, 22),
                  (140, 28, 44), (190, 20, 30), (262, 24, 26), (288, 12, 32)):
    box(x, y, w, WALLTOP - y)
  col(GOLD)
  for x, y in ((8, 28), (20, 34), (42, 16), (50, 24), (84, 32), (98, 36),
               (124, 20), (130, 30), (152, 34), (198, 26), (208, 34),
               (270, 30), (296, 18), (308, 26)):
    box(x, y, 4, 4)


def draw_street(score, best):
  col(INK)
  box(0, WALLTOP - 2, 320, 2)
  col(WALL)
  box(0, WALLTOP, 320, GROUND - WALLTOP)
  col(CURB)
  box(0, GROUND, 320, 4)
  col(ROAD)
  box(0, GROUND + 4, 320, 46)
  col(WHITE)
  draw_text(8, 207, "Score " + str(score))
  draw_text(200, 207, "Best " + str(best))
  col(WALL)


def draw_skater(y, old, pose, floor, rolling):
  # y and old are where the wheels are now and were last frame.
  if rolling and y == old:
    stamp(pose, SX, y - SH)
    return
  if y + TRAIL <= floor and (pose != "SKAIR" or y < old):
    stamp(pose, SX, y - SH - TRAIL)
    return
  # Going down, or close to the ground: no wall below the wheels.
  stamp("SKLOW", SX, y - SH - TRAIL)
  if y < old:
    col(WALL)
    box(SX, y, SW, old - y)


def draw_thing(x, old, kind):
  # Slide an obstacle from old to x, never hanging off the screen.
  w = WIDE[kind]
  y = GROUND - HIGH[kind]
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


def speed_at(n):
  n = min(max(n, RAMP_FROM), RAMP_TO) - RAMP_FROM
  return SPEED + (MAXSPEED - SPEED) * n / (RAMP_TO - RAMP_FROM)


def next_thing(last, speed, passed):
  # [left edge, kind, not passed yet], a fair jump after the last one.
  x = last[0] + WIDE[last[1]] + max(150, int(speed * 1.2)) + randint(0, 70)
  if passed < 2:
    kind = 0
  else:
    kind = (0, 1, LEDGE, LEDGE, 1, 0)[randint(0, 5)]
  return [max(x, 330), kind, True]


def play(best):
  # Returns (score, frames per second, quit?)
  key = get_key
  clock = now
  draw_street(0, best)
  score = 0
  passed = 0
  speed = SPEED
  things = [[330, 0, True]]
  # Words on the road: [x, bottom, width, color, text, needs drawing]
  label = [8, 186, 200, GOLD, "", False]
  points = [68, 207, 90, WHITE, "0", False]
  record = [250, 207, 70, WHITE, "0", False]
  words = (points, label, record)
  job = None         # the one being drawn, a step per frame
  step = 0
  y = float(GROUND)
  iy = GROUND
  vy = 0.0
  air = False
  grind = False
  trick = None
  left = 0           # ms the trick still needs
  chain = 0          # tricks in this combo
  combo = 0          # points in this combo
  want = 0           # ms an early jump press stays valid
  move = 0.0
  frame_ms = 1000 // FPS
  frames = 0
  k = 0
  stamp("SKROLL", SX, iy - SH)
  start = clock()
  t0 = start
  while True:
    # Spend spare time watching for taps, never sleeping.
    while True:
      k = key(0) or k  # frame done
      t1 = clock()
      if t1 - t0 >= frame_ms:
        break
    ms = min(t1 - t0, LONGEST)
    dt = ms / 1000
    t0 = t1
    frames += 1

    # ---- buttons ----
    want -= ms
    if k:
      if k == CLEAR:
        return score, frames * 1000 // max(1, t1 - start), True
      if k == UP or k == ENTER:
        want = 160
      elif air and trick is None and k in TRICKS:
        trick = TRICKS[k]
        left = trick[1]
        chain += 1
        combo += trick[2]
        label[4] = trick[0] + " x" + str(chain)
        label[5] = True
      k = 0
    if want > 0 and not air:
      want = 0
      air = True
      grind = False
      vy = float(OLLIE)

    # ---- move ----
    move += speed * dt
    d = int(move)
    move -= d
    old = iy
    dead = False
    floor = GROUND
    for p in things:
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
      vy = 0.0
    if air:
      y += vy * dt + GRAVITY * dt * dt / 2
      vy = min(vy + GRAVITY * dt, MAXFALL)
      if trick:
        left -= ms
        if left <= 0:
          trick = None
      if y >= floor and vy > 0:
        y = float(floor)
        air = False
        vy = 0.0
        if trick:
          dead = True          # landed in the middle of a trick
        elif floor != GROUND:
          grind = True
          chain += 1
          label[4] = "GRIND x" + str(chain)
          label[5] = True
        elif chain:
          score += combo * chain
          label[4] = "+" + str(combo * chain)
          label[5] = True
          points[5] = True
          chain = 0
          combo = 0
    iy = int(y)
    if grind:
      combo += ms // 8

    if air:
      pose = "SKAIR"
      if trick:
        n = len(trick[3])
        pose = trick[3][min(n - 1, (trick[1] - left) * n // trick[1])]
    else:
      pose = "SKGRIND" if grind else "SKROLL"

    # ---- draw: what is behind the skater, the skater, the rest ----
    waiting = True
    for p in things:
      x = p[0]
      p[0] = x - d
      if waiting and p[0] + WIDE[p[1]] > SX + 8:
        draw_skater(iy, old, pose, floor, not air)
        waiting = False
        k = key(0) or k
      draw_thing(p[0], x, p[1])
      k = key(0) or k
    if waiting:
      draw_skater(iy, old, pose, floor, not air)
    if dead:
      # Clear the part of the last picture the fallen skater won't cover.
      stamp("SKBAIL", SX, iy - SH)
      return score, frames * 1000 // max(1, clock() - start), False

    # ---- pass, recycle ----
    for p in things:
      if p[2] and p[0] + WIDE[p[1]] <= SX:
        p[2] = False
        passed += 1
        speed = speed_at(passed)
        score += 10
        points[5] = True
    if things[0][0] <= -WIDE[things[0][1]]:
      things.pop(0)
    if things[-1][0] < 320:
      things.append(next_thing(things[-1], speed, passed))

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
        if pen[0] != WALL:
          col(WALL)


def panel(lines):
  h = len(lines) * 19 + 8
  y = 102 - h // 2
  col(INK)
  box(48, y - 3, 224, h + 6)
  col(WHITE)
  box(51, y, 218, h)
  col(INK)
  y += 21
  for s in lines:
    center(s, y)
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
  draw_city()
  draw_street(0, best)
  stamp("SKROLL", 10, GROUND - SH)
  stamp("SKCONE", 288, GROUND - 18)
  panel([TITLE, "UP: ollie", "LEFT: kickflip", "RIGHT: 360 spin", "DOWN: grab"])
  k = wait_tap()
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
    panel(["NEW BEST!" if new else "BAIL!",
           "Score " + str(score), "Any key: again"])
    k = wait_tap()
  clear()
  disp_clr()
  print("Best:", best)
  print("FPS:", fps)


main()
