# FLAPPY

A one-button Flappy Bird style game for the TI-84 Evo's built-in Python App. [Back to both games](../README.md)

![Simulated gameplay](preview.gif)

## Controls

- Any key: flap (`enter` and up arrow are comfortable)
- `clear`: quit. The exit screen shows the best score and frames per second.
- `del` on the title screen: speed test. It prints how many milliseconds each drawing command takes.

## Put it on the calculator

You need 14 files: `FLAPPY.py` and the 13 `.8xv2` pictures in [`images`](images).

1. Plug the calculator into the computer with a USB cable that carries data. Turn the calculator on.
2. In Chrome, open <https://connectevo.ti.com> and click **CONNECT TO CALCULATOR**. Pick the TI-84 Evo.
3. Click **SEND FILES**, then **SEND TO CALCULATOR**. Choose all 14 files. **Set LOCATION to ARCHIVE for the 13 pictures** (the Evo refuses pictures sent to RAM). Leave `FLAPPY` on RAM. Then send them. When updating, check **Replace existing content**.
4. On the calculator, press `prgm`, open the **Python App**, highlight `FLAPPY`, and run it.

If any pictures are missing, the game lists them and stops.

## Speed

The first 30 points scroll at a steady 105 pixels a second. From there it speeds up a little with every pipe, about 116 at 50 points and 127 at 70, until it reaches 158 at 125 points and stays there. Gap size never changes. The numbers are at the top of `FLAPPY.py`.

## Change it

Title, gravity, and speed are at the top of `FLAPPY.py`. The bird, the pipes, the gap size, and the sky color are built into the pictures: change them in `make_images.py`, run it, copy the same numbers into `FLAPPY.py`, and send the pictures again.

## How the redesign went

| Version | How it draws | Measured on a real TI-84 Evo |
|---|---|---|
| Scrolling pipes made of rectangles | about 20 commands a frame | 7 FPS, visible flicker |
| Pipes hold still, bird is a picture | about 3 commands a frame | 33 FPS |
| Scrolling pipes, each pair is one picture | about 3 commands a frame | 28 FPS, no flicker |

## How it scrolls

On a real Evo every drawing command takes about 8 ms, whether it is a color change, one small rectangle, or a picture, and the screen cannot be buffered. Drawing scrolling pipes out of rectangles took about 20 commands a frame: 7 frames per second, with visible flicker.

Here each pair of pipes is one picture with a see-through gap, and it carries a strip of sky that paints over where it just was. Moving a pair is one command, so a frame is about 3 commands. `EDGE` pictures are the left part of the same pipes, used while they slide in, because it is not documented what the Evo does with a picture that hangs off the screen.

## Test it on a computer

`python3 flappy/sim.py` (needs Pillow) runs the real game against fake TI modules that use timings measured on a real Evo. It checks every finished frame pixel by pixel. The scrolling version ran at 28 frames per second on a real Evo, and the simulator gives 27 to 28. The speed ramp and the chick have only been simulated so far.
