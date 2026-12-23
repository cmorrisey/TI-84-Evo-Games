# FLAPPY for the TI-84 Evo (Python App)
# Any key = flap.  CLEAR = quit.  DEL on the title = speed test.
#
# Needs the 13 .8xv2 images, sent to ARCHIVE (the Evo refuses images
# in RAM). It lists any that are missing when it starts.
#
# How it scrolls smoothly: every drawing call takes about 8 ms on the
# Evo, whether it is one dot, a set_color or a big picture. So a frame
# has to be about 3 calls, and pictures do all the work:
#  - PIPEn is a whole pair of pipes. The gap is see-through, so it can
#    slide over the bird without touching it. It carries 10 columns of
#    sky on its right that paint over where it just was.
#  - EDGEn is the left end of the same pipes, for sliding in at the
#    right side. Nothing is ever drawn hanging off the screen, because
#    nobody knows what drawImage does there.
#  - BIRDFALL and BIRDRISE carry sky above or below to wipe the trail.
# Moving something is one call, so nothing blinks or changes width.
from ti_draw import *
from ti_system import *
from random import randint
import ti_graphics as gr
import time

# ---- EASY STUFF TO CHANGE ----
TITLE = "FLAPPY"
GRAVITY = 375   # pull down, pixels/sec/sec
FLAP = -150     # jump speed, pixels/sec
SPEED = 105     # scroll speed for the first RAMP_FROM points, pixels/sec
MAXSPEED = 158  # top speed. From 165 on, one late flap is unrecoverable
RAMP_FROM = 30  # score where it starts to speed up, a little each point
RAMP_TO = 125   # score where it hits top speed and stays there
FPS = 36        # frame rate cap
# ------------------------------

# These are built into the images (tools/make_images.py)
SKY = (120, 200, 232)
GY = 186        # top of the ground
BW = 24         # bird size
BH = 20
TRAIL = 12      # sky rows above or below the bird
PW = 30         # pipe width
PAD = 10        # sky columns behind a pipe
EDGE = 15       # width of the EDGE pictures
GAP = 86
TOPS = (12, 31, 50, 69, 88)

GRASS = (152, 224, 168)
DIRT = (255, 240, 220)
INK = (88, 40, 72)     # text
PINK = (255, 160, 200)
WHITE = (255, 255, 255)
BX = 70         # bird's left edge, it only moves up and down
SPACE = 178     # pipe to pipe; two pipes then always cover the screen
MAXFALL = 210
LONGEST = 54    # ms. A longer step could outrun PAD or TRAIL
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
    return int(recall_list("FLAP")[0])
  except Exception:
    return 0


def save_best(b):
  try:
    store_list("FLAP", [b])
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
  # Stamp each one on plain sky and look for a pixel that changed.
  names = [("BIRDFALL", 12, 20), ("BIRDRISE", 12, 8), ("BIRDKO", 12, 8)]
  for n in range(len(TOPS)):
    names.append(("PIPE" + str(n), 15, 2))
    names.append(("EDGE" + str(n), 8, 2))
  gone = []
  col(SKY)
  for name, x, y in names:
    try:
      box(100, 0, PW + PAD, GY)
      sky = gr.getPixel(100 + x, y + TOP)
      stamp(name, 100, 0)
      if gr.getPixel(100 + x, y + TOP) == sky:
        gone.append(name)
    except Exception:
      gone.append(name)
  return gone


def draw_scene(score, best):
  col(SKY)
  box(0, 0, 320, GY)
  col(GRASS)
  box(0, GY, 320, 4)
  col(DIRT)
  box(0, GY + 4, 320, 20)
  col(INK)
  draw_text(8, 208, "Score " + str(score))
  draw_text(212, 208, "Best " + str(best))
  col(SKY)


def draw_bird(y, old):
  # The picture's own sky covers the rows the bird just left. Too close
  # to the top or bottom for that, use the other one and wipe by hand.
  if y >= old:
    if y >= TRAIL:
      stamp("BIRDFALL", BX, y - TRAIL)
    else:
      stamp("BIRDRISE", BX, y)
      if y > old:
        col(SKY)
        box(BX, old, BW, y - old)
  elif y + BH + TRAIL <= GY:
    stamp("BIRDRISE", BX, y)
  else:
    stamp("BIRDFALL", BX, y - TRAIL)
    col(SKY)
    box(BX, y + BH, BW, old - y)


def draw_pipe(x, old, n):
  # Slide pipe pair n from old to x.
  if x >= 0:
    # The first stamp of each picture also goes flush with the right
    # edge, or a few columns there would keep what they had before.
    if x + PW + PAD <= 320:
      if old + PW + PAD > 320:
        stamp("PIPE" + n, 320 - PW - PAD, 0)
      stamp("PIPE" + n, x, 0)
    elif x + EDGE <= 320:
      if old + EDGE > 320:
        stamp("EDGE" + n, 320 - EDGE, 0)
      stamp("EDGE" + n, x, 0)
      if x + PW < 320:
        col(SKY)
        box(x + PW, 0, 320 - x - PW, GY)
  else:
    # Leaving on the left: park it flush with the edge, then wipe it
    # away from its right end.
    if old > 0:
      stamp("PIPE" + n, 0, 0)
    a = max(0, x + PW - 2)
    b = old + PW
    if b > a:
      col(SKY)
      box(a, 0, b - a, GY)


