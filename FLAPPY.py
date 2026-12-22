# FLAPPY for the TI-84 Evo (Python App)
# Any key = flap.  CLEAR = quit.  DEL on the title = speed test.
#
# Send BIRDUP, BIRDDN and BIRDKO (.8xv2 images) along with this file.
# Without them it still runs, with a plain block for a bird.
#
# Why the pipes hold still: every drawing call takes about 8 ms on
# the Evo no matter how small the shape is, even set_color. Scrolling
# pipes would need a dozen calls a frame (choppy and flickery).
# Instead the bird flies across the screen, comes back in on the left,
# and the pipes behind it get swapped for new ones. A normal frame is
# 3 calls: stamp the bird, then wipe the two slivers it left behind.
#
# Things learned on a real Evo:
#  - A rectangle that runs past the bottom (y > 209) is not drawn.
#  - draw_text(x, y) puts ink in rows y-17 to y-3 and does not erase
#    what was there, so wipe first or the letters pile up.
#  - The pen is left on SKY between frames so wiping needs no set_color.
from ti_draw import *
from ti_system import *
from random import randint
import time
try:
  import ti_graphics as gr
except ImportError:
  gr = None

# ---- EASY STUFF TO CHANGE ----
TITLE = "FLAPPY"
SKY = (120, 200, 232)   # also baked into the bird images
BIRD = (248, 204, 48)
DEAD = (152, 152, 152)
PIPE = (72, 184, 64)
LIP = (32, 104, 40)
GRASS = (104, 160, 40)
DIRT = (224, 216, 168)
GRAVITY = 375   # pull down, pixels/sec/sec
FLAP = -150     # jump speed, pixels/sec
MAXFALL = 210
SPEED = 80      # starting speed, pixels/sec
MAXSPEED = 100
GAP = 84        # starting gap height
MINGAP = 68
STEP = 45       # most a gap can move up or down from the last one
FPS = 36        # frame rate cap
# ------------------------------

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GY = 186        # top of the ground
BW = 24         # bird size
BH = 16
PW = 30         # pipe width
LH = 9          # pipe lip height
LAP = 296       # bird goes from x = 0 to here, then back to 0
SLOTS = (74, 222)  # where the two pipes stand
CLEAR = 45
DEL = 23
TOP = 30        # ti_graphics counts rows from above the status bar
IMAGES = ("BIRDUP", "BIRDDN", "BIRDKO")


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
box = None      # set by pick_box()
pics = False    # set by have_images()
repen = False   # does drawImage change the pen color?


def col(c):
  set_color(c[0], c[1], c[2])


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


def slow_box(x, y, w, h):
  # ti_draw paints from one pixel inside the corner
  fill_rect(x - 1, y - 1, w + 1, h + 1)


def pick_box():
  # The native call is a bit faster and paints exactly x, y, w, h.
  # Draw one and read the pixels back before trusting it.
  try:
    see = gr.getPixel
    native = gr.fillRect
    fast = lambda x, y, w, h: native(x, y + TOP, w, h)
    col(WHITE)
    slow_box(20, 20, 20, 20)
    col(LIP)
    fast(25, 25, 4, 6)
    a = see(25, 25 + TOP)
    out = (see(24, 25 + TOP), see(29, 30 + TOP), see(25, 24 + TOP), see(28, 31 + TOP))
    if a == see(28, 30 + TOP) and a not in out:
      return fast
  except Exception:
    pass
  return slow_box


def have_images():
  # Stamp each one on plain sky and look for a pixel that changed.
  global repen
  try:
    for name in IMAGES:
      box(100, 60, BW, BH)
      sky = gr.getPixel(112, 68 + TOP)
      gr.drawImage(name, 100, 60 + TOP)
      if gr.getPixel(112, 68 + TOP) == sky:
        return False
      box(100, 60, 4, 4)
      if gr.getPixel(101, 61 + TOP) != sky:
        repen = True
        col(SKY)
    return True
  except Exception:
    return False


def pipe_body(x, top, bot):
  col(PIPE)
  box(x, 0, PW, top - LH)
  box(x, bot + LH, PW, GY - bot - LH)


def pipe_lips(x, top, bot):
  col(LIP)
  box(x, top - LH, PW, LH)
  box(x, bot, PW, LH)


def draw_scene(score, best):
  col(SKY)
  box(0, 0, 320, GY)
  col(GRASS)
  box(0, GY, 320, 4)
  col(DIRT)
  box(0, GY + 4, 320, 20)
  col(BLACK)
  draw_text(8, 208, "Score " + str(score))
  draw_text(212, 208, "Best " + str(best))
  col(SKY)


def draw_bird(x, y, n):
  # n: 0 wing up, 1 wing down, 2 knocked out
  if pics:
    gr.drawImage(IMAGES[n], x, y + TOP)
    if repen:
      col(SKY)
  else:
    col(DEAD if n == 2 else BIRD)
    box(x, y, BW, BH)
    col(SKY)
    box(x + 15, y + 3, 5, 5)


