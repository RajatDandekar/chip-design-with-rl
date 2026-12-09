"""Film: "How does AlphaChip see the board?" -- board S3 becomes 56 numbers. Builds s56.blend (Blender 4.2, Cycles).

Story (one beat per narration block, every move keyed to a spoken word in timeline/s56.json):
  b1  die        the jewel-like 5x5 die, board S3 (Core, Cache, Accel placed); DMA hovers, next in line
  b2  graph      the blocks rise into a floating graph; wires become light tubes (thickness = weight)
  b3  features   an 8-cell column rises on every block: the 8 raw numbers (x, y, w, h, 3 flags, placed?)
  b4  encode     a scan layer sweeps up the columns: raw -> 8 learned numbers
  b5  round1     beads carry both ends into each wire; an 8-cell wire column grows; beads carry it back; blocks update
  b6  rounds     rounds 2 and 3, faster; rings show who IO has heard from (MemCtrl, then everyone)
  b7  squeeze    the 7 wire columns line up; average / spread / largest / smallest -> 4 x 8 = 32
  b8  dma        DMA's own 8 numbers lift out
  b9  attend     beams from DMA to every block (thickness = attention weight); a weighted average -> 8 violet cells
  b10 meta       12 bond pads lift as the 12 chip facts; one layer -> 8 mint cells
  b11 assemble   all 56 cells fly into one bar: 8 | 32 | 8 | 8; a wafer of other chips lights up: same 56 slots
  b12 outro      the bar lights the die (the policy paints every cell) and a value gauge fills; pull back
Numbers: data/s56.json (make_data.py: Circuit Training's exact forward pass, random untrained weights).
"""
import json
import math
import os
import sys

KIT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kit")
sys.path.insert(0, KIT)
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import chipkit as C  # noqa: E402
import l2kit as K  # noqa: E402

FILM = "s56"
BUILD = os.path.dirname(KIT)
B = K.Beats(FILM)
D = json.load(open(os.path.join(BUILD, "data", "s56.json")))
BL = D["blocks"]
NETS = D["nets"]
S = D["summary"]
R3 = D["rounds"]
END = B.frames - 1


def W(b, word, nth=0):
    return B.w(b, word, nth)


def f0(b):
    return B.b0(b)


def f1(b):
    return B.b1(b)


sc = K.reset(B.frames)
C.world(sc, 1.0)
C.floor_and_wafer()
die_root, die_cells, pads = C.die()
C.lights((0, -0.3, 0.9))

# ------------------------------------------------------------------------------------------------ blocks
FAM = {"Core": "placed", "Cache": "placed", "Accel": "placed", "DMA": "current", "MemCtrl": "unplaced", "IO": "unplaced"}
ON_DIE = {b: (*C.die_xy(*D["placed"][b]), C.DIE_Z) for b in D["placed"]}
TRAY = {"DMA": (2.15, -1.95, 0.62), "MemCtrl": (2.75, -1.25, 0.5), "IO": (3.1, -0.45, 0.5)}
ZG = 1.15
GPOS = {"Core": (-1.6, 0.05), "Cache": (-0.5, 0.8), "Accel": (-0.5, -0.7), "MemCtrl": (0.6, 0.8), "DMA": (0.6, -0.7),
        "IO": (1.7, 0.8)}
G3 = {b: Vector((x, y, ZG)) for b, (x, y) in GPOS.items()}
BH = 0.18                          # block height
blk, core = {}, {}
for b in BL:
    start = ON_DIE.get(b) or TRAY[b]
    blk[b], core[b] = C.block("blk_" + b, FAM[b], start, glow=4.0 if FAM[b] != "unplaced" else 1.6)
    K.empty(f"blk_{b}_lab", (0, -0.2, 0.02), parent=blk[b])

f_graph = W("b2", "graph")
f_lift = [f_graph - 6 + 5 * i for i in range(6)]
for i, b in enumerate(BL):
    o = blk[b]
    s0 = Vector(ON_DIE.get(b) or TRAY[b])
    if b in TRAY:   # the waiting blocks bob gently on the tray
        for k, f in enumerate(range(0, f_lift[i] - 10, 36)):
            o.location = s0 + Vector((0, 0, 0.035 * math.sin(k * 1.7)))
            o.keyframe_insert("location", frame=f)
    o.location = s0
    o.keyframe_insert("location", frame=f_lift[i])
    o.location = (s0 + G3[b]) / 2 + Vector((0, 0, 0.35))
    o.keyframe_insert("location", frame=f_lift[i] + 30)
    o.location = G3[b] - Vector((0, 0, BH))
    o.keyframe_insert("location", frame=f_lift[i] + 62)
# DMA: "DMA is next" -- its core flares
fD = W("b1", "DMA")
K.keyval(K.bsdf(core["DMA"]).inputs["Emission Strength"], [(fD - 6, 4.0), (fD + 6, 14.0), (fD + 30, 5.0)])


