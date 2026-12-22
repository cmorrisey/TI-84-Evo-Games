# FLAPPY for the TI-84 Evo (Python App)
# Any key = flap.  CLEAR = quit.
from ti_draw import *
from ti_system import *
from random import randint
import time

# ---- EASY STUFF TO CHANGE ----
TITLE = "FLAPPY"
SKY = (120, 200, 235)
BIRD = (255, 215, 40)
WING = (255, 250, 200)
BEAK = (250, 120, 30)
PIPE = (70, 180, 60)
SHINE = (165, 230, 120)
LIP = (35, 110, 40)
GRASS = (110, 200, 70)
DIRT = (215, 190, 130)
GRAVITY = 520   # pull down, pixels/sec/sec
FLAP = -175     # jump speed, pixels/sec
SPEED = 85      # starting scroll, pixels/sec
MAXSPEED = 135
GAP = 80        # starting gap height
MINGAP = 64
FPS = 30        # frame rate cap
# ------------------------------

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (230, 50, 40)
GY = 186        # top of the ground
BX = 70         # bird left edge
BW = 18
BH = 14
PW = 34         # pipe width
LH = 10         # pipe lip height
SPACE = 180     # distance between pipes
CLEAR = 45


def make_clock():
  # Whole milliseconds. monotonic() alone gets coarse if the
  # calculator has been on for many hours, so try the ns one first.
  try:
    f = time.monotonic_ns
    f()
    return lambda: f() // 1000000
  except Exception:
    g = time.monotonic
    return lambda: int(g() * 1000)


now = make_clock()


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
  # Let go first, then wait for a fresh press.
  while get_key(0):
    time.sleep(0.02)
  while True:
    k = get_key(0)
    if k:
      return k
    time.sleep(0.02)


def draw_score(score, best):
  col(DIRT)
  fill_rect(-2, GY + 7, 324, 40)
  col(BLACK)
  draw_text(8, 206, "Score " + str(score))
  s = "Best " + str(best)
  draw_text(312 - len(s) * 10, 206, s)


def draw_scene(score, best):
  col(SKY)
  fill_rect(-2, -2, 324, GY + 4)
  col(GRASS)
  fill_rect(-2, GY, 324, 10)
  draw_score(score, best)


def draw_bird(y, old, top, bot, body):
  # Wipe only the sliver the bird just left, then paint over the top.
  # top/bot stop the wipe from nicking a pipe.
  col(SKY)
  if y > old:
    a = max(top, old - 1)
    if y + 1 - a > 1:
      fill_rect(BX - 1, a, BW + 7, y + 1 - a)
  elif y < old:
    a = y + BH - 1
    b = min(bot, old + BH + 2)
    if b - a > 1:
      fill_rect(BX - 1, a, BW + 7, b - a)
  fill_rect(BX + BW - 1, y, 7, BH)
  col(body)
  fill_rect(BX, y, BW, BH)
  col(WING)
  fill_rect(BX + 2, y + 6, 8, 5)
  fill_rect(BX + 11, y + 2, 6, 6)
  col(BLACK)
  fill_rect(BX + 14, y + 3, 3, 4)
  col(BEAK)
  fill_rect(BX + BW - 1, y + 7, 6, 4)


def draw_pipe(x, d, top, bot, shine):
  # The pipe moved left d pixels: paint only the changed edges.
  # Strips are 2px too wide on purpose so no lines get left behind.
  w = d + 2
  h = GY - bot
  t = top - LH + 2
  b = bot + LH
  col(SKY)
  fill_rect(x + PW, 0, w, top)
  fill_rect(x + PW, bot, w, h)
  col(PIPE)
  fill_rect(x, -2, w, t)
  fill_rect(x, b, w, GY - b)
  if shine:
    fill_rect(x + 11, -2, w, t)
    fill_rect(x + 11, b, w, GY - b)
    col(SHINE)
    fill_rect(x + 5, -2, 6, t)
    fill_rect(x + 5, b, 6, GY - b)
  col(LIP)
  fill_rect(x, top - LH, w, LH)
  fill_rect(x, bot, w, LH)


