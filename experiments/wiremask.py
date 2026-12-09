"""The WireMask-BBO idea (Shi et al., NeurIPS 2023) on our toy chip.

Decoder: place blocks one by one, each on the allowed cell that adds the least wire (the "wire mask"),
ties broken toward a proposed cell. Search: a black-box optimiser chooses the proposals.
WireMask-BBO places macros in a fixed order (by size). We test two versions:
  fixed order  -> search only over proposed cells, blocks in the order Core..IO
  free order   -> search over proposed cells AND the order in which blocks are placed
Search = plain random search (the simplest BBO the paper uses), 5 seeds, up to 500 evaluations.
Run: python3 experiments/wiremask.py   (writes results/wiremask.json)
"""
import itertools, json, pathlib, random, time
import experiment as E

R = pathlib.Path(__file__).resolve().parent.parent
NB = len(E.BLOCKS)


def decode(order, prop):
    """order: block indices in placement order; prop[i]: proposed cell of block i."""
    pl = [None] * NB
    used = set()
    for i in order:
        best = None
        for c in range(E.N * E.N):
            if c in used or (E.BLOCKS[i] == "IO" and c not in E.EDGE):
                continue
            cost = sum(w * E.dist(c, pl[b if a == i else a]) for a, b, w in E.NETS_I
                       if (a == i and pl[b] is not None) or (b == i and pl[a] is not None))
            key = (cost, E.dist(c, prop[i]), c)
            if best is None or key < best:
                best = key
        pl[i] = best[2]; used.add(best[2])
    return E.wirelength(pl), pl


def search(seed, free_order, budget=500):
    rng = random.Random(seed)
    best, hit = 10 ** 9, None
    for k in range(budget):
        order = list(range(NB))
        if free_order:
            rng.shuffle(order)
        prop = [rng.randrange(E.N * E.N) for _ in range(NB)]
        wl, pl = decode(order, prop)
        if wl < best:
            best = wl
        if hit is None and wl == 17:
            hit = k + 1
    return best, hit


if __name__ == "__main__":
    # exhaustive check of what each order can reach (proposal = every block proposed at one cell, all 25 tried)
    best_by_order = {}
    for order in itertools.permutations(range(NB)):
        best_by_order[order] = min(decode(order, [c] * NB)[0] for c in range(E.N * E.N))
    fixed_best = best_by_order[tuple(range(NB))]
    n17 = sum(1 for v in best_by_order.values() if v == 17)
    t = time.time()
    fixed = [search(s, False) for s in range(5)]
    free = [search(s, True) for s in range(5)]
    secs = (time.time() - t) / 10
    out = {"fixed_order_best_over_25_uniform_proposals": fixed_best,
           "orders_total": len(best_by_order), "orders_reaching_17": n17,
           "fixed": fixed, "free": free, "seconds_per_search": round(secs, 3),
           "example_17_order": [E.BLOCKS[i] for i in next(o for o, v in best_by_order.items() if v == 17)]}
    (R / "results/wiremask.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