# ------------------------------------------------------------------------------------------------ wires
wire_m = C.emit_mat("wire", C.CYAN, 0.0)
wires, mids = [], []
f_wire = W("b2", "wire")
for i, (a, b2, w) in enumerate(NETS):
    pa, pb = G3[a] - Vector((0, 0, BH / 2)), G3[b2] - Vector((0, 0, BH / 2))
    t = C.tube(f"wire{i}", pa, pb, 0.008 + 0.0065 * w, wire_m)
    t.data.bevel_factor_end = 0.0
    K.grow(t, [(f_wire + 4 * i, 0.0), (f_wire + 4 * i + 26, 1.0)])
    wires.append(t)
    mid = (pa + pb) / 2
    mids.append(mid)
    K.empty(f"edge{i}_lab", mid + Vector((0, 0, 0.04)))
K.glow_keys(wire_m, [(f_wire, 0.0), (f_wire + 20, 2.2)])

# ------------------------------------------------------------------------------------------------ node columns
NC, NGAP = 0.085, 0.016
col_m = {}
col_root = {}
for b in BL:
    r, ms = C.column("col_" + b, 8, G3[b] + Vector((0, 0, 0.005)), "raw", cell=NC, gap=NGAP)
    r.scale = (1, 1, 0.001)
    col_root[b], col_m[b] = r, ms
f_feat = W("b3", "eight")
for i, b in enumerate(BL):
    K.key(col_root[b], "scale", [(f_feat + 3 * i, (1, 1, 0.001)), (f_feat + 3 * i + 22, (1, 1, 1))])

STATE = {}
FINAL = {}


def set_vals(mats, vals, f, family, vmax, ramp=8, top_first=True, hold=True):
    """Key a column's cells to `vals` (vals[0] = top cell) between f and f+ramp."""
    n = len(mats)
    for j, v in enumerate(vals):
        k = n - 1 - j if top_first else j
        m = mats[k]
        c, s = C.glow_of(v, vmax, family)
        if hold and m.name in STATE:
            pc, ps = STATE[m.name]
            C.key_cell(m, f, pc, ps)
        C.key_cell(m, f + ramp, c, s)
        STATE[m.name] = (c, s)


feats = D["feats"]
for i, b in enumerate(BL):
    set_vals(col_m[b], [0.0] * 8, 0, "raw", 2.0, ramp=1, hold=False)
    set_vals(col_m[b], feats[i], f_feat + 3 * i + 8, "raw", 5.0, ramp=10)
# "placed?" flags pulse (bottom cell)
fP = W("b3", "placed")
for i, b in enumerate(BL):
    m = col_m[b][0]
    c, s = STATE[m.name]
    C.key_cell(m, fP - 2, c, s)
    C.key_cell(m, fP + 6, c, s + 6.0 if feats[i][7] else s)
    C.key_cell(m, fP + 26, c, s)
# the centre cell of the die: where unplaced blocks are parked
ring_m = C.emit_mat("centre_ring", C.AMBER, 0.0)
bpy.ops.mesh.primitive_torus_add(major_radius=0.26, minor_radius=0.008, location=(0, 0, C.DIE_Z + 0.02))
cring = bpy.context.active_object
cring.name = "centre_ring"
cring.data.materials.append(ring_m)
fK = W("b3", "parked")
K.glow_keys(ring_m, [(fK - 4, 0.0), (fK + 8, 6.0), (W("b3", "zero") + 20, 6.0), (W("b3", "zero") + 40, 0.0)])
K.empty("die_centre", (0, -0.28, C.DIE_Z + 0.03))

# ------------------------------------------------------------------------------------------------ b4: encode (a scan layer sweeps up)
ENC = D["encoded"]
vmax_enc = max(abs(x) for v in ENC for x in v) or 1.0
NODE_FAM = {b: FAM[b] for b in BL}
scan_m = C.emit_mat("scan", C.lin("#bfe6ff"), 0.0)
scan = K.empty("scan", (0.05, 0.05, ZG))
sheet0 = K.plane("scan_sheet", 4.4, 2.6, scan_m, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), parent=scan)
sheet0.visible_shadow = False
frame_m = C.emit_mat("scan_frame", C.lin("#dff3ff"), 0.0)
for k, (sx, sy, x, y) in enumerate(((4.4, 0.012, 0, -1.3), (4.4, 0.012, 0, 1.3), (0.012, 2.6, -2.2, 0), (0.012, 2.6, 2.2, 0))):
    bar = K.rbox(f"scan_bar{k}", (sx, sy, 0.006), bevel=0.002, seg=1, mat=frame_m, loc=(x, y, 0), parent=scan)
    bar.visible_shadow = False
