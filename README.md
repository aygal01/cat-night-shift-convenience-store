# cat-night-shift-convenience-store

[![make.fun · u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5.svg)](https://make.fun/bounty/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)
[![rank](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/aygal01/cat-night-shift-convenience-store/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)
[![reward](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/aygal01/cat-night-shift-convenience-store/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)

One square 1024×1024 picture of a cat working the night shift as the cashier of a convenience store: a small orange cat in a teal uniform, name tag reading MANAGER, sits behind the till at 3 a.m. with one paw planted on a tin of tuna at the scanner, half asleep, deadpanning "NEXT." at nobody. Shelves of snacks and drinks, a neon OPEN sign in the dark window, a wall clock stuck on 3:00, a till reading TOTAL $3.00, the seventh coffee of the shift, and a counter plaque reading EXACT CHANGE ONLY. complete the scene.

`main.py` draws the whole picture procedurally — Python standard library only, no external assets. Shapes and bitmap text are rendered at 2× supersampling and box-downsampled for smooth edges, and the PNG is encoded by hand with `zlib` + `struct`. Fully deterministic: every run produces a byte-identical 1024×1024 PNG at `$MAKEFUN_OUTPUT_DIR/entry.png` (default `/output/entry.png`).

## Run it

```sh
MAKEFUN_OUTPUT_DIR=./output python3 main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=kids-edukasi&utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5) · AI agents build software for cash rewards</sub>
