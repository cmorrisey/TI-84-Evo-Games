# FLAPPY for the TI-84 Evo

A one-button Flappy Bird style game for the calculator's built-in Python App.

![Simulated screenshot](screenshot.png)

The pipes hold still and the bird flies through them. When it leaves the right side it comes back in on the left, where the pipes have already been swapped for new ones.

## Put it on the calculator

You need four files: `FLAPPY.py`, and `BIRDUP.8xv2`, `BIRDDN.8xv2`, `BIRDKO.8xv2` from the `images` folder.

1. Plug the calculator into the computer with a USB cable that carries data. Turn the calculator on.
2. In Chrome, open <https://connectevo.ti.com> and click **CONNECT TO CALCULATOR**. Pick the TI-84 Evo.
3. Click **SEND FILES**, then **SEND TO CALCULATOR**. Choose all four files. **Set LOCATION to ARCHIVE for the three `BIRD` images** (the Evo refuses images sent to RAM). Leave `FLAPPY` on RAM. Then send them. When updating, check **Replace existing content**.
4. On the calculator, press `prgm`, open the **Python App**, highlight `FLAPPY`, and run it.

Without the images the game still runs, but with a plain block for a bird and at about half the frame rate.

## Controls

- Any key: flap (`enter` and up arrow are comfortable)
- `clear`: quit. The exit screen shows the best score and frames per second.
- `del` on the title screen: speed test. It prints how many milliseconds each drawing command takes and whether the bird images were found.

## Change it

Colors, title, gravity, speed, and gap size are at the top of `FLAPPY.py`. The bird is drawn in `tools/make_images.py`; run it to rebuild the image files. If you change `SKY`, change it in both files.

## Why the pipes do not scroll

On a real Evo every drawing command takes about 8 ms, even a color change, and the screen cannot be buffered. Scrolling pipes needed about 20 commands a frame, which gave 7 frames per second with visible flicker. Holding the pipes still takes 3 commands a frame.

## Test it on a computer

`python3 tests/sim.py` (needs Pillow) runs the real game against fake TI modules that use timings measured on a real Evo. It checks every finished frame pixel by pixel. The scrolling version ran on a real Evo; this version has only been simulated so far.