fE = W("b4", "learned")
SC_T = 44
K.key(scan, "location", [(fE, (0.05, 0.05, ZG + 0.01)), (fE + SC_T, (0.05, 0.05, ZG + 0.88))])
K.glow_keys(scan_m, [(fE - 4, 0.0), (fE + 2, 0.07), (fE + SC_T - 4, 0.07), (fE + SC_T + 4, 0.0)])
K.glow_keys(frame_m, [(fE - 4, 0.0), (fE + 2, 8.0), (fE + SC_T - 4, 8.0), (fE + SC_T + 4, 0.0)])
for i, b in enumerate(BL):
    for j, v in enumerate(ENC[i]):
        k = 7 - j
        m = col_m[b][k]
        fk = fE + int(SC_T * (k + 0.5) / 8)
        pc, ps = STATE[m.name]
        C.key_cell(m, fk - 1, pc, ps)
        c, s = C.glow_of(v, vmax_enc, NODE_FAM[b])
        C.key_cell(m, fk + 3, c, s * 1.8)
        C.key_cell(m, fk + 14, c, s)
        STATE[m.name] = (c, s)

# ------------------------------------------------------------------------------------------------ b5, b6: message passing
EC = 0.068
ecol_root, ecol_m = [], []
for i, mid in enumerate(mids):
    r, ms = C.column(f"ecol{i}", 8, mid + Vector((0, 0, 0.03)), "wire", cell=EC, gap=0.012)
    r.scale = (0.001, 0.001, 0.001)
    ecol_root.append(r)
    ecol_m.append(ms)
bead_m = C.emit_mat("bead", C.lin("#f4fbff"), 9.0)
beads_in = [(C.follower(f"bi{i}a", wires[i], 0.03, bead_m), C.follower(f"bi{i}b", wires[i], 0.03, bead_m)) for i in range(7)]
beads_out = [(C.follower(f"bo{i}a", wires[i], 0.03, bead_m), C.follower(f"bo{i}b", wires[i], 0.03, bead_m)) for i in range(7)]
# Follow Path offset_factor needs one key per ride; reuse the same beads every round
all_e = [abs(x) for rd in R3 for v in rd["edges"] for x in v]
all_n = [abs(x) for rd in R3 for v in rd["nodes"] for x in v]
vmax_e, vmax_n = max(all_e) or 1.0, max(all_n) or 1.0


def run_round(r, fg, fe, fs, fu, dur):
    """Gather beads into the wires (fg), wire columns take the round's values (fe), beads go back (fs), blocks update (fu)."""
    for i in range(7):
        a, b = beads_in[i]
        C.ride(a, fg, fg + dur, 0.0, 0.5)
        C.ride(b, fg, fg + dur, 1.0, 0.5)
        a, b = beads_out[i]
        C.ride(a, fs, fs + dur, 0.5, 0.0)
        C.ride(b, fs, fs + dur, 0.5, 1.0)
        if r == 0:
            K.key(ecol_root[i], "scale", [(fe - 2, (0.001, 0.001, 0.001)), (fe + 16, (1, 1, 1))])
            set_vals(ecol_m[i], [0.0] * 8, 0, "wire", vmax_e, ramp=1, hold=False)
        set_vals(ecol_m[i], R3[r]["edges"][i], fe + 2, "wire", vmax_e, ramp=10)
    for bi, b in enumerate(BL):
        for j, v in enumerate(R3[r]["nodes"][bi]):
            m = col_m[b][7 - j]
            pc, ps = STATE[m.name]
            C.key_cell(m, fu - 1, pc, ps)
            c, s = C.glow_of(v, vmax_n, NODE_FAM[b])
            C.key_cell(m, fu + 4, (1, 1, 1, 1), s * 1.6 + 2.0)
            C.key_cell(m, fu + 16, c, s)
            STATE[m.name] = (c, s)
    K.glow_keys(wire_m, [(fg - 2, 2.2), (fg + dur, 4.5), (fs + dur, 4.5), (fu + 14, 2.2)])


run_round(0, W("b5", "listens"), W("b5", "eight"), W("b5", "average"), W("b5", "adds"), 26)
f_r2, f_r3 = W("b6", "two"), W("b6", "three")
run_round(1, f_r2, f_r2 + 16, f_r2 + 30, f_r2 + 50, 16)
run_round(2, f_r3, f_r3 + 16, f_r3 + 30, f_r3 + 50, 16)
# IO's horizon: rings under the blocks IO has heard from
ring_mats = {}
for b in BL:
    rm = C.emit_mat("hear_" + b, C.CYAN if b != "IO" else C.lin("#ffffff"), 0.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.3, minor_radius=0.009, location=G3[b] - Vector((0, 0, BH + 0.02)))
    tr = bpy.context.active_object
    tr.name = "hear_" + b
    tr.data.materials.append(rm)
    ring_mats[b] = rm
