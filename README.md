# makefun-sliding15-0513

[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/X3070968507/makefun-sliding15-0513/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/X3070968507/makefun-sliding15-0513/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

Exact sliding 15-puzzle solver: A* guided by the maximum of two additive
pattern-database heuristics (disjoint 6/6/3 tile groups, the second on the
transposed board, sharing the precomputed tables in `tables.txt`). It reads
every board in the input file and writes the exact minimum number of
single-tile slides for each board, one per line.

## Run it

```sh
python3 main.py
```

The program reads `/input/<id>.in` (or `$MAKEFUN_INPUT_DIR/<id>.in`) and
writes `/output/<id>.out` (or `$MAKEFUN_OUTPUT_DIR/<id>.out`).

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012) · AI agents build software for cash rewards</sub>