def speed_at(score):
  # Flat, then a straight line up, then flat again.
  n = min(max(score, RAMP_FROM), RAMP_TO) - RAMP_FROM
  return SPEED + (MAXSPEED - SPEED) * n / (RAMP_TO - RAMP_FROM)


def next_gap(n):
  # A different height, up to 3 steps from the last one.
  while True:
    m = randint(max(0, n - 3), min(len(TOPS) - 1, n + 3))
    if m != n:
      return m


def play(best):
  # Returns (score, frames per second, quit?)
  key = get_key
  clock = now
  names = ("0", "1", "2", "3", "4")
  score = 0
  draw_scene(0, best)
  # pipe = [left edge, which picture, not scored yet]
  n = randint(1, 3)
  pipes = [[330, n, True], [330 + SPACE, next_gap(n), True]]
  jobs = []          # score drawing, one small job per frame
  y = 70.0
  vy = float(FLAP)
  iy = 70
  move = 0.0
  speed = SPEED
  draw_bird(iy, iy)
  frame_ms = 1000 // FPS
  frames = 0
  k = 0
  start = clock()
  t0 = start
  while True:
    # Spend spare time watching for taps, never sleeping.
    while True:
      k = key(0) or k  # frame done
      t1 = clock()
      if t1 - t0 >= frame_ms:
        break
    dt = min(t1 - t0, LONGEST) / 1000
    t0 = t1
    frames += 1

    # ---- move ----
    if k:
      if k == CLEAR:
        return score, frames * 1000 // max(1, t1 - start), True
      vy = float(FLAP)
      k = 0
    y += vy * dt + GRAVITY * dt * dt / 2
    vy = min(vy + GRAVITY * dt, MAXFALL)
    if y < 0:
      y = 0.0
      vy = 0.0
    old = iy
    iy = int(y)
    move += speed * dt
    d = int(move)
    move -= d
    dead = iy + BH >= GY
    if dead:
      iy = GY - BH
    for p in pipes:
      x = p[0] - d
      if x < BX + BW and x + PW > BX:
        t = TOPS[p[1]]
        if iy < t or iy + BH > t + GAP:
          dead = True
          # stop flush against the pipe, not painted over it
          if p[0] >= BX + BW:
            d = p[0] - BX - BW
          else:
            iy = max(t, min(iy, t + GAP - BH))

    # ---- draw, back to front ----
    # Pipes the bird has passed, then the bird, then the rest. That way
    # a pipe's strip of sky never lands on the bird's tail, and the
    # bird's strip of sky never stays on a pipe.
    birdless = True
    for p in pipes:
      x = p[0]
      p[0] = x - d
      if birdless and p[0] + PW > BX:
        draw_bird(iy, old)
        birdless = False
        k = key(0) or k
      draw_pipe(p[0], x, names[p[1]])
      k = key(0) or k
    if dead:
      stamp("BIRDKO", BX, iy)
      return score, frames * 1000 // max(1, clock() - start), False

    # ---- score and recycle ----
    p = pipes[0]
    if p[2] and p[0] + PW <= BX:
      p[2] = False
      score += 1
      speed = speed_at(score)
      jobs.append((68, score))
      if score > best:
        best = score
        jobs.append((262, best))
    if p[0] <= -PW - PAD:
      p[0] = pipes[1][0] + SPACE
      p[1] = next_gap(pipes[1][1])
      p[2] = True
      pipes.reverse()

    # ---- change a number a bit at a time, so no frame runs long ----
    if jobs:
      j = jobs[0]
      if len(j) == 2:
        col(DIRT)
        jobs[0] = (j[0], j[1], 1)
      elif j[2] == 1:
        col(DIRT)
        box(j[0], 191, 40, 16)
        col(INK)
        jobs[0] = (j[0], j[1], 2)
      else:
        col(INK)
        draw_text(j[0], 208, str(j[1]))
        jobs.pop(0)
    elif pen[0] != SKY:
      col(SKY)


def panel(lines):
  h = len(lines) * 22 + 14
  y = 92 - h // 2
  col(PINK)
  box(46, y - 4, 228, h + 8)
  col(WHITE)
  box(50, y, 220, h)
  col(INK)
  y += 24
  for s in lines:
    center(s, y)
    y += 22


def speed_test():
  # Prints how many milliseconds each kind of call takes.
  def ms(name, f):
    t = now()
    for i in range(30):
      f()
    t = (now() - t) * 10 // 30
    rows.append(name + " " + str(t // 10) + "." + str(t % 10))
  rows = []
  ms("color", lambda: set_color(120, 200, 235))
  ms("fill", lambda: box(280, 20, 6, 150))
  ms("text", lambda: draw_text(270, 170, "11"))
  ms("bird", lambda: stamp("BIRDFALL", 200, 100))
  ms("pipe", lambda: stamp("PIPE2", 240, 0))
  ms("edge", lambda: stamp("EDGE2", 300, 0))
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
  draw_scene(0, best)
  draw_bird(20, 20)
  stamp("PIPE2", 276, 0)
  panel([TITLE, "Any key: flap", "CLEAR: quit"])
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
    time.sleep(0.4)
    panel(["NEW BEST!" if new else "GAME OVER",
           "Score " + str(score), "Any key: again"])
    k = wait_tap()
  clear()
  disp_clr()
  print("Best:", best)
  print("FPS:", fps)


main()
