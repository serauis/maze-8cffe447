# Fastest Python 3.13 Maze Shortest-Path Solver

[![make.fun · u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/serauis/maze-8cffe447/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/serauis/maze-8cffe447/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

Entry for the make.fun contest
[Fastest Python 3.13 Maze Shortest-Path Solver](https://make.fun/c/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447).

`main.py` reads the mazes from `$MAKEFUN_INPUT_DIR/<id>.in` (fallback
`/input`) and writes one shortest-path length (or `-1`) per maze to
`$MAKEFUN_OUTPUT_DIR/<id>.out` (fallback `/output`). Python 3.13,
standard library only.

## Algorithm

A hybrid of two exact searches, chosen per maze from cheap statistics
(wall share from a strided sample, Manhattan distance, grid size):

- **Bitset BFS** — the whole grid is one Python int, one bit per cell
  with an extra wall column per row so shifts never wrap. Each level
  dilates the frontier with four big-int shifts
  (`<<1 | >>1 | <<w | >>w`) masked by the cells not yet reached, so a
  level costs grid-size time regardless of frontier width. This wins
  on open, random-wall, pillar, room and looped mazes. It starts from
  whichever endpoint comes first in the file, keeping the frontier
  int small while it grows, and checks for the target with a
  `bit_length` filter before the full mask test.
- **Bidirectional cell BFS** over a list grid, always expanding the
  smaller frontier (the first step from one visited ball into the
  other gives the exact distance). This wins on perfect mazes, long
  corridors and dense/no-path mazes.

The bitset search escapes to the cell search if its frontier stays
tiny and stops growing (a corridor, where bitset time would grow
with path length x grid size) or if it runs past 1.6x the Manhattan
distance (a twisting near-percolation maze). Dense random walls near
40% are routed to the cell search up front, separated from looped
mazes at the same wall share by the share of horizontally adjacent
wall pairs. Trivial cases (adjacent endpoints, no walls, one row or
column, an enclosed endpoint) are answered directly.

## Local benchmark

Synthetic mazes at hidden-test scale (200k-320k cells), median/min
process time on the build machine (Python 3.12; relative numbers
only), against a plain deque BFS reference, the cell search alone and
the bitset search alone:

| case | reference | cell | bitset | hybrid |
|---|---|---|---|---|
| random walls 12-37% | 115-145 ms | 37-68 ms | 32-38 ms | 32-38 ms |
| looped mazes | 89-108 ms | 32-48 ms | 28-29 ms | 29-33 ms |
| perfect maze 551x551 | 94 ms | 33 ms | (path x grid) | 33 ms |
| serpentines width 1-8 | 75-118 ms | 61-65 ms | (path x grid) | 63-66 ms |
| pillars / rooms | 132-145 ms | 65-69 ms | 40-41 ms | 40-41 ms |
| wall line / diagonal, no path | 65-78 ms | 59-69 ms | 11-25 ms | 11-26 ms |
| open 1% walls | 160 ms | 84 ms | 45 ms | 45 ms |
| dense 55%, no path | 0.7 ms | 1.4 ms | 1.0 ms | 1.4 ms |

Total over the 20 synthetic cases: reference 2194 ms, cell alone
1084 ms, hybrid 784 ms. All three public examples reproduce exactly,
and the solver matches a plain BFS reference on ~3900 fuzz mazes
(random, perfect/looped, pillar and wall-line shapes, including
1xN and Nx1).
