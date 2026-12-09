"""2D overlays + SFX for the chip film "How AlphaChip sees the board" (s56). Every number is read from data/s56.json."""
import json
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(HERE, "data", "s56.json")))
S = D["summary"]
BL = D["blocks"]
MUSIC = "observatory_out_to_the_world.mp3"
MUSIC_OFFSET = 0.0
ACC = {"Core": "mag", "Cache": "mag", "Accel": "mag", "DMA": "amber", "MemCtrl": "ice", "IO": "ice"}


def vec(v, n=8):
    return "  ".join(f"{x:.2f}" for x in v[:n])


def _finders(tl):
    words = tl["words"]
    blk = {b["id"]: b for b in tl["blocks"]}

    def w(b, text, nth=0, edge="s"):
        n = lambda s: "".join(ch for ch in s.lower() if ch.isalnum() or ch in "'-")  # noqa: E731
        hs = [x for x in words if x["block"] == b and n(x["w"]) == n(text)] or \
             [x for x in words if x["block"] == b and n(x["w"]).startswith(n(text))]
        return hs[nth][edge]
    return w, (lambda b: blk[b]["at"]), (lambda b: blk[b]["speech_end"])


def elements(tl):
    w, st, en = _finders(tl)
    E = []
    E.append({"type": "title", "kicker": "Chip design with RL  ·  Part 6, up close", "title": "How AlphaChip sees the board",
              "t0": 0.4, "t1": w("b1", "Core") - 0.4, "kc": "amber"})
    # b1: board S3
    for b, sub in (("Core", "placed"), ("Cache", "placed"), ("Accel", "placed")):
        E.append({"type": "pin", "anchor": f"blk_{b}_lab", "text": b, "sub": sub, "accent": "mag", "size": 28,
                  "t0": w("b1", b), "t1": w("b1", "DMA") + 2.4, "dx": -70, "dy": 70})
    E.append({"type": "pin", "anchor": "blk_DMA_lab", "text": "DMA", "sub": "next to place", "accent": "amber", "size": 30,
              "t0": w("b1", "DMA"), "t1": en("b1") + 0.4, "dx": -110, "dy": -110})
    E.append({"type": "number", "x": 1820, "y": 120, "anchor": "tr", "value": "56", "size": 150, "c": "amber",
              "label": "numbers", "t0": w("b1", "Exactly"), "t1": en("b1") + 0.4})
    # b2: the graph
    for i, (a, b, wt) in enumerate(D["nets"]):
        E.append({"type": "tag", "anchor": f"edge{i}_lab", "text": str(wt), "hl": "cyan", "size": 22, "dy": -10,
                  "t0": w("b2", "weight") + 0.12 * i, "t1": en("b2") + 0.3})
    for b in BL:
        E.append({"type": "tag", "anchor": f"blk_{b}_lab", "text": b, "hl": ACC[b], "mono": False, "size": 22, "dy": 34,
                  "t0": w("b2", "dot"), "t1": w("b3", "x") - 0.3})
    E.append({"type": "chip", "x": 96, "y": 150, "t0": w("b2", "weight"), "t1": en("b2") + 0.4, "accent": "cyan",
              "lines": [{"text": "Wire weight", "size": 24, "c": "slate"},
                        {"text": "how many signals it carries", "size": 30, "wt": 600}]})
    # b3: 8 raw numbers per block (DMA's, close up)
    f = D["feats"][BL.index("DMA")]
    names = ["x", "y", "width", "height", "macro?", "cell group?", "port?", "placed?"]
    for k, (nm, v) in enumerate(zip(names, f)):
        t0 = w("b3", "x") if k < 2 else w("b3", "width") if k < 4 else w("b3", "Three") if k < 7 else w("b3", "placed")
        E.append({"type": "pin", "anchor": f"col_DMA_p{7 - k}", "text": f"{nm}  {v}", "accent": "amber", "size": 22,
                  "mono": True, "line": False, "dx": 26, "dy": -12, "t0": t0, "t1": w("b3", "DMA", 0) - 0.2, "fin": 0.25})
    E.append({"type": "pin", "anchor": "die_centre", "text": "parked at the centre", "sub": "x = 2, y = 2, placed? = 0",
              "accent": "amber", "t0": w("b3", "parked"), "t1": en("b3") + 0.4, "dx": 150, "dy": 60})
    # b4: encode
    E.append({"type": "chip", "x": 96, "y": 150, "t0": w("b4", "learned"), "t1": en("b4") + 0.4, "accent": "ice",
              "lines": [{"text": "One learned layer, the same for every block", "size": 24, "c": "slate"},
                        {"text": "8 raw numbers in, 8 new numbers out", "size": 34, "wt": 600},
                        {"text": "DMA:  " + vec(D["encoded"][BL.index("DMA")]), "size": 22, "mono": True, "c": "amber"}]})
    E.append({"type": "chip", "x": 96, "y": 900, "t0": w("b4", "random"), "t1": en("b4") + 0.4, "accent": "slate",
              "lines": [{"text": "Weights: random, untrained  ·  steps and sizes: Google's Circuit Training code", "size": 22, "c": "slate"}]})
    # b5: round 1 (wire Core-Cache, close up)
    E.append({"type": "chip", "x": 96, "y": 150, "t0": w("b5", "listens"), "t1": en("b5") + 0.4, "accent": "cyan",
              "lines": [{"text": "Round 1", "size": 24, "c": "slate"},
                        {"text": "wire  =  layer( block A, block B, weight )", "size": 30, "wt": 600, "mono": True},
                        {"text": "block  =  average of its wires  +  itself", "size": 30, "wt": 600, "mono": True,
                         "c": "ice"}]})
    for i in range(7):
        E.append({"type": "tag", "anchor": f"ecol{i}_top", "text": "8", "hl": "cyan", "size": 18, "dy": -8,
                  "t0": w("b5", "eight") + 0.5, "t1": w("b5", "average") - 0.2})
    # b6: rounds 2 and 3; who IO has heard from
    E.append({"type": "number", "x": 1820, "y": 120, "anchor": "tr", "value": "Round 2", "size": 72, "c": "cyan",
              "t0": w("b6", "two"), "t1": w("b6", "three") - 0.15})
    E.append({"type": "number", "x": 1820, "y": 120, "anchor": "tr", "value": "Round 3", "size": 72, "c": "cyan",
              "t0": w("b6", "three"), "t1": w("b6", "So") - 0.1})
    E.append({"type": "pin", "anchor": "blk_IO_lab", "text": "IO, after round 1", "sub": "has heard: MemCtrl", "accent": "ice",
              "t0": w("b6", "After"), "t1": w("b6", "After", 1) - 0.2, "dx": 60, "dy": -150})
    E.append({"type": "pin", "anchor": "blk_IO_lab", "text": "IO, after round 3", "sub": "has heard: every block", "accent": "cyan",
              "t0": w("b6", "After", 1), "t1": en("b6") + 0.4, "dx": 60, "dy": -150})
    # b7: squeeze 7 x 8 -> 4 x 8
    for seg, word, txt in (("mean", "average", "average"), ("spread", "spread", "spread"), ("max", "largest", "largest"),
                           ("min", "smallest", "smallest")):
        E.append({"type": "pin", "anchor": f"seg_{seg}_lab", "text": txt, "sub": "8", "accent": "cyan", "size": 22,
                  "subsize": 18, "dx": 0, "dy": -70, "t0": w("b7", word), "t1": en("b7") + 0.4})
    E.append({"type": "chip", "x": 96, "y": 150, "t0": w("b7", "seven"), "t1": en("b7") + 0.4, "accent": "cyan",
              "lines": [{"text": "7 wires × 8 numbers each", "size": 24, "c": "slate"},
                        {"text": "4 × 8 = 32 numbers for the netlist", "size": 34, "wt": 600}]})
    E.append({"type": "number", "x": 1820, "y": 120, "anchor": "tr", "value": "32", "size": 130, "c": "cyan",
              "t0": w("b7", "thirty-two"), "t1": en("b7") + 0.4})
    # b8: DMA itself
    E.append({"type": "pin", "anchor": "seg_current_lab", "text": "DMA itself", "sub": "8, after 3 rounds", "accent": "amber",
              "t0": w("b8", "DMA's") + 0.3, "t1": en("b8") + 0.4, "dx": 80, "dy": -80})
    # b9: attention weights (3 decimals, they add up to 1.000)
    aw = S["attention_weights"]
    for b, x in zip(BL, aw):
        E.append({"type": "tag", "anchor": f"att_{b}_lab", "text": f"{x:.3f}", "hl": "violet", "size": 22,
                  "t0": w("b9", "weight") + 0.1 * BL.index(b), "t1": en("b9") + 0.4})
    E.append({"type": "chip", "x": 1824, "y": 120, "anchor": "tr", "t0": w("b9", "add"), "t1": en("b9") + 0.4, "accent": "violet",
              "lines": [{"text": "DMA's attention", "size": 24, "c": "slate"},
                        {"text": " + ".join(f"{x:.3f}" for x in aw) + " = 1", "size": 26, "wt": 600, "mono": True},
                        {"text": "weighted average of the blocks' numbers: 8 more", "size": 26, "c": "violet"}]})
    # b10: 12 chip facts
    for k, (nm, v) in enumerate(D["meta"]):
        nm = nm.replace(" (k)", "").replace(",", "")
        up = k % 2 == 0
        E.append({"type": "tag", "anchor": f"pad{k}_lab", "text": f"{nm} {v:g}", "hl": "mint", "mono": False, "size": 18,
                  "dy": -46 if up else 46, "place": "bc" if up else "tc",
                  "t0": w("b10", "twelve") + 0.07 * k + 0.5, "t1": w("b10", "layer") + 0.2})
    E.append({"type": "chip", "x": 96, "y": 150, "t0": w("b10", "layer"), "t1": en("b10") + 0.4, "accent": "mint",
              "lines": [{"text": "12 facts about the chip", "size": 24, "c": "slate"},
                        {"text": "one layer turns them into 8 numbers", "size": 34, "wt": 600}]})
    # b11: the 56
    for anc, txt, sub, acc, word, nth in (("bar_meta_lab", "chip", "8", "mint", "Eight", 0),
                                          ("bar_wires_lab", "netlist", "32", "cyan", "thirty-two", 0),
                                          ("bar_attend_lab", "DMA attends", "8", "violet", "eight", 1),
                                          ("bar_current_lab", "DMA", "8", "amber", "eight", 2)):
        E.append({"type": "pin", "anchor": anc, "text": txt, "sub": sub, "accent": acc, "size": 24, "subsize": 20,
                  "dx": 0, "dy": -80, "t0": w("b11", word, nth), "t1": en("b12") + 0.6})
    E.append({"type": "number", "x": 960, "y": 96, "anchor": "tc", "value": "56", "size": 150, "c": "ink", "count": 0.7,
              "fmt": "{:.0f}", "from": 0, "to": 56, "label": "numbers  ·  the same slots for 6 blocks or 5,000",
              "t0": w("b11", "fifty-six"), "t1": en("b11") + 0.5})
    # b12: the heads
    E.append({"type": "pin", "anchor": "die_centre", "text": "policy head", "sub": "a score for every cell", "accent": "amber",
              "t0": w("b12", "paints"), "t1": en("b12") + 0.6, "dx": -260, "dy": 40})
    E.append({"type": "pin", "anchor": "gauge_lab", "text": "value head", "sub": "a guess of the final score",
              "accent": "amber", "t0": w("b12", "guesses"), "t1": en("b12") + 0.6, "dx": 60, "dy": -40})
    E.append({"type": "end", "t0": tl["seconds"] - 3.2, "kicker": "Chip design with RL  ·  Part 6",
              "title": "56 numbers, one board", "sub": "8 chip facts  ·  32 netlist  ·  8 attention  ·  8 the next block",
              "credits": ["Shapes and steps: Circuit Training (Google), model_lib.py  ·  weights here: random, untrained",
                          "Voice: Daniel (ElevenLabs)  ·  Music: Observatory (Epidemic Sound)"]})
    return E