fM = W("b6", "MemCtrl")
fT3 = W("b6", "three", 1)
fEv = W("b6", "every")
fOff = W("b7", "squeeze")
K.glow_keys(ring_mats["IO"], [(fM - 30, 0.0), (fM - 18, 7.0), (fOff, 7.0), (fOff + 16, 0.0)])
K.glow_keys(ring_mats["MemCtrl"], [(fM - 2, 0.0), (fM + 8, 7.0), (fOff, 7.0), (fOff + 16, 0.0)])
for b in ("Cache", "DMA"):
    K.glow_keys(ring_mats[b], [(fT3 - 2, 0.0), (fT3 + 8, 7.0), (fOff, 7.0), (fOff + 16, 0.0)])
for b in ("Core", "Accel"):
    K.glow_keys(ring_mats[b], [(fEv - 2, 0.0), (fEv + 8, 7.0), (fOff, 7.0), (fOff + 16, 0.0)])

# ------------------------------------------------------------------------------------------------ the 56 summary cells
YS, ZS = -1.75, 1.22                           # the staging row, in front of the graph
SC_, SG = 0.078, 0.014
SP = SC_ + SG
STAGE_X = {"meta": -1.55, "mean": -0.72, "spread": -0.52, "max": -0.32, "min": -0.12, "attend": 0.55, "current": 0.98}
SEG_FAM = {"meta": "meta", "mean": "wire", "spread": "wire", "max": "wire", "min": "wire", "attend": "attend", "current": "current"}
ORDER = ["meta", "mean", "spread", "max", "min", "attend", "current"]   # the code's concat order
ZB = 2.28                                      # the final bar
BAR_P = 0.086
GROUP_GAP = {"meta": 0, "mean": 1, "spread": 1, "max": 1, "min": 1, "attend": 2, "current": 3}
x_first = -(56 * BAR_P + 3 * 0.12) / 2 + BAR_P / 2
seg_cells, seg_mats = {}, {}
for si, seg in enumerate(ORDER):
    vals = S[{"attend": "attended"}.get(seg, seg)]
    fam = SEG_FAM[seg]
    vmax_s = max(abs(x) for x in vals) or 1.0
    if seg in ("mean", "spread", "max", "min"):
        vmax_s = max(abs(x) for s2 in ("mean", "spread", "max", "min") for x in S[s2]) or 1.0
    cells, mats = [], []
    for j in range(8):
        m = C.cell_mat(f"seg_{seg}_m{j}", C.FAMILY[fam], 0.0)
        z = ZS + 0.012 + SG + (7 - j) * SP + SC_ / 2
        o = K.rbox(f"seg_{seg}_c{j}", (SC_, SC_, SC_), bevel=0.011, seg=3, mat=m, loc=(STAGE_X[seg], YS, z))
        o.scale = (0, 0, 0)
        g = si * 8 + j
        cells.append(o)
        mats.append(m)
        c, s = C.glow_of(vals[j], vmax_s, fam)
        STATE[m.name] = (c, 0.0)
        C.key_cell(m, 0, c, 0.0)
        FINAL[m.name] = (c, s)
    seg_cells[seg], seg_mats[seg] = cells, mats
    K.empty(f"seg_{seg}_lab", (STAGE_X[seg], YS - 0.05, ZS + 8 * SP + 0.08))


def bar_xy(seg, j):
    g = ORDER.index(seg) * 8 + j
    return Vector((x_first + g * BAR_P + GROUP_GAP[seg] * 0.12, YS, ZB))


for seg in ORDER:   # bar-segment label anchors
    a, b = bar_xy(seg, 0), bar_xy(seg, 7)
    K.empty(f"bar_{seg}_lab", ((a.x + b.x) / 2, YS - 0.05, ZB + 0.11))
    K.empty(f"bar_{seg}_low", ((a.x + b.x) / 2, YS - 0.05, ZB - 0.11))
for grp, segs in (("wires", ["mean", "min"]), ("all", ["meta", "current"])):
    a, b = bar_xy(segs[0], 0), bar_xy(segs[1], 7)
    K.empty(f"bar_{grp}_lab", ((a.x + b.x) / 2, YS - 0.05, ZB + 0.11))


def appear(seg, f, stagger=2, src=None):
    """Cells of a segment pop in at the staging spot (optionally flying in from src points)."""
    for j, (o, m) in enumerate(zip(seg_cells[seg], seg_mats[seg])):
        fj = f + j * stagger
        tgt = o.location.copy()
        if src is not None:
            o.location = src[j]
            o.keyframe_insert("location", frame=fj)
            o.location = tgt
            o.keyframe_insert("location", frame=fj + 26)
        K.key(o, "scale", [(fj - 1, (0, 0, 0)), (fj + 8, (1, 1, 1))])
        c, s = FINAL[m.name]
        C.key_cell(m, fj, c, 0.0)
        C.key_cell(m, fj + 6, (1, 1, 1, 1), s * 1.5 + 3)
        C.key_cell(m, fj + 18, c, s)
        STATE[m.name] = (c, s)