def new_gap(prev, gap):
  # Never ask for an impossible climb or drop from the last gap.
  lo = max(20, prev - 75)
  hi = min(GY - gap - 20, prev + 75)
  return randint(lo, max(lo, hi))


def play(best, shine):
  # Returns (score, frames per second, quit?)
  score = 0
  draw_scene(0, best)
  y = 80.0
  vy = float(FLAP)
  iy = 80
  draw_bird(iy, iy, 0, GY, BIRD)
  # pipe = [x, top of gap, bottom of gap, already scored]
  t = randint(40, 80)
  p1 = [330, t, t + GAP, 0]
  t = new_gap(t, GAP)
  p2 = [330 + SPACE, t, t + GAP, 0]
  pipes = (p1, p2)
  move = 0.0
  speed = SPEED
  gap = GAP
  last_key = 0
  frame_ms = 1000 // FPS
  frames = 0
  start = now()
  t0 = start
  while True:
    # Never outrun the frame cap.
    wait = frame_ms - (now() - t0)
    if wait > 0:
      time.sleep(wait / 1000)
    t1 = now()
    dt = min(t1 - t0, 80) / 1000
    t0 = t1
    frames += 1

    k = get_key(0)
    if k == CLEAR:
      return score, frames * 1000 // max(1, t1 - start), True
    if k and k != last_key:
      vy = float(FLAP)
    last_key = k

    y += vy * dt + GRAVITY * dt * dt / 2
    vy = min(vy + GRAVITY * dt, 260.0)
    if y < 0:
      y = 0.0
      vy = 0.0
    old = iy
    iy = int(y)

    move += speed * dt
    d = int(move)
    move -= d

    top = 0
    bot = GY
    dead = iy + BH >= GY
    if dead:
      iy = GY - BH
    for p in pipes:
      p[0] -= d
      x = p[0]
      if x < BX + BW + 6 and x + PW > BX:
        top = p[1]
        bot = p[2]
        if iy < top or iy + BH > bot:
          dead = True
      if d and x < 322:
        draw_pipe(x, d, p[1], p[2], shine)
      if not p[3] and x + PW < BX:
        p[3] = 1
        score += 1
        speed = min(MAXSPEED, SPEED + score * 2)
        gap = max(MINGAP, GAP - score)
        draw_score(score, max(best, score))
      if x < -PW - 6:
        other = p2 if p is p1 else p1
        p[0] = other[0] + SPACE
        p[1] = new_gap(other[1], gap)
        p[2] = p[1] + gap
        p[3] = 0
    if dead:
      draw_bird(iy, iy, top, bot, RED)
      return score, frames * 1000 // max(1, now() - start), False
    draw_bird(iy, old, top, bot, BIRD)


def panel(lines):
  h = len(lines) * 22 + 14
  y = 92 - h // 2
  col(BLACK)
  fill_rect(48, y - 2, 224, h + 4)
  col(WHITE)
  fill_rect(50, y, 220, h)
  col(BLACK)
  y += 24
  for s in lines:
    center(s, y)
    y += 22


def main():
  best = load_best()
  shine = True
  fps = 0
  disp_clr()
  draw_scene(0, best)
  draw_bird(20, 20, 0, GY, BIRD)
  panel([TITLE, "Any key: flap", "CLEAR: quit"])
  k = wait_tap()
  while k != CLEAR:
    score, fps, quit = play(best, shine)
    if fps < 18:
      shine = False   # slow hardware: use plainer pipes next round
    new = score > best
    if new:
      best = score
      save_best(best)
    if quit:
      break
    time.sleep(0.4)
    panel(["NEW BEST!" if new else "GAME OVER",
           "Score " + str(score), "Any key: again"])
    time.sleep(0.4)
    k = wait_tap()
  clear()
  disp_clr()
  print("Best:", best)
  print("FPS:", fps)


main()
