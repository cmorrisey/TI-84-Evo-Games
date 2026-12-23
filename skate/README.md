# SKATE for the TI-84 Evo

An endless street skating game for the calculator's built-in Python App.

![Simulated gameplay](preview.gif)

## Controls

| Key | On the ground | In the air |
|---|---|---|
| Up or `enter` | Ollie | Pressed just before landing: ollie again right away |
| Left | | Kickflip, 100 points |
| Right | | 360 spin, 150 points (slowest) |
| Down | | Grab, 50 points (fastest) |
| `clear` | Quit and show the frame rate | |

- Jump over cones and hydrants. Land on a ledge to grind it.
- Tricks and grinds build a combo: points times the number of tricks. It counts only when you roll away.
- Land in the middle of a trick and you bail.
- It speeds up from the 8th obstacle to the 60th, then stays there.
- `del` on the title screen runs a speed test.

## Put it on the calculator

Send `SKATE.py` and the 13 `.8xv2` pictures in `images`, the same way as [FLAPPY](../README.md#put-it-on-the-calculator): pictures to **ARCHIVE**, `SKATE` to **RAM**.

## Test it on a computer

`python3 skate/sim.py` (needs Pillow). Simulated at 30 frames per second. Not yet run on a real Evo.