def to_bar(seg, f, stagger=1):
    for j, o in enumerate(seg_cells[seg]):
        fj = f + j * stagger
        p0 = o.location.copy()
        o.keyframe_insert("location", frame=fj)
        o.location = (p0 + bar_xy(seg, j)) / 2 + Vector((0, -0.25, 0.32))
        o.keyframe_insert("location", frame=fj + 12)
        o.location = bar_xy(seg, j)
        o.keyframe_insert("location", frame=fj + 26)


# ---- b7: squeeze. The 7 wire columns line up in front; 4 result columns rise
fS = W("b7", "squeeze")
for b in BL:
    K.key(col_root[b], "scale", [(fS, (1, 1, 1)), (fS + 20, (1, 1, 0.001)), (B.b0("b8") - 20, (1, 1, 0.001)),
                                 (B.b0("b8"), (1, 1, 1))])
K.glow_keys(wire_m, [(fS, 2.2), (fS + 24, 1.1)])
f7 = W("b7", "seven")
LINE_X = [-1.95 + 0.15 * i for i in range(7)]
for i in range(7):
    r = ecol_root[i]
    p = Vector(r.location)
    r.keyframe_insert("location", frame=f7)
    r.location = (p + Vector((LINE_X[i], YS, ZS))) / 2 + Vector((0, 0, 0.45))
    r.keyframe_insert("location", frame=f7 + 16)
    r.location = (LINE_X[i], YS, ZS)
    r.keyframe_insert("location", frame=f7 + 32)
for seg, word in (("mean", "average"), ("spread", "spread"), ("max", "largest"), ("min", "smallest")):
    src = [Vector((-1.5, YS, ZS + 0.12 + (7 - j) * 0.084)) for j in range(8)]
    appear(seg, W("b7", word), stagger=2, src=src)
fFour = W("b7", "Four")
for i in range(7):   # the wire columns step back once the 32 exist
    r = ecol_root[i]
    K.key(r, "scale", [(fFour + 30, (1, 1, 1)), (fFour + 50, (0.001, 0.001, 0.001))])

# ---- b8: DMA's own 8 numbers lift out of its column
fDm = W("b8", "DMA's")
dma_src = [Vector(col_root["DMA"].location) + Vector((0, 0, 0.012 + NGAP + (7 - j) * (NC + NGAP) + NC / 2)) for j in range(8)]
appear("current", fDm, stagger=2, src=dma_src)
for k, m in enumerate(col_m["DMA"]):
    c, s = STATE[m.name]
    C.key_cell(m, fDm - 2, c, s)
    C.key_cell(m, fDm + 6, c, s * 2 + 3)
    C.key_cell(m, fDm + 40, c, s)

# ---- b9: attention beams from DMA
att_w = S["attention_weights"]
fAs = W("b9", "asks")
fWt = W("b9", "weight")
fAv = W("b9", "weighted")
beam_ms = []
dtop = Vector(col_root["DMA"].location) + Vector((0, 0, 0.9))
for bi, b in enumerate(BL):
    bm = C.emit_mat("att_" + b, C.VIOLET, 0.0)
    beam_ms.append(bm)
    if b == "DMA":
        bpy.ops.mesh.primitive_torus_add(major_radius=0.16 + 0.3 * att_w[bi], minor_radius=0.004 + 0.03 * att_w[bi],
                                         location=dtop + Vector((0, 0, 0.06)))
        o = bpy.context.active_object
        o.name = "att_self"
        o.data.materials.append(bm)
    else:
        tgt = Vector(col_root[b].location) + Vector((0, 0, 0.9))
        o = C.tube("att_" + b, dtop, tgt, 0.003 + 0.028 * att_w[bi], bm, lift=0.55)
        o.data.bevel_factor_end = 0.0
        K.grow(o, [(fAs + 3 * bi, 0.0), (fAs + 3 * bi + 22, 1.0)])
    K.empty(f"att_{b}_lab", Vector(col_root[b].location) + Vector((0, -0.12, 1.02)))
    K.glow_keys(bm, [(fAs + 3 * bi, 0.0), (fAs + 3 * bi + 10, 1.0 + 9 * att_w[bi]), (fAv + 40, 1.0 + 9 * att_w[bi]),
                     (W("b10", "twelve"), 0.0)])
att_src = [dtop + Vector((0, -0.2, 0.2)) for _ in range(8)]
appear("attend", fAv, stagger=2, src=att_src)

