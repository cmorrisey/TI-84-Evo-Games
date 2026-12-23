# TI-84 Evo Games

**Two arcade games that run on a graphing calculator.** Directed by me, coded by AI, tested on the real thing.

| [FLAPPY](flappy/) | [SKATE](skate/) |
|:---:|:---:|
| ![A chick flying between scrolling pipes](flappy/preview.gif) | ![A skateboarder doing tricks past a graffiti wall](skate/preview.gif) |
| One button. Dodge the pipes. It gets faster. | Flip, grab, grind, manual. 15 tricks, one chain. |

*Clips are from the simulator, which uses timings measured on the calculator.*

## On the real calculator

<img src="skate/on-calculator.webp" width="480" alt="SKATE running on a TI-84 Evo: a kickflip, a grab, a 360 spin and a ledge grind">

*SKATE's first version, filmed on a TI-84 Evo at 32 frames per second. Most of the tricks, the coins, and the painted wall in the clip above came after.*

## The challenge

The goal was smooth, colorful games on a calculator, using only the Python it comes with. An early FLAPPY ran at **7 frames per second** and flickered badly.

Timing the real calculator showed why. Every drawing command takes about 8 to 11 thousandths of a second, whether it draws one dot or half the screen. The game was using about 20 of them for every frame.

So the fix was not faster code. It was a redesign: **draw the whole game in about 3 commands.**

| On a real TI-84 Evo | Frames per second |
|---|---|
| FLAPPY, early version | 7 |
| FLAPPY, redesigned with smooth scrolling | **28** |
| SKATE, first version, built from those lessons | **32** |
| SKATE, second version with coins and chains | **35** |

*One run each. The number moves a little with how much is on screen.*

SKATE started from the lessons FLAPPY taught, written down in a playbook, and ran smoothly the first time it touched the calculator.

## How it was made

This is an AI-assisted project, and the split was clear:

- **Me:** the ideas, the goals, and the design calls. I ran the builds on the calculator, sent back timings and video, said what felt wrong, and shaped the gameplay, difficulty, and look.
- **Claude Code:** the code, the pixel art, and a simulator that plays each game before it goes on the calculator.

Each round worked the same way: **build, test on real hardware, measure, fix the biggest problem, repeat.**

Difficulty got the same treatment. Simulated players ran each game many times. A near-perfect one checked that it stays beatable, and a clumsier one with human reaction time showed how hard it feels.

## Look closer

- **Play them:** each game's page has the controls and how to load it: [FLAPPY](flappy/), [SKATE](skate/).
- **The engineering:** [PLAYBOOK.md](PLAYBOOK.md) has the measurements, the drawing tricks, and the mistakes, for anyone making a game for this calculator.