def new_pipe(x, prev, gap):
  # [left edge, top of gap, bottom of gap, not scored yet]
  lo = max(18, prev - STEP)
  hi = max(lo, min(GY - gap - 18, prev + STEP))
  t = randint(lo, hi)
  return [x, t, t + gap, True]


def play(best):
  # Returns (score, frames per second, quit?)
  # Local names are quicker to look up than global ones.
  wipe = box
  key = get_key
  clock = now

  score = 0
  draw_scene(0, best)
  # The first slot stays empty so there is time to get going.
  p = new_pipe(SLOTS[1], 50, GAP)
  pipe_body(p[0], p[1], p[2])
  pipe_lips(p[0], p[1], p[2])
  col(SKY)
  pipes = [None, p]
  ahead = 0          # which slot the bird reaches next
  jobs = []          # side drawing, one job per frame
  fresh = None       # pipe being drawn in behind the bird
  fx = 0.0
  y = 70.0
  vy = float(FLAP)
  ix = 0
  iy = 70
  speed = SPEED
  gap = GAP
  draw_bird(ix, iy, 0)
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
    dt = min(t1 - t0, 120) / 1000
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
    fx += speed * dt
    ox = ix
    oy = iy
    if fx >= LAP:
      fx -= LAP
    ix = int(fx)
    iy = int(y)
    dead = iy + BH >= GY
    if dead:
      iy = GY - BH
    p = pipes[ahead]
    if p:
      if ix < p[0] + PW and ix + BW > p[0]:
        if iy < p[1] or iy + BH > p[2]:
          dead = True
          # stop flush against the pipe, not painted over it
          if ox + BW <= p[0]:
            ix = p[0] - BW
          else:
            iy = max(p[1], min(iy, p[2] - BH))

    # ---- draw the bird ----
    # Stamp it in the new spot, then wipe the slivers it just left.
    # It is never erased first, so it cannot blink.
    draw_bird(ix, iy, 2 if dead else (1 if vy < 0 else 0))
    k = key(0) or k
    dx = ix - ox
    dy = iy - oy
    if dx < 0 or dx >= BW or dy >= BH or -dy >= BH:
      wipe(ox, oy, BW, BH)
    else:
      if dx:
        wipe(ox, oy, dx, BH)
      if dy > 0:
        wipe(ix, oy, BW - dx, dy)
      elif dy:
        wipe(ix, iy + BH, BW - dx, -dy)
    if dead:
      return score, frames * 1000 // max(1, clock() - start), False

    # ---- passed the slot: score it, line up a new pipe there ----
    # (the upper limit keeps slot 0 waiting until the bird has lapped)
    x = SLOTS[ahead]
    if x + PW + 2 < ix < x + 140 and not fresh:
      if p:
        score += 1
        speed = min(MAXSPEED, SPEED + score)
        gap = max(MINGAP, GAP - score // 2)
        jobs.append(3)
        if score > best:
          best = score
          jobs.append(4)
      fresh = new_pipe(x, pipes[1 - ahead][1], gap)
      if p:
        jobs.append(0)
      jobs.append(1)
      jobs.append(2)
      pipes[ahead] = fresh
      ahead = 1 - ahead

    # ---- one side job per frame, ending with the pen back on SKY ----
    if jobs:
      k = key(0) or k
      j = jobs.pop(0)
      if j == 0:
        wipe(fresh[0], 0, PW, GY)
      elif j == 1:
        pipe_body(fresh[0], fresh[1], fresh[2])
        col(SKY)
      elif j == 2:
        pipe_lips(fresh[0], fresh[1], fresh[2])
        col(SKY)
        fresh = None
      elif j < 5:
        # wipe the old digits, all 15 rows of them
        col(DIRT)
        box(68 if j == 3 else 262, 191, 40, 16)
        col(SKY)
        jobs.insert(0, j + 2)
      else:
        col(BLACK)
        if j == 5:
          draw_text(68, 208, str(score))
        else:
          draw_text(262, 208, str(best))
        col(SKY)


def panel(lines):
  h = len(lines) * 22 + 14
  y = 92 - h // 2
  col(BLACK)
  box(48, y - 2, 224, h + 4)
  col(WHITE)
  box(50, y, 220, h)
  col(BLACK)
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
  if pics:
    ms("image", lambda: gr.drawImage(IMAGES[0], 200, 100 + TOP))
  ms("key", lambda: get_key(0))
  rows.append("images " + ("yes" if pics else "NO"))
  rows.append("native " + ("NO" if box is slow_box else "yes"))
  clear()
  disp_clr()
  for s in rows:
    print(s)


def main():
  global box, pics
  best = load_best()
  fps = 0
  disp_clr()
  box = pick_box()
  col(SKY)
  pics = have_images()
  draw_scene(0, best)
  draw_bird(20, 14, 0)
  lines = [TITLE, "Any key: flap", "CLEAR: quit"]
  if not pics:
    lines.append("BIRD images missing")
  panel(lines)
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
