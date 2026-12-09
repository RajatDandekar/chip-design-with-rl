"""A tiny chip placer, pure Python (no numpy). Every number in the lesson comes from here.

Chip:     a 5 x 5 grid of cells (the canvas).
Blocks:   6 one-cell blocks, placed in a fixed order (biggest-first in AlphaChip; here by number of wires).
Netlist:  7 two-pin wires with weights (how many signals run between the two blocks).
Rule:     the IO block must sit on the edge of the chip (a mask, like AlphaChip's density mask).
Reward:   minus the weighted wirelength, given only at the end of the episode.
Policy:   one row of logits per step over the 25 cells, masked, softmax  (a 'tabular' policy).
Training: REINFORCE with a moving-average baseline.

Baselines: random, greedy (each block next to what is already placed), simulated annealing,
and the true optimum by brute force (25*24*23*22*21*20 = 127,512,000 orderings).

Run: python3 experiments/experiment.py      (writes results/results.json)
"""
import itertools, json, math, pathlib, random, time

R = pathlib.Path(__file__).resolve().parent.parent
N = 5                                   # grid is N x N
CELLS = [(x, y) for y in range(N) for x in range(N)]
BLOCKS = ["Core", "Cache", "Accel", "DMA", "MemCtrl", "IO"]
NETS = [("Core", "Cache", 3), ("Core", "Accel", 2), ("Cache", "Accel", 1), ("Accel", "DMA", 2),
        ("DMA", "MemCtrl", 2), ("Cache", "MemCtrl", 2), ("MemCtrl", "IO", 3)]
IDX = {b: i for i, b in enumerate(BLOCKS)}
NETS_I = [(IDX[a], IDX[b], w) for a, b, w in NETS]
EDGE = [c for c in range(N * N) if CELLS[c][0] in (0, N - 1) or CELLS[c][1] in (0, N - 1)]


def dist(c1, c2):
    (x1, y1), (x2, y2) = CELLS[c1], CELLS[c2]
    return abs(x1 - x2) + abs(y1 - y2)


def wirelength(pl):
    """pl[i] = cell of block i. Weighted Manhattan length of all wires."""
    return sum(w * dist(pl[a], pl[b]) for a, b, w in NETS_I)


def legal(pl):
    return len(set(pl)) == len(pl) and pl[IDX["IO"]] in EDGE


def mask(step, used):
    ok = [c for c in range(N * N) if c not in used]
    if BLOCKS[step] == "IO":
        ok = [c for c in ok if c in EDGE]
    return ok


# ---------------------------------------------------------------- brute force
def brute_force():
    best, best_pl, count, hist = 10 ** 9, None, 0, {}
    for pl in itertools.permutations(range(N * N), len(BLOCKS)):
        if pl[IDX["IO"]] not in EDGE:
            continue
        count += 1
        wl = wirelength(pl)
        hist[wl] = hist.get(wl, 0) + 1
        if wl < best:
            best, best_pl = wl, pl
    n_best = hist[best]
    return best, list(best_pl), count, n_best, hist


# ---------------------------------------------------------------- baselines
def random_placement(rng):
    used, pl = set(), []
    for t in range(len(BLOCKS)):
        c = rng.choice(mask(t, used))
        pl.append(c); used.add(c)
    return pl


def greedy():
    used, pl = set(), []
    for t in range(len(BLOCKS)):
        best = None
        for c in mask(t, used):
            cost = sum(w * dist(c, pl[b if a == t else a]) for a, b, w in NETS_I
                       if (a == t and b < t) or (b == t and a < t))
            centre = dist(c, 12)  # tie-break toward the centre
            key = (cost, centre, c)
            if best is None or key < best:
                best = key
        pl.append(best[2]); used.add(best[2])
    return pl


def simulated_annealing(rng, steps=3000, t0=4.0, t1=0.05):
    pl = random_placement(rng)
    cur = wirelength(pl)
    best, best_pl, curve = cur, pl[:], []
    for k in range(steps):
        T = t0 * (t1 / t0) ** (k / steps)
        new = pl[:]
        i = rng.randrange(len(BLOCKS))
        if rng.random() < 0.5:                      # move one block to a free cell
            free = [c for c in mask(i, set(new[:i] + new[i + 1:]))]
            new[i] = rng.choice(free)
        else:                                       # swap two blocks
            j = rng.randrange(len(BLOCKS))
            new[i], new[j] = new[j], new[i]
        if not legal(new):
            continue
        wl = wirelength(new)
        if wl <= cur or rng.random() < math.exp((cur - wl) / T):
            pl, cur = new, wl
            if cur < best:
                best, best_pl = cur, pl[:]
        curve.append(best)
    return best, best_pl, curve


# ---------------------------------------------------------------- REINFORCE
EPISODES, LR = 20000, 0.02


def softmax(z):
    m = max(z)
    e = [math.exp(v - m) for v in z]
    s = sum(e)
    return [v / s for v in e]


def extra_wire(t, c, pl):
    """How much wire block t adds if put on cell c, given the blocks already placed (the 'board')."""
    return sum(w * dist(c, pl[b if a == t else a]) for a, b, w in NETS_I
               if (a == t and b < t) or (b == t and a < t))


def decode(theta, wb, sees_board):
    used, pl = set(), []
    for t in range(len(BLOCKS)):
        ok = mask(t, used)
        f = [extra_wire(t, c, pl) for c in ok] if sees_board else [0.0] * len(ok)
        z = [theta[t][c] - wb * fc for c, fc in zip(ok, f)]
        c = ok[max(range(len(ok)), key=lambda i: z[i])]
        pl.append(c); used.add(c)
    return wirelength(pl), pl


