# FLAPPY for the TI-84 Evo (Python App)
# Any key = flap.  CLEAR = quit.  DEL on the title = speed test.
#
# Speed notes: every ti_draw call goes straight to the screen and is
# slow, so each frame makes as few calls as possible. fill_rect paints
# from one pixel inside its corner, so x-1, y-1, w+1, h+1 is exact.
from ti_draw import *
from ti_system import *
from random import randint
import time

# ---- EASY STUFF TO CHANGE ----
TITLE = "FLAPPY"
SKY = (120, 200, 235)
BIRD = (255, 215, 40)
BEAK = (250, 120, 30)
PIPE = (70, 180, 60)
SHINE = (165, 230, 120)
LIP = (35, 110, 40)
GRASS = (110, 200, 70)
DIRT = (215, 190, 130)
GRAVITY = 520   # pull down, pixels/sec/sec
FLAP = -175     # jump speed, pixels/sec
SPEED = 95      # starting scroll, pixels/sec
MAXSPEED = 140
GAP = 80        # starting gap height
MINGAP = 64
FPS = 30        # frame rate cap
# ------------------------------

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (230, 50, 40)
GY = 186        # top of the ground
BX = 70         # bird left edge
BW = 22
BH = 14
PW = 34         # pipe width
LH = 10         # pipe lip height
SPACE = 210     # distance between pipes
CLEAR = 45
DEL = 23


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


def draw_bird(y, body):
  col(body)
  fill_rect(BX - 1, y - 1, BW + 1, BH + 1)
  col(BLACK)
  fill_rect(BX + 12, y + 1, 5, 5)
  col(BEAK)
  fill_rect(BX + 16, y + 5, 6, 5)


def pick_detail():
  # Time some invisible sky-on-sky strips to see how fast this
  # calculator draws, then pick how fancy the pipes can be.
  col(SKY)
  t = now()
  for i in range(30):
    fill_rect(200, 40, 6, 100)
  ms = (now() - t) / 30
  if ms < 0.7:
    return 2    # lips and shine
  if ms < 1.3:
    return 1    # lips
  return 0      # plain and fast


def new_gap(prev, gap):
  # Never ask for an impossible climb or drop from the last gap.
  lo = max(20, prev - 75)
  hi = min(GY - gap - 20, prev + 75)
  return randint(lo, max(lo, hi))


def play(best, detail):
  # Returns (score, frames per second, quit?)
  # Local names are quicker to look up than global ones.
  fill = fill_rect
  color = set_color
  key = get_key
  clock = now
  sr, sg, sb = SKY
  br, bg, bb = BIRD
  or_, og, ob = BEAK
  pr, pg, pb = PIPE
  lr, lg, lb = LIP
  hr, hg, hb = SHINE

  score = 0
  draw_scene(0, best)
  y = 80.0
  vy = float(FLAP)
  iy = 80
  draw_bird(iy, BIRD)
  # pipe = [x, top of gap, bottom of gap, already scored]
  t = randint(40, 80)
  p1 = [330, t, t + GAP, 0]
  t = new_gap(t, GAP)
  p2 = [330 + SPACE, t, t + GAP, 0]
  pipes = (p1, p2)
  move = 0.0
  speed = SPEED
  gap = GAP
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
    vy = min(vy + GRAVITY * dt, 260.0)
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
      p[0] -= d
      x = p[0]
      if x < BX + BW and x + PW > BX and (iy < p[1] or iy + BH > p[2]):
        dead = True

    # ---- draw, one color at a time ----
    # Only edges that changed get painted: sky behind, pipe in front.
    w = d + 2
    color(sr, sg, sb)
    if iy > old:
      fill(BX - 1, old - 1, BW + 1, min(iy - old, BH) + 1)
    elif iy < old:
      a = max(iy, old - BH) + BH
      fill(BX - 1, a - 1, BW + 1, old + BH - a + 1)
    for p in pipes:
      x = p[0] + PW
      if x < 320:
        fill(x - 1, -1, w, p[1] + 1)
        fill(x - 1, p[2] - 1, w, GY - p[2] + 1)
    if dead:
      draw_bird(iy, RED)
      return score, frames * 1000 // max(1, clock() - start), False
    if iy != old:
      color(br, bg, bb)
      fill(BX - 1, iy - 1, BW + 1, BH + 1)
      color(0, 0, 0)
      fill(BX + 12, iy + 1, 5, 5)
      color(or_, og, ob)
      fill(BX + 16, iy + 5, 6, 5)
    k = key(0) or k
    color(pr, pg, pb)
    for p in pipes:
      x = p[0]
      if -w < x < 320:
        fill(x - 1, -1, w, p[1] + 1)
        fill(x - 1, p[2] - 1, w, GY - p[2] + 1)
      if detail == 2 and -w - 10 < x < 310:
        fill(x + 9, -1, w, p[1] + 1)
        fill(x + 9, p[2] - 1, w, GY - p[2] + 1)
    if detail:
      k = key(0) or k
      if detail == 2:
        color(hr, hg, hb)
        for p in pipes:
          x = p[0]
          if -10 < x < 316:
            fill(x + 4, -1, 6, p[1] + 1)
            fill(x + 4, p[2] - 1, 6, GY - p[2] + 1)
      color(lr, lg, lb)
      for p in pipes:
        x = p[0]
        if x < 320:
          # shine paints over the lip, so redo all of it then
          lw = PW + 1 if detail == 2 else w
          if x + lw > 0:
            fill(x - 1, p[1] - LH - 1, lw, LH + 1)
            fill(x - 1, p[2] - 1, lw, LH + 1)

    # ---- score and recycle ----
    for p in pipes:
      x = p[0]
      if not p[3] and x + PW < BX:
        p[3] = 1
        score += 1
        speed = min(MAXSPEED, SPEED + score * 2)
        gap = max(MINGAP, GAP - score)
        draw_score(score, max(best, score))
      elif x < -PW:
        other = p2 if p is p1 else p1
        p[0] = other[0] + SPACE
        p[1] = new_gap(other[1], gap)
        p[2] = p[1] + gap
        p[3] = 0


def speed_test():
  # Prints how many milliseconds each kind of call takes.
  def ms(f, n):
    t = now()
    for i in range(n):
      f()
    return round((now() - t) / n, 2)
  a = ms(lambda: set_color(120, 200, 235), 50)
  b = ms(lambda: fill_rect(280, 100, 6, 6), 50)
  c = ms(lambda: fill_rect(280, 0, 6, 180), 50)
  e = ms(lambda: get_key(0), 50)
  g = ms(lambda: time.sleep(0.005), 20)
  clear()
  disp_clr()
  print("color", a)
  print("small", b)
  print("tall", c)
  print("key", e)
  print("sleep5", g)
  try:
    use_buffer()
    b = ms(lambda: fill_rect(280, 0, 6, 180), 50)
    c = ms(paint_buffer, 10)
    print("buf tall", b)
    print("buf paint", c)
  except Exception as x:
    print("no buffer", x)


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
  fps = 0
  disp_clr()
  draw_scene(0, best)
  detail = pick_detail()
  draw_bird(20, BIRD)
  panel([TITLE, "Any key: flap", "CLEAR: quit"])
  k = wait_tap()
  if k == DEL:
    speed_test()
    return
  while k != CLEAR:
    score, fps, quit = play(best, detail)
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
  print("FPS:", fps, "detail:", detail)


main()