# ---- b10: 12 bond pads lift as the 12 chip facts, then one layer -> 8 mint cells
f12 = W("b10", "twelve")
fLy = W("b10", "layer")
fE8 = W("b10", "eight")
meta_pads = pads[:6] + pads[6:12]
pad_ms = []
for k, p in enumerate(meta_pads):
    pm = C.mat("gold").copy()
    pm.name = f"padm{k}"
    p.data.materials.clear()
    p.data.materials.append(pm)
    K.bsdf(pm).inputs["Emission Color"].default_value = C.MINT
    K.keyval(K.bsdf(pm).inputs["Emission Strength"], [(f12 + 2 * k - 1, 0.0), (f12 + 2 * k + 8, 2.4), (fLy + 20, 2.4)])
    pad_ms.append(pm)
    home = p.location.copy()
    row = Vector((-1.35 + 0.19 * k, -1.55, 0.8))     # the 12 facts line up as small mint cards facing the camera
    hub = Vector((STAGE_X["meta"], YS + 0.15, ZS - 0.3))
    K.key(p, "location", [(f12 + 2 * k, tuple(home)), (f12 + 2 * k + 22, tuple(row)), (fLy, tuple(row)),
                          (fLy + 22, tuple(hub))])
    K.key(p, "rotation_euler", [(f12 + 2 * k, (0, 0, 0)), (f12 + 2 * k + 22, (math.pi / 2, 0, 0))])
    K.key(p, "scale", [(f12 + 2 * k, (1, 1, 1)), (f12 + 2 * k + 22, (1.5, 1.5, 1.5)), (fLy + 12, (1.5, 1.5, 1.5)),
                       (fLy + 26, (0.001, 0.001, 0.001))])
    K.empty(f"pad{k}_lab", row)
appear("meta", fE8, stagger=2, src=[Vector((STAGE_X["meta"], YS + 0.15, ZS - 0.3)) for _ in range(8)])

# ---- b11: assemble the bar
fA8 = W("b11", "eight")
fA32 = W("b11", "thirty-two")
fA8b = W("b11", "eight", 1)
fA8c = W("b11", "eight", 2)
f56 = W("b11", "fifty-six")
to_bar("meta", fA8 - 6)
for k, seg in enumerate(("mean", "spread", "max", "min")):
    to_bar(seg, fA32 - 6 + 4 * k)
to_bar("attend", fA8b - 6)
to_bar("current", fA8c - 6)
for seg in ORDER:   # the whole bar flashes on "fifty-six"
    for m in seg_mats[seg]:
        c, s = STATE[m.name]
        C.key_cell(m, f56 - 2, c, s)
        C.key_cell(m, f56 + 5, c, s * 1.8 + 3)
        C.key_cell(m, f56 + 30, c, s)
# bar rails: a steel spine under the bar, appearing as it fills
rail = K.rbox("bar_rail", (56 * BAR_P + 0.5, 0.04, 0.012), bevel=0.004, seg=2, mat=C.mat("steel"), loc=(0, YS, ZB - 0.065))
K.key(rail, "scale", [(fA8 - 10, (0.001, 1, 1)), (fA8c + 30, (1, 1, 1))])
# the node / wire graph dims behind the bar from "fifty-six" on
K.glow_keys(wire_m, [(f56, 1.1), (f56 + 30, 0.8)])
# "six blocks, or five thousand": the other dies on the wafer light up, node by node
fK5 = W("b11", "thousand")
dot_m = C.emit_mat("dots", C.lin("#7fd8ff"), 0.0)
bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.022, location=(0, 0, 0))
proto = bpy.context.active_object
proto.name = "dot0"
proto.data.materials.append(dot_m)
proto.visible_shadow = False
import random  # noqa: E402
rnd = random.Random(3)
ndots = 0
for i in range(-2, 3):
    for j in range(-2, 3):
        if (i, j) == (0, 0) or math.hypot(i * 2.9, j * 2.9) + 2.0 > 6.1:
            continue
        for _ in range(60):
            o = proto.copy()
            o.location = (i * 2.9 + rnd.uniform(-1.2, 1.2), j * 2.9 + rnd.uniform(-1.2, 1.2), 0.075)
            bpy.context.collection.objects.link(o)
            ndots += 1
proto.location = (0, 0, -5)
K.glow_keys(dot_m, [(fK5 - 30, 0.0), (fK5 + 6, 8.0), (fK5 + 50, 3.0), (END, 3.0)])

# ---- b12: the policy paints every cell; the value head fills
fPt = W("b12", "paints")
fGs = W("b12", "guesses")
taken = {tuple(D["placed"][b]) for b in D["placed"]}
for (cx, cy), o in die_cells.items():
    m = C.mat("cellsi").copy()
    m.name = f"cellm_{cx}{cy}"
    o.data.materials.clear()
    o.data.materials.append(m)
    if (cx, cy) in taken:
        continue
    d = math.hypot(cx - 2, cy - 2)
    fd = fPt + int(6 * d)
    K.keyval(K.bsdf(m).inputs["Emission Color"], [(fd - 1, C.lin("#6fa8ff")), (fd + 4, C.AMBER)])
    K.keyval(K.bsdf(m).inputs["Emission Strength"], [(fd - 1, 0.035), (fd + 10, 4.0), (fd + 40, 1.2 + 0.4 * ((cx + cy) % 3))])