def reinforce(seed, episodes=EPISODES, lr=LR, beta=0.05, norm=False, sees_board=False, lr_w=None):
    rng = random.Random(seed)
    var = None
    wb = 0.0                                        # weight on the board feature (learned)
    lr_w = lr if lr_w is None else lr_w
    theta = [[0.0] * (N * N) for _ in BLOCKS]       # one row of logits per step
    baseline, curve, best, best_pl, first_hit, answers = None, [], 10 ** 9, None, None, []
    for ep in range(episodes):
        used, pl, traj = set(), [], []
        for t in range(len(BLOCKS)):
            ok = mask(t, used)
            f = [extra_wire(t, c, pl) for c in ok] if sees_board else [0.0] * len(ok)
            p = softmax([theta[t][c] - wb * fc for c, fc in zip(ok, f)])
            r = rng.random(); acc = 0.0; k = len(ok) - 1
            for i, pi in enumerate(p):
                acc += pi
                if r <= acc:
                    k = i; break
            traj.append((t, ok, p, k, f))
            pl.append(ok[k]); used.add(ok[k])
        reward = -wirelength(pl)
        if baseline is None:
            baseline = reward
        adv = reward - baseline
        if norm:                                    # divide by a running standard deviation
            var = adv * adv if var is None else var + beta * (adv * adv - var)
            adv = adv / (math.sqrt(var) + 1e-8)
        baseline += beta * (reward - baseline)
        for t, ok, p, k, f in traj:                 # grad of log softmax = onehot - p
            for i, c in enumerate(ok):
                theta[t][c] += lr * adv * ((1.0 if i == k else 0.0) - p[i])
            if sees_board:                          # d log p_k / d wb = -(f_k - sum_i p_i f_i)
                wb += lr_w * adv * -(f[k] - sum(pi * fi for pi, fi in zip(p, f)))
        if -reward < best:
            best, best_pl = -reward, pl[:]
        if first_hit is None and -reward == OPT:
            first_hit = ep + 1
        curve.append(-reward)
        if (ep + 1) % 500 == 0:
            answers.append(decode(theta, wb, sees_board)[0])
    # the policy's own answer: most likely cell at every step
    used, pl, probs = set(), [], []
    for t in range(len(BLOCKS)):
        ok = mask(t, used)
        f = [extra_wire(t, c, pl) for c in ok] if sees_board else [0.0] * len(ok)
        z = [theta[t][c] - wb * fc for c, fc in zip(ok, f)]
        p = softmax(z)
        i = max(range(len(ok)), key=lambda i: z[i])
        probs.append(p[i])
        pl.append(ok[i]); used.add(ok[i])
    return {"seed": seed, "final": wirelength(pl), "final_pl": pl, "best": best, "first_hit": first_hit,
            "curve": curve, "max_prob": probs, "wb": wb, "answers": answers}


def smooth(xs, w=100):
    out = []
    for i in range(0, len(xs), w):
        chunk = xs[i:i + w]
        out.append(sum(chunk) / len(chunk))
    return out


if __name__ == "__main__":
    t = time.time()
    OPT, OPT_PL, COUNT, N_BEST, HIST = brute_force()
    print(f"brute force: {COUNT:,} legal placements, optimum {OPT} ({N_BEST} placements), {time.time()-t:.0f}s")
    rng = random.Random(0)
    rand = [wirelength(random_placement(rng)) for _ in range(10000)]
    g = greedy()
    sa = [simulated_annealing(random.Random(s)) for s in range(5)]
    blind = [reinforce(s, lr=0.002) for s in range(5)]
    board = [reinforce(s, lr=0.02, lr_w=0.0005, sees_board=True) for s in range(5)]
    for name, runs in (("blind", blind), ("board", board)):
        for r in runs:
            print(name, "seed", r["seed"], "final", r["final"], "best", r["best"], "first hit", r["first_hit"],
                  "wb", round(r["wb"], 2), "answers", r["answers"][:6], "...", r["answers"][-3:])
    print("SA", [x[0] for x in sa])
    strip = lambda r: {k: v for k, v in r.items() if k != "curve"}
    out = {
        "grid": N, "blocks": BLOCKS, "nets": NETS, "edge_cells": len(EDGE),
        "legal_count": COUNT, "opt": OPT, "opt_pl": OPT_PL, "n_opt": N_BEST,
        "hist": {str(k): v for k, v in sorted(HIST.items())},
        "random_mean": sum(rand) / len(rand), "random_min": min(rand), "random_max": max(rand),
        "random_hit_opt_frac": sum(1 for v in rand if v == OPT) / len(rand),
        "greedy": wirelength(g), "greedy_pl": g,
        "sa_best": [x[0] for x in sa], "sa_pl": sa[0][1],
        "sa_evals_to_opt": [next((i + 1 for i, v in enumerate(x[2]) if v == OPT), None) for x in sa],
        "blind": [strip(r) for r in blind], "board": [strip(r) for r in board],
        "blind_curves": [smooth(r["curve"], 500) for r in blind],
        "board_curves": [smooth(r["curve"], 500) for r in board],
    }
    (R / "results").mkdir(exist_ok=True)
    (R / "results/results.json").write_text(json.dumps(out, indent=1))
    print("random mean", round(out["random_mean"], 2), "min", out["random_min"], "greedy", out["greedy"],
          "opt", OPT, "time", round(time.time() - t), "s")
