# Shortest Path Blitz — Fastest Solver

[![make.fun · u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/dita-nih/shortest-path-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/dita-nih/shortest-path-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Exact single-source shortest-path solver for large sparse directed graphs
with non-negative integer edge weights, written for the make.fun bounty
**"Shortest Path Blitz: Fastest Solver Wins"**. Python 3.13, standard
library only, deterministic.

## Input / output

One case arrives on standard input:

```
N M Q
u v w        (M lines, directed edge u -> v of weight w)
s t          (Q lines, one query each)
```

Node ids are 0-based; a 1-based case (some id equals `N`) is detected and
shifted automatically. For every query the program writes one line: the
exact minimum total weight from `s` to `t`, or `-1` when `t` is
unreachable from `s`. (`s == t` answers `0`.)

If standard input is empty, the program instead reads the single `*.in`
file under `MAKEFUN_INPUT_DIR` (default `/input`), the layout the make.fun
grader uses.

## Method

- **Fast I/O**: the whole input is read and parsed in one pass with
  `map(int, data.split())`.
- **One search per distinct source**: queries are grouped by source, so
  a source shared by many queries is searched once, with early exit as
  soon as every target of that source is settled. A source with a single
  target is matched by direct comparison on pop, with no dict at all.
- **Two search engines**: 0-1 BFS with a deque when every edge weight is
  0 or 1, otherwise Dijkstra with a binary heap.
- **Adaptive bidirectional Dijkstra** (heap mode): for a source with a
  single target, once a forward run proves expensive (thousands of nodes
  reached) a reverse graph is built lazily — only when a later lone-target
  query can actually use it — and those queries then run bidirectional
  search (forward heap + backward heap, stopping when the two frontiers
  meet), which explores far less of a huge graph. Small cases never pay
  for the reverse graph.
- **Distance arrays**: fresh per source while the total allocation stays
  bounded (N × sources), otherwise one array is reused with a
  touched-list reset, which stays cheap when each run reaches only a
  small part of a huge graph.
- **Deterministic**: binary-heap Dijkstra with `(distance, node)` entries,
  no wall clock, no randomness, no hash-order dependence — the same input
  gives byte-identical output on every run.

## Run

```sh
python3 main.py < case.in
```

## Files

- `main.py` — the entrypoint the grader runs (`python3 -P -s main.py`).
- `LICENSE` — MIT.