sheet_m = C.emit_mat("sheet", C.AMBER, 0.0)
sheet = K.plane("sheet", 2.7, 2.7, sheet_m, loc=(0, YS, ZB - 0.1), rot=(math.pi / 2, 0, 0))
sheet.visible_shadow = False
K.key(sheet, "location", [(fPt - 4, (0, YS, ZB - 0.1)), (fPt + 18, (0, 0, C.DIE_Z + 0.05))])
K.glow_keys(sheet_m, [(fPt - 5, 0.0), (fPt, 0.16), (fPt + 16, 0.16), (fPt + 22, 0.0)])
gauge, liq, lm = K.meter("gauge", (2.35, -1.55, 0.03), height=1.1, r=0.05, color=C.AMBER)
lm.node_tree.nodes["glow"].outputs[0].default_value = 0.0
K.key(gauge, "scale", [(fGs - 12, (0.001, 0.001, 0.001)), (fGs, (1, 1, 1))])
K.key(liq, "scale", [(fGs + 2, (1, 1, 0.001)), (fGs + 40, (1, 1, 0.7))])
K.glow_keys(lm, [(fGs, 0.0), (fGs + 8, 5.0)])
K.empty("gauge_lab", (2.35, -1.6, 1.25))

# ------------------------------------------------------------------------------------------------ cameras
b = {k: (B.b0(k), B.b1(k)) for k in B.blocks}
c1 = K.Cam(sc, "c_open", lens=35, fstop=2.0)
c1.keys([(0, (1.9, -2.9, 1.35), (0.5, -0.3, 0.2)),
         (W("b1", "Core") - 6, (-2.1, -3.1, 1.75), (0.1, -0.1, 0.25)),
         (fD + 4, (0.4, -3.6, 1.5), (1.3, -1.3, 0.45)),
         (b["b2"][0] - 4, (0.2, -4.7, 2.5), (0.5, -0.4, 0.55))])
c1.lens([(0, 40), (W("b1", "Core"), 35)])
c1.fstop([(0, 2.8), (W("b1", "Core"), 3.2)])
c2 = K.Cam(sc, "c_graph", lens=32, fstop=4.0).cut(b["b2"][0] - 4)
c2.keys([(b["b2"][0] - 4, (0.2, -4.7, 2.5), (0.5, -0.4, 0.55)),
         (f_lift[5] + 64, (-0.4, -5.4, 3.7), (0.05, 0.0, 1.05)),
         (W("b3", "x") - 8, (1.4, -5.1, 3.5), (0.1, 0.0, 1.25))])
c3 = K.Cam(sc, "c_feat", lens=50, fstop=2.8).cut(W("b3", "x") - 8)
dcol = Vector(G3["DMA"]) + Vector((0, 0, 0.45))
c3.keys([(W("b3", "x") - 8, (2.45, -2.75, 2.05), tuple(dcol)),
         (fP, (2.1, -2.6, 1.95), tuple(dcol)),
         (fK - 6, (2.0, -2.7, 2.0), tuple(dcol)),
         (fK + 26, (0.9, -3.6, 2.6), (0.25, -0.35, 0.65)),
         (b["b4"][0] - 6, (0.6, -3.9, 2.7), (0.2, -0.3, 0.75))])
c4 = K.Cam(sc, "c_enc", lens=35, fstop=4.0).cut(b["b4"][0] - 6)
c4.keys([(b["b4"][0] - 6, (-3.7, -3.3, 1.55), (0.0, 0.0, ZG + 0.45)),
         (b["b5"][0] - 8, (-2.9, -3.8, 1.95), (0.05, 0.0, ZG + 0.45))])
c5 = K.Cam(sc, "c_r1", lens=40, fstop=2.8).cut(b["b5"][0] - 8)
c5.keys([(b["b5"][0] - 8, (0.9, -3.0, 2.3), (0.05, -0.35, ZG + 0.2)),
         (W("b5", "eight") + 10, (0.7, -3.2, 2.5), (0.0, -0.2, ZG + 0.3)),
         (W("b5", "average") + 4, (0.3, -4.2, 3.1), (0.0, 0.0, ZG + 0.3)),
         (b["b6"][0] - 6, (0.4, -4.4, 3.2), (0.0, 0.05, ZG + 0.3))])
