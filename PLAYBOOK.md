# TI-84 Evo game playbook

What building FLAPPY taught us, so the next game starts from the answers. Read this before writing any code.

**How sure is each fact?** *Measured* = on our own calculator. *Others* = reported by other Evo projects. *Unknown* = nobody we found has tested it.

## The one rule

**Every drawing command costs about 8 to 11 ms, almost no matter how big it is.** Even changing the pen color. Python itself is only about 3 ms of a frame. So frame rate = how many commands you use per frame.

| Things that move each frame (one picture each) | Rough FPS |
|---|---|
| 2 | 35 to 40 |
| 3 (FLAPPY) | 28 |
| 4 | 21 |
| 5 | 17 |

Plan for **3 moving things**. If an idea needs more, change the idea first, not the code.

## What each command costs (measured, ms)

| Command | Cost |
|---|---|
| `set_color` | 7.3 |
| `fillRect`, any size | 8.3 |
| `draw_text` | 6.7 |
| `drawImage`, 24 x 28 | 9.3 |
| `drawImage`, 12 x 186 | 9.8 |
| `drawImage`, 36 x 186 | 11.3 |
| `get_key(0)` | 0.1 to 0.2 |
| `getPixel` | 0.05 (others) |

Another person's Evo measured 4 to 6 ms per command. Ours has always been tested plugged into USB, so try one speed test unplugged.

## Drawing without flicker

1. **Everything that moves is a picture that carries its own eraser.** Add a strip of background color on the side it moves away from, at least as wide as its biggest step. One command then draws the new spot and wipes the old one.
2. **Never erase first and draw second.** That gap is the flicker that caused motion sickness.
3. **Cap the time step** so nothing can move farther in one frame than its strip is wide.
4. **Use see-through areas** (palette color 0) so a big picture can pass over something without touching it.
5. **Keep every picture fully on screen.** What happens past the edge is *unknown*. For things sliding in, use a second picture of just their left part. For things sliding out on the left, park at 0 and wipe from the right.
6. **When a picture first appears at an edge, stamp it once flush with that edge**, or a few old columns stay behind.
7. **Leave the background still.** A long shape that is plain in the middle only needs its ends redrawn.
8. **Remember the pen color** and skip `set_color` when it would not change.
9. **Spread score updates over several frames** (wipe on one, write on the next).

## Screen and call facts

- Python gets 320 x 210. `ti_graphics` rows start 30 lower than `ti_draw` rows, because of the status bar.
- `ti_draw.fill_rect(x, y, w, h)` paints only the inside, and w or h under 2 is an error. `ti_graphics.fillRect` is exact.
- A rectangle that runs past the bottom was silently not drawn (measured). That caused the garbled score.
- `draw_text(x, y, s)`: y is the bottom. Ink lands on rows y-17 to y-3, 10 pixels per character, background is not cleared.
- `use_buffer()` fails with "Unsupported operation" (measured). There is no double buffering.
- The real screen shows colors much more saturated than a computer preview. Use big shapes and strong outlines; small details vanish.

## Buttons

- `get_key(0)` returns a key only if it is down at that instant. Poll it between drawing commands and in the spare time at the end of a frame, and remember the last press. Never `sleep` during play.
- A held key first repeats after about 0.45 s, then every 0.1 s. Design for **taps**, not "hold to jump higher".
- On game over: ignore keys briefly, wait for a quiet moment, then accept a press. Otherwise a held key restarts the game.

## Python limits

- MicroPython, about Python 3.4 syntax: no f-strings. `time` has `monotonic`, `sleep`, `ticks_ms`, `ticks_diff`.
- About 160 KB of memory for the program and its data (others). Pictures live outside that.
- No C or assembly: TI blocks both (others).
- Save a best score with `store_list` and read it with `recall_list`.

## Files and sending

- Pictures are `.8xv2` files made by each game's `make_images.py`, using `tools/evo_image.py`. Names: up to 8 letters and digits.
- [connectevo.ti.com](https://connectevo.ti.com) in Chrome. **Pictures go to ARCHIVE** (RAM is refused), the `.py` goes to RAM. Check **Replace existing content**.
- Hand over one zip, and list missing pictures at startup.
- If any picture changes, resend them all. Old and new mixed will smear.

## How we work

1. **Pitch:** one sentence, one button if possible, at most 3 moving things.
2. **Measure:** time any new kind of command on the calculator first. Keep a speed test in the game (`DEL` on the title).
3. **Build with a simulator** ([`flappy/sim.py`](flappy/sim.py), [`skate/sim.py`](skate/sim.py)) that uses the measured times, compares every finished frame to a perfect drawing, and fails on anything off screen.
4. **Tune difficulty with bots:** a near-perfect one proves it is fair, a sloppy one with human reaction time shows how hard it feels.
5. **Play it for real.** Report the FPS, a video, the speed test photo, and what feels wrong.
6. **Fix the biggest complaint first,** then repeat. Art and polish come last.

What each round taught us:

| Round | Real result | Lesson |
|---|---|---|
| 1. Rectangles | felt like 10 to 15 FPS | Looks fine on a computer means nothing |
| 2. Fewer rectangles | 7 FPS, flicker | Measure commands before optimizing |
| 3. Still pipes, picture bird | 33 FPS | Pictures cost about the same as rectangles |
| 4. Pipes as pictures | 28 FPS, smooth scrolling | Put the eraser inside the picture |
| 5. Speed ramp and new art | the finished game | Set the top speed with bots, not guesses |

## Where the limits are

- **Chip:** ARM Cortex-M33 at 156 MHz, 1.5 MB of RAM, 16 MB of flash (others, from work on Evo emulators).
- **FLAPPY** spends about 90% of each frame waiting on 3 drawing commands. Its game logic barely registers.
- So there is little frame rate left to win, but **plenty of room for smarter game logic**: physics, combos, level generation, enemies that think.

## Second game: SKATE

[`skate/`](skate/) was built from this playbook: one skater picture, one picture per obstacle, tap controls, and trick combos that are pure logic. The simulator said 30 FPS and a real Evo measured 32 (color 7.5 ms, fill 8.1, text 6.7, skater 9.8, cone 9.2, ledge 10.1, key 0.1). With coins and graffiti added, one real run measured 35. New things it adds:

- **A smarter eraser.** `eraser()` in `skate/make_images.py` puts background only just right of each painted pixel, so an oddly shaped obstacle wipes its trail without touching what is beside it.
- **Two kinds of jump picture.** In open air the picture has background above and below. Near the ground it has background above only, so it never paints over the street.
- **One painted backdrop.** The whole scene is a single 320 x 160 picture, drawn once per run. It looks full, but it is plain wall in the skater's column and in the rows where coins and obstacles slide, so the erasers still match. `backdrop.py` checks that pixel by pixel. Everything on the wall stays within 40 of the wall color so it sits back.
- **Every key counts.** Presses go in a short list, so two fast taps in one frame are both kept. An arrow pressed too early is saved for about 0.2 seconds.
- **Telling a hold from a tap.** A held key only reports again after 0.45 seconds and then every 0.1. The same key again within 0.55 seconds is treated as still held, which makes "hold to manual" work.
- **More tricks cost nothing.** A trick is a row in a table plus one or two small pictures. The frame is still one picture for the skater.
- **Memory:** the 21 KB `SKATE.py` ran in a 110 KB heap on desktop MicroPython.
