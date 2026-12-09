"""The 56 numbers for board S3, computed with the exact forward pass of Google's open-source AlphaChip code
(circuit_training/model/model_lib.py, CircuitTrainingModel.call, default sizes: 8 numbers per node, 3 GCN rounds).

Weights are random (Glorot normal, fixed seed): the toy has no trained model. The steps, sizes and order are the code's.
Every number on screen in the film is read from data/s56.json, written here.

Board S3 (the lesson's running example, greedy's board): Core (2,2), Cache (2,1), Accel (1,2) placed; DMA next.
Run: python3 film/make_data.py [seed]   (the film uses seed 6; a copy of the output is results/s56.json)
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 7
D = 8                                                   # gcn_node_dim (code default)
ROUNDS = 3                                              # num_gcn_layers (code default)
BLOCKS = ["Core", "Cache", "Accel", "DMA", "MemCtrl", "IO"]
NETS = [("Core", "Cache", 3), ("Core", "Accel", 2), ("Cache", "Accel", 1), ("Accel", "DMA", 2),
        ("DMA", "MemCtrl", 2), ("Cache", "MemCtrl", 2), ("MemCtrl", "IO", 3)]
PLACED = {"Core": (2, 2), "Cache": (2, 1), "Accel": (1, 2)}
CENTRE = (2, 2)                                         # unplaced nodes are parked at the canvas centre
CURRENT = "DMA"
FEATURES = ["x", "y", "width", "height", "macro?", "cell cluster?", "port?", "placed?"]
META = [("wires", 7), ("macros", 6), ("cell clusters", 0), ("IO groups", 0), ("routing, across (k)", 0.25),
        ("routing, down (k)", 0.25), ("macro routing, across (k)", 0.06), ("macro routing, down (k)", 0.06),
        ("grid columns", 5), ("grid rows", 5), ("canvas width", 5), ("canvas height", 5)]

rng = random.Random(SEED)


def dense(n_in, n_out):
    s = math.sqrt(2.0 / (n_in + n_out))                 # glorot_normal
    return [[rng.gauss(0, s) for _ in range(n_out)] for _ in range(n_in)], [0.0] * n_out


def apply(layer, x, relu=True):
    W, b = layer
    y = [sum(x[i] * W[i][j] for i in range(len(x))) + b[j] for j in range(len(b))]
    return [max(0.0, v) for v in y] if relu else y


def r4(v):
    return [round(x, 4) for x in v]


# layers, in the order the code builds them
meta_enc = dense(len(META), D)
feat_enc = dense(len(FEATURES), D)
edge_fc = [dense(2 * D + 1, D) for _ in range(ROUNDS)]
att_q, att_k, att_v = dense(D, D), dense(D, D), dense(D, D)

# 1. node features
feats = []
for b in BLOCKS:
    x, y = PLACED.get(b, CENTRE)
    feats.append([x, y, 1, 1, 1, 0, 0, 1 if b in PLACED else 0])
h = [apply(feat_enc, f) for f in feats]
enc = [r4(v) for v in h]

idx = {b: i for i, b in enumerate(BLOCKS)}
E = [(idx[a], idx[b], w / 3.0) for a, b, w in NETS]   # adjacency weights scaled to 0..1 (max weight 3)
rounds = []
for r in range(ROUNDS):
    he = []
    for i, j, w in E:                                   # symmetric edge message (both directions, averaged)
        a = apply(edge_fc[r], h[i] + h[j] + [w])
        b = apply(edge_fc[r], h[j] + h[i] + [w])
        he.append([(p + q) / 2 for p, q in zip(a, b)])
    new = []
    for n in range(len(BLOCKS)):                        # mean of the node's edges, plus a residual
        inc = [he[k] for k, (i, j, _) in enumerate(E) if n in (i, j)]
        avg = [sum(c) / len(inc) for c in zip(*inc)]
        new.append([a + b for a, b in zip(avg, h[n])])
    h = new
    rounds.append({"edges": [r4(v) for v in he], "nodes": [r4(v) for v in h]})

last_e = rounds[-1]["edges"]
cols = list(zip(*last_e))
mean = [sum(c) / len(c) for c in cols]
var = [sum((x - m) ** 2 for x in c) / len(c) for c, m in zip(cols, mean)]
mx = [max(c) for c in cols]
mn = [min(c) for c in cols]
h_meta = apply(meta_enc, [v for _, v in META])
cur = h[idx[CURRENT]]
q = apply(att_q, cur, relu=False)
ks = [apply(att_k, v, relu=False) for v in h]
vs = [apply(att_v, v, relu=False) for v in h]
sc = [sum(a * b for a, b in zip(q, k)) for k in ks]
m = max(sc)
ex = [math.exp(s - m) for s in sc]
wts = [e / sum(ex) for e in ex]
att = [sum(w * v[j] for w, v in zip(wts, vs)) for j in range(D)]
vec56 = h_meta + mean + var + mx + mn + att + cur        # the code's concat order
assert len(vec56) == 56

# what IO has "heard" after each round: the blocks within r wires of IO
adj = {b: set() for b in BLOCKS}
for a, b, _ in NETS:
    adj[a].add(b); adj[b].add(a)
heard, front = [], {"IO"}
seen = {"IO"}
for r in range(ROUNDS):
    front = {n for f in front for n in adj[f]} - seen
    seen |= front
    heard.append(sorted(seen - {"IO"}, key=BLOCKS.index))

out = {"seed": SEED, "note": "random untrained weights; steps, sizes and order are Circuit Training's (model_lib.py)",
       "blocks": BLOCKS, "nets": NETS, "placed": PLACED, "current": CURRENT, "features": FEATURES, "feats": feats,
       "meta": META, "encoded": enc, "rounds": rounds,
       "summary": {"meta": r4(h_meta), "mean": r4(mean), "spread": r4(var), "max": r4(mx), "min": r4(mn),
                   "attention_weights": r4(wts), "attended": r4(att), "current": r4(cur)},
       "segments": [["chip facts", 8], ["wires: mean", 8], ["wires: spread", 8], ["wires: largest", 8],
                    ["wires: smallest", 8], ["DMA attends", 8], ["DMA itself", 8]],
       "vec56": r4(vec56), "io_heard": heard}
os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
json.dump(out, open(os.path.join(HERE, "data", "s56.json"), "w"), indent=1)
zeros = sum(1 for v in vec56 if abs(v) < 1e-9)
print("seed", SEED, "| attention", [round(w, 2) for w in wts], "| zeros in 56:", zeros,
      "| range", round(min(vec56), 2), round(max(vec56), 2), "| IO heard", heard)
