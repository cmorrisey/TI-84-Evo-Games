# FLAPPY for the TI-84 Evo

A one-button Flappy Bird style game for the calculator's built-in Python App.

![Simulated screenshot](screenshot.png)

## Put it on the calculator

1. Download `FLAPPY.py`.
2. Plug the calculator into the computer with a USB cable that carries data (some only charge). Turn the calculator on.
3. In Chrome, open <https://connectevo.ti.com> and click **CONNECT TO CALCULATOR**. Pick the TI-84 Evo.
4. Click **SEND FILES**, then **SEND TO CALCULATOR**. Choose `FLAPPY.py` and send it. When updating, check **Replace existing content**.
5. On the calculator, press `prgm`, open the **Python App**, highlight `FLAPPY`, and run it.

## Controls

- Any key: flap (`enter` and up arrow are comfortable)
- `clear`: quit. The exit screen shows the best score, frames per second, and pipe detail level.
- `del` on the title screen: speed test. It prints how many milliseconds each drawing command takes.

The game times the calculator at startup and draws fancier pipes only if it can keep up.

## Change it

Colors, title, gravity, speed, and gap size are all at the top of `FLAPPY.py`.

## Test it on a computer

`python3 tests/sim.py` (needs Pillow) runs the real game against fake TI modules with a bot playing. The first version ran on a real TI-84 Evo. The faster drawing code has only been tested in the simulator so far.
