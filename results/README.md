# Results

Every number on the website comes from these files. Each was written by the script named next to it, and re-running the script from this repo gives the same file.

| File | Written by | What |
|---|---|---|
| `results.json` | `experiments/experiment.py` | brute force, random, greedy, annealing, both REINFORCE agents with learning curves |
| `board_table.json` | `experiments/board_table.py` | the per-board table, at two learning rates |
| `wiremask.json` | `experiments/wiremask.py` | WireMask-BBO, fixed and free block order |
| `s56.json` | `film/make_data.py 6` | AlphaChip's forward pass on board S3: features, 3 GCN rounds, the 56 numbers |

## The exact answer

- Legal layouts: 16 × 24 × 23 × 22 × 21 × 20 = **81,607,680**
- Best score: **17**, reached by 152 layouts
- Random layouts (10,000): average 51.0, best 20, worst 90
- Greedy: 18

## Five seeds each

| Method | Seed 0 | Seed 1 | Seed 2 | Seed 3 | Seed 4 |
|---|---|---|---|---|---|
| Simulated annealing, final | 17 | 17 | 18 | 17 | 17 |
| Annealing, evaluations to first 17 | 2373 | 548 | never | 851 | 521 |
| Blind REINFORCE, final | 21 | 18 | 17 | 18 | 21 |
| Blind REINFORCE, game of first 17 | 7,057 | 5,054 | 4,172 | 7,623 | 12,173 |
| Board-aware REINFORCE, final | 17 | 17 | 17 | 17 | 17 |
| Board-aware REINFORCE, game of first 17 | 47 | 28 | 74 | 68 | 37 |
| Board-aware REINFORCE, learned weight | 2.68 | 2.14 | 2.31 | 2.33 | 2.43 |
| WireMask-BBO fixed order, final | 18 | 18 | 18 | 18 | 18 |
| WireMask-BBO free order, final | 17 | 17 | 17 | 17 | 17 |
| WireMask-BBO free order, tries to 17 | 15 | 6 | 17 | 11 | 5 |

REINFORCE runs play 20,000 games each. Annealing takes about 0.008 s a run, board-aware REINFORCE about 2.4 s, WireMask-BBO about 0.04 s.

## The per-board table

Possible boards after each step: 1 + 25 + 600 + 13,800 + 303,600 + 6,375,600 = **6,693,626**.

| Learning rate | Finals | Game of first 17 | Boards met |
|---|---|---|---|
| 0.02 | 18, 21, 18, 21, 21 | never, never, never, never, 1181 | 2,300, 3,000, 3,026, 2,670, 3,005 |
| 0.002 | 21, 18, 18, 18, 18 | never, never, never, never, never | 28,542, 30,035, 25,445, 25,071, 27,568 |

## Block order

132 of the 720 orders can reach 17. None of the orders that start Core, Cache, Accel can. One order that does: Core, Cache, MemCtrl, DMA, Accel, IO.