c5.fstop([(W("b5", "eight") + 10, 2.8), (W("b5", "average") + 4, 5.0)])
c6 = K.Cam(sc, "c_rounds", lens=32, fstop=5.0).cut(b["b6"][0] - 6)
c6.keys([(b["b6"][0] - 6, (2.9, -3.5, 3.6), (0.2, 0.1, ZG + 0.3)),
         (fM, (3.4, -1.9, 3.1), (0.9, 0.45, ZG + 0.2)),
         (b["b7"][0] - 6, (2.6, -3.3, 3.0), (0.3, 0.2, ZG + 0.2))])
c7 = K.Cam(sc, "c_sq", lens=36, fstop=2.0).cut(b["b7"][0] - 6)
c7.keys([(b["b7"][0] - 6, (-0.3, -5.0, 2.2), (-0.3, -0.9, ZS + 0.35)),
         (f7 + 30, (-1.0, -4.45, 1.85), (-1.0, YS, ZS + 0.4)),
         (b["b8"][0] - 6, (-0.85, -4.2, 1.75), (-0.95, YS, ZS + 0.4))])
c8 = K.Cam(sc, "c_dma", lens=42, fstop=3.2).cut(b["b8"][0] - 6)
c8.keys([(b["b8"][0] - 6, (2.1, -3.4, 1.75), (0.85, -1.25, ZS + 0.4)),
         (b["b9"][0] - 6, (1.8, -3.6, 1.95), (0.8, -1.2, ZS + 0.45))])
c9 = K.Cam(sc, "c_att", lens=30, fstop=4.5).cut(b["b9"][0] - 6)
c9.keys([(b["b9"][0] - 6, (1.5, -2.9, 3.3), (0.2, 0.05, ZG + 0.6)),
         (fAv, (-0.1, -3.4, 3.4), (0.15, -0.3, ZG + 0.5)),
         (b["b10"][0] - 6, (-0.3, -3.6, 3.3), (0.2, -0.5, ZG + 0.4))])
c10 = K.Cam(sc, "c_meta", lens=35, fstop=2.4).cut(b["b10"][0] - 6)
c10.keys([(b["b10"][0] - 6, (-0.3, -4.0, 1.3), (-0.3, -1.55, 0.85)),
          (fLy, (-0.4, -4.05, 1.3), (-0.35, -1.55, 0.85)),
          (fE8 + 10, (-1.05, -4.0, 1.55), (-1.25, YS, ZS + 0.25)),
          (b["b11"][0] - 6, (-1.1, -4.2, 1.65), (-1.3, YS, ZS + 0.3))])
c10.fstop([(fLy, 2.4), (fE8 + 10, 3.2)])
c11 = K.Cam(sc, "c_bar", lens=26, fstop=5.6).cut(b["b11"][0] - 6)
c11.keys([(b["b11"][0] - 6, (-3.4, -5.6, 2.4), (-0.2, YS, 1.9)),
          (f56, (0.0, -6.1, 2.5), (0.0, YS, 2.0)),
          (b["b12"][0] - 6, (3.1, -5.6, 2.9), (0.0, YS, 1.85))])
c12 = K.Cam(sc, "c_out", lens=28, fstop=6.0).cut(b["b12"][0] - 6)
c12.keys([(b["b12"][0] - 6, (0.6, -4.9, 3.3), (0.1, -0.7, 1.15)),
          (fGs + 20, (1.4, -5.6, 3.9), (0.4, -0.5, 1.0)),
          (END, (0.0, -9.5, 6.8), (0.0, -0.2, 0.7))])

# ------------------------------------------------------------------------------------------------ pins + save
pins = [f"blk_{b}_lab" for b in BL] + [f"edge{i}_lab" for i in range(7)] + ["die_centre", "gauge_lab"]
pins += [f"col_{b}_p{k}" for b in BL for k in range(8)] + [f"col_{b}_top" for b in BL]
pins += [f"ecol{i}_top" for i in range(7)] + [f"seg_{s}_lab" for s in ORDER]
pins += [f"bar_{s}_lab" for s in ORDER] + [f"bar_{s}_low" for s in ORDER] + ["bar_wires_lab", "bar_all_lab"]
pins += [f"att_{b}_lab" for b in BL] + [f"pad{k}_lab" for k in range(12)]
print("NOTE dots", ndots)


def finish(sc, film, pins, samples=128):
    outdir = os.environ.get("OUTDIR", "/tmp")
    C.configure(sc, samples=samples)
    K.smooth_all()
    os.makedirs(os.path.join(outdir, "proj"), exist_ok=True)
    json.dump(sorted(set(pins)), open(os.path.join(outdir, "proj", f"{film}.pins.json"), "w"))
    sc.frame_set(0)
    bpy.ops.file.pack_all()
    path = os.path.join(outdir, f"{film}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print("SAVED", path, sc.frame_end + 1)


finish(sc, FILM, pins, samples=int(os.environ.get("SAMPLES", "128")))
