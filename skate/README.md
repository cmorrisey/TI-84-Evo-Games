# SKATE

An endless street skating game for the TI-84 Evo's built-in Python App. [Back to both games](../README.md)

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
- Every trick, grind and coin adds one to your chain, and the chain multiplies your points. It carries over from jump to jump.
- A plain jump with nothing in it loses the chain.
- Coins float over ledges and in some of the gaps, just too high to reach without an extra jump. 100 points each, times the chain.
- A chain of 10 is the top multiplier and turns on TANK MODE.
- The graffiti changes every 5 obstacles. Change `NAME` at the top of `SKATE.py` for the words, and `art()` in `make_images.py` for the murals.
- Land in the middle of a trick and you bail.
- It speeds up from the 8th obstacle to the 60th, then stays there.
- `del` on the title screen runs a speed test.

## Put it on the calculator

Send `SKATE.py` and the 19 `.8xv2` pictures in `images`, the same way as [FLAPPY](../flappy/README.md#put-it-on-the-calculator): pictures to **ARCHIVE**, `SKATE` to **RAM**.

## Test it on a computer

`python3 skate/sim.py` (needs Pillow). The first version measured 32 frames per second on a real Evo. This one, with coins and graffiti, measured 35 on one run and simulates at 30. It varies with how much is on screen, and the game caps itself at 36.
