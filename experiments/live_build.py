# A chip placer that learns, in plain Python. The live build for the talk.
import math, random

N = 5                                                 # the chip: a 5 x 5 grid, cells 0..24
BLOCKS = ["Core", "Cache", "Accel", "DMA", "MemCtrl", "IO"]
NETS = [(0, 1, 3), (0, 2, 2), (1, 2, 1), (2, 3, 2), (3, 4, 2), (1, 4, 2), (4, 5, 3)]  # (block, block, weight)
EDGE = {c for c in range(N * N) if c % N in (0, N - 1) or c // N in (0, N - 1)}


def dist(a, b):                                       # wires run left-right and up-down
    return abs(a % N - b % N) + abs(a // N - b // N)


def wirelength(pl):                                   # pl[i] = cell of block i
    return sum(w * dist(pl[a], pl[b]) for a, b, w in NETS)


def allowed(t, used):                                 # the mask: no overlaps, IO on the edge
    return [c for c in range(N * N) if c not in used and (BLOCKS[t] != "IO" or c in EDGE)]


def extra_wire(t, c, pl):                             # what the policy sees: wire added by putting block t on c
    return sum(w * dist(c, pl[b if a == t else a]) for a, b, w in NETS
               if (a == t and b < t) or (b == t and a < t))


def play(theta, wb, rng):                             # one episode = place all 6 blocks
    pl, steps = [], []
    for t in range(len(BLOCKS)):
        ok = allowed(t, set(pl))
        f = [extra_wire(t, c, pl) for c in ok]
        z = [theta[t][c] - wb * fc for c, fc in zip(ok, f)]
        m = max(z); e = [math.exp(v - m) for v in z]; s = sum(e)
        p = [v / s for v in e]                        # softmax over allowed cells
        k = rng.choices(range(len(ok)), weights=p)[0]
        steps.append((t, ok, p, k, f))
        pl.append(ok[k])
    return pl, steps


def train(seed=0, episodes=20000, lr=0.02, lr_w=0.0005):
    rng = random.Random(seed)
    theta = [[0.0] * (N * N) for _ in BLOCKS]          # a score for every (step, cell)
    wb, baseline = 0.0, None                          # weight on the board feature, running average reward
    for ep in range(episodes):
        pl, steps = play(theta, wb, rng)
        reward = -wirelength(pl)                      # the only feedback, at the very end
        baseline = reward if baseline is None else baseline
        adv = reward - baseline                       # better or worse than usual?
        baseline += 0.05 * (reward - baseline)
        for t, ok, p, k, f in steps:                  # REINFORCE: push up what was chosen, in proportion to adv
            for i, c in enumerate(ok):
                theta[t][c] += lr * adv * ((i == k) - p[i])
            wb += lr_w * adv * -(f[k] - sum(pi * fi for pi, fi in zip(p, f)))
        if (ep + 1) % 2000 == 0:
            print(f"episode {ep+1:>6}: this layout {-reward:>3}, average {-baseline:5.1f}, w = {wb:.2f}")
    return theta, wb


if __name__ == "__main__":
    theta, wb = train()
    pl, _ = play(theta, wb, random.Random(1))
    print("final layout:", dict(zip(BLOCKS, pl)), "wirelength", wirelength(pl))