_TL = json.load(open(os.path.join(HERE, "timeline", "s56.json")))
POSTER = _finders(_TL)[0]("b11", "fifty-six") + 1.2     # the full bar, just lit


def sfx(tl):
    w, st, en = _finders(tl)
    S_ = [("bloom.mp3", 0.3, 0.5), ("chime.mp3", w("b1", "DMA") - 0.1, 0.35)]
    for b in ("b2", "b3", "b4", "b5", "b6", "b7", "b8", "b9", "b10", "b11", "b12"):
        S_.append(("whoosh.mp3", st(b) - 0.45, 0.3))
    S_ += [("rise.mp3", w("b2", "graph") - 0.2, 0.4), ("beam.mp3", w("b2", "wire") - 0.1, 0.35),
           ("tick.mp3", w("b3", "eight") - 0.05, 0.3), ("fill.mp3", w("b4", "learned"), 0.35),
           ("beam.mp3", w("b5", "listens") - 0.1, 0.4), ("merge.mp3", w("b5", "average") - 0.1, 0.35),
           ("beam.mp3", w("b6", "two") - 0.1, 0.35), ("beam.mp3", w("b6", "three") - 0.1, 0.35),
           ("merge.mp3", w("b7", "squeeze") - 0.1, 0.4), ("tick.mp3", w("b7", "thirty-two"), 0.35),
           ("rise.mp3", w("b8", "DMA's") - 0.1, 0.35), ("beam.mp3", w("b9", "asks") - 0.1, 0.4),
           ("tile.mp3", w("b10", "twelve") - 0.05, 0.35), ("resolve.mp3", w("b11", "fifty-six") - 0.15, 0.5),
           ("fill.mp3", w("b12", "paints"), 0.35), ("chime.mp3", w("b12", "guesses"), 0.3)]
    return S_
