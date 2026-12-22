# FLAPPY for the TI-84 Evo

A one-button Flappy Bird style game for the calculator's built-in Python App.

![Simulated screenshot](screenshot.png)

## Put it on the calculator

1. Download `FLAPPY.py`.
2. Plug the calculator into the computer with a USB cable that carries data (some only charge). Turn the calculator on.
3. In Chrome, open <https://connectevo.ti.com> and click **CONNECT TO CALCULATOR**. Pick the TI-84 Evo.
4. Click **SEND FILES**, then **SEND TO CALCULATOR**. Choose `FLAPPY.py` and send it.
5. On the calculator, press `prgm`, open the **Python App**, highlight `FLAPPY`, and run it.

## Controls

- Any key: flap (`enter` and up arrow are comfortable)
- `clear`: quit. The exit screen shows the best score and frames per second.

## Change it

Colors, title, gravity, speed, and gap size are all at the top of `FLAPPY.py`.

## Test it on a computer

`python3 tests/sim.py` (needs Pillow) runs the real game against fake TI modules with a bot playing. It has not been confirmed on a real calculator yet.
