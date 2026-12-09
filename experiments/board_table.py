"""Rajat's question: what if the state is the whole board, like a chess position?
Policy: one row of 25 scores for EVERY board it meets (a lookup table keyed by S_t = cells used so far).
Same REINFORCE, same baseline, same 20,000 games, 5 seeds as Part 5. Compare with Part 5 (blind) and Part 6 (one feature).
Run: python3 experiments/board_table.py   (writes results/board_table.json)
"""
import json, math, pathlib, random
import experiment as E

R = pathlib.Path(__file__).resolve().parent.parent


def run(seed, lr, episodes=E.EPISODES, beta=0.05):
    rng = random.Random(seed)
    theta = {}                                   # board (tuple of used cells, in order) -> 25 scores
    baseline, first_hit = None, None
    for ep in range(episodes):
        pl, traj = [], []
        for t in range(len(E.BLOCKS)):
            s = tuple(pl)
            row = theta.setdefault(s, [0.0] * (E.N * E.N))
            ok = E.mask(t, set(pl))
            p = E.softmax([row[c] for c in ok])
            r = rng.random(); acc = 0.0; k = len(ok) - 1
            for i, pi in enumerate(p):
                acc += pi
                if r <= acc:
                    k = i; break
            traj.append((row, ok, p, k)); pl.append(ok[k])
        reward = -E.wirelength(pl)
        if baseline is None:
            baseline = reward
        adv = reward - baseline
        baseline += beta * (reward - baseline)
        for row, ok, p, k in traj:
            for i, c in enumerate(ok):
                row[c] += lr * adv * ((1.0 if i == k else 0.0) - p[i])
        if first_hit is None and -reward == 17:
            first_hit = ep + 1
    # the policy's own answer: follow the most likely cell, board by board
    pl = []
    for t in range(len(E.BLOCKS)):
        row = theta.get(tuple(pl), [0.0] * (E.N * E.N))
        ok = E.mask(t, set(pl))
        pl.append(max(ok, key=lambda c: row[c]))
    by_step = [0] * len(E.BLOCKS)
    for s in theta:
        by_step[len(s)] += 1
    return {"seed": seed, "lr": lr, "final": E.wirelength(pl), "first_hit": first_hit,
            "boards_seen": len(theta), "boards_seen_by_step": by_step}


if __name__ == "__main__":
    possible = [1]
    for t in range(1, len(E.BLOCKS)):
        possible.append(possible[-1] * (E.N * E.N - (t - 1)))   # boards before step t: 25*24*...
    out = {"possible_boards_by_step": possible,
           "lr_0.02": [run(s, 0.02) for s in range(5)],
           "lr_0.002": [run(s, 0.002) for s in range(5)]}
    (R / "results/board_table.json").write_text(json.dumps(out, indent=1))
    print("possible boards by step:", possible, "total", sum(possible))
    for k in ("lr_0.02", "lr_0.002"):
        for r in out[k]:
            print(k, r["seed"], "final", r["final"], "first 17 at", r["first_hit"], "boards seen", r["boards_seen"], r["boards_seen_by_step"])
