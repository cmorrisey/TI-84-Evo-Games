# SKATE

An endless street skating game for the TI-84 Evo's built-in Python App. [Back to both games](../README.md)

![Simulated gameplay](preview.gif)

## Controls

`enter` jumps. The arrows do tricks, and what they do depends on where you are.

| Arrow | In the air | Flicked to the opposite arrow | Rolling | On a ledge |
|---|---|---|---|---|
| Left | Kickflip, 100 | 360 flip, 250 | Revert, 60 | Boardslide, 60 |
| Right | Heelflip, 100 | Laser flip, 250 | Powerslide, 60 | Boardslide, 60 |
| Up | Shove-it, 80 | 360 spin, 200 | Nose manual, 40 and up | Nosegrind, 60 |
| Down | Indy grab, 60 | Christ air, 300 | Manual, 40 and up | 5-0 grind, 60 |

- **Flick:** tap one arrow, then the opposite one within a third of a second. The second arrow turns the small trick into the big one. The idea comes from the stick controls in EA's Skate games.
- **Manuals:** hold the arrow to keep it going. After about 1.3 seconds it wobbles, and at 2 seconds you fall. Hold up or down while landing to go straight into one.
- **Nollie:** jump out of a nose manual or a nosegrind for an extra 50.
- **On the title screen:** any arrow shows this list, and `del` runs a speed test.
- **`clear`** quits and shows the frame rate.

## Scoring

- Every trick, grind and coin adds one to your chain, and the chain multiplies your points. It carries over from jump to jump.
- A plain jump with nothing in it loses the chain.
- Each rolling or ledge trick counts once until you land another jump.
- Coins float over ledges and in some of the gaps. 100 points each, times the chain.
- A chain of 20 is the top multiplier and turns on TANK MODE.
- Land in the middle of a trick and you bail.
- It speeds up from the 8th obstacle to the 60th, then stays there.

## Change it

The name, the speeds and every trick (points, length, pictures) are in the tables at the top of `SKATE.py`. The skater is drawn in `make_images.py` and the wall in `backdrop.py`. If the graffiti is too strong on your screen, lower `FADE` there.

## Put it on the calculator

Send `SKATE.py` and the 31 `.8xv2` pictures in `images`, the same way as [FLAPPY](../flappy/README.md#put-it-on-the-calculator): pictures to **ARCHIVE**, `SKATE` to **RAM**.

## Test it on a computer

Both need Pillow.

- `python3 skate/sim.py` plays the real game with bots and checks every frame.
- `python3 skate/trick_test.py` presses exact buttons and checks that each trick comes out.

On a real Evo the first version ran at 32 frames per second and the second at 35. This version, with the full trick list and the painted wall, simulates at 28 to 31 and has not been on the calculator yet.
