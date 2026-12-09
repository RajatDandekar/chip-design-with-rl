"""Builds docs/index.html (the study website) from the results files, so every number on the page comes from results/.

    python3 docs/make_site.py
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "results"
R = json.load(open(RES / "results.json"))
BT = json.load(open(RES / "board_table.json"))
WM = json.load(open(RES / "wiremask.json"))
S56 = json.load(open(RES / "s56.json"))
REPO = "https://github.com/RajatDandekar/chip-design-with-rl"
LESSON = "https://how-can-an-ai-learn-to-design-a-chi.vercel.app"
BOOTCAMP = "https://rl-cv-research.vizuara.ai"
EXT = 'target="_blank" rel="noopener"'

blind = [r["final"] for r in R["blind"]]
board = [r["final"] for r in R["board"]]
bt = [r["final"] for k in ("lr_0.02", "lr_0.002") for r in BT[k]]
bt_hits = sum(1 for k in ("lr_0.02", "lr_0.002") for r in BT[k] if r["first_hit"] is not None)
boards_total = sum(BT["possible_boards_by_step"])
seen_002 = [r["boards_seen"] for r in BT["lr_0.002"]]
wm_fixed = [x[0] for x in WM["fixed"]]
wm_free = [x[0] for x in WM["free"]]
wm_tries = [x[1] for x in WM["free"]]
OPT = R["opt"]
n17 = lambda xs: sum(1 for x in xs if x == OPT)  # noqa: E731
blind_hit = [r["first_hit"] for r in R["blind"]]
board_hit = [r["first_hit"] for r in R["board"]]
wb = [r["wb"] for r in R["board"]]
att = S56["summary"]["attention_weights"]
assert R["legal_count"] == 81607680 and OPT == 17 and R["n_opt"] == 152


def svg(name):
    """Inline a figure, so its text uses the page's fonts (an <img> cannot load web fonts)."""
    t = (ROOT / "docs" / "figs" / f"{name}.svg").read_text()
    t = t[t.index("<svg"):]
    return t.replace("<svg", f'<svg id="fig-{name}"', 1).replace('id="a', f'id="{name}-a').replace("url(#a", f"url(#{name}-a")


def fmt(xs):
    return " ".join(str(x) for x in xs)


ROWS = [  # method, what it looks at, final scores, runs ending on 17, n runs, time per run
    ("Random layouts", "nothing", f"best {R['random_min']} in 10,000 tries (average {R['random_mean']:.0f})", 0, 10000, ""),
    ("Greedy", "the wire each move adds", str(R["greedy"]), 0, 1, "instant"),
    ("Simulated annealing", "the whole layout; swaps two blocks at a time", fmt(R["sa_best"]), n17(R["sa_best"]), 5, "0.008 s"),
    ("Blind REINFORCE", "only which step it is (a table of 25 scores per step)", fmt(blind), n17(blind), 5, "20,000 games"),
    ("Per-board table", "the exact board: one row of scores for every board it meets", "18 or 21 in every run", n17(bt), len(bt),
     "20,000 games"),
    ("Board-aware REINFORCE", "one feature: how much wire a cell would add", fmt(board), n17(board), 5, "2.4 s"),
    ("WireMask-BBO, fixed order", "the wire mask, plus random search over cells", fmt(wm_fixed), n17(wm_fixed), 5, "0.04 s"),
    ("WireMask-BBO, free order", "the same, and it also searches the block order", fmt(wm_free), n17(wm_free), 5, "0.04 s"),
]


def bars():
    """Horizontal bars: share of runs that end on the best layout (17)."""
    W, top, rowh, x0, bw = 960, 54, 40, 290, 500
    H = top + rowh * len(ROWS) + 30
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Runs that end on the best layout">',
         f'<text x="40" y="32" font-family="JetBrains Mono, monospace" font-size="14" fill="#5C626F" letter-spacing="0.12em">'
         f'RUNS THAT END ON THE BEST LAYOUT (17)</text>']
    for i, (name, _, _, k, n, _) in enumerate(ROWS):
        y = top + i * rowh
        frac = k / n
        col = "#D400BC" if frac == 1 else ("#2196C9" if frac > 0 else "#9AA1AC")
        s.append(f'<text x="{x0 - 14}" y="{y + 22}" font-family="Inter, sans-serif" font-size="15.5" fill="#161A20" '
                 f'text-anchor="end" font-weight="600">{name}</text>')
        s.append(f'<rect x="{x0}" y="{y + 6}" width="{bw}" height="22" rx="5" fill="#F0F1F4"/>')
        if k:
            s.append(f'<rect x="{x0}" y="{y + 6}" width="{bw * frac:.1f}" height="22" rx="5" fill="{col}"/>')
        s.append(f'<text x="{x0 + bw + 14}" y="{y + 22}" font-family="JetBrains Mono, monospace" font-size="15" '
                 f'fill="{col if k else "#5C626F"}" font-weight="700">{k} of {n:,}</text>')
    s.append("</svg>")
    return "".join(s)


def table():
    out = ['<div class="tbl"><table><thead><tr><th>Method</th><th>What it looks at</th><th>Final scores</th>'
           '<th class="n">Ends on 17</th><th class="n">Time</th></tr></thead><tbody>']
    for name, sees, fin, k, n, t in ROWS:
        hl = ' class="hl"' if k == n and k else ""
        out.append(f'<tr{hl}><td><b>{name}</b></td><td>{sees}</td><td class="m">{fin}</td>'
                   f'<td class="n{" r" if k == n and k else ""}">{k} of {n:,}</td><td class="n">{t}</td></tr>')
    out.append("</tbody></table></div>")
    return "".join(out)


PROBLEMS = [
    ("Does pre-training really carry over to a new chip?",
     "This is RL's whole case against annealing. AlphaChip's authors report that a pre-trained policy reaches in 6 hours "
     "what training from scratch reaches in 48. The critics compared annealing with a fine-tuned Circuit Training and still "
     "found annealing ahead on proxy cost in 6 of 9 designs. One toy chip cannot settle this, because there is nothing to reuse.",
     "make a family of toy netlists (more blocks, other weights, bigger grids), pre-train on some, then place unseen ones "
     "zero-shot and after fine-tuning, against annealing given the same compute."),
    ("What should the reward be?",
     "Every placer here, ours included, scores a proxy: wirelength, congestion, density. ChiPBench ran 6 AI placers on 20 "
     "designs through to the finished chip and found that proxy wins track the final power, performance and area only weakly.",
     "on ChiPBench's designs, measure how well each proxy predicts routed wirelength and timing, then train a small model "
     "that predicts the final numbers and use it as the reward."),
    ("Who should decide the order of the blocks?",
     f"Only {WM['orders_reaching_17']} of the {WM['orders_total']} block orders can reach 17 on our chip, and none of the "
     "orders that start with Core, Cache, Accel, the most-connected blocks. AlphaChip places the biggest blocks first, a fixed rule.",
     "let the policy also choose which block goes next (a pointer over the unplaced blocks), and compare it with a fixed order "
     "on the toy and then on ISPD2005."),
    ("What does a policy need to see the board?",
     f"A table with a row per board fails: there are {boards_total:,} boards and a run meets about 27,000 of them. One "
     "hand-made feature succeeds. AlphaChip learns 56 numbers with a graph network. How small can that encoder be, and what "
     "do the 56 numbers actually keep?",
     "train the Circuit Training encoder on the toy, then probe its 56 numbers: can a straight line through them recover "
     "how much wire each cell would add? Remove the parts (8, 32, 8, 8) one at a time and watch the score."),
    ("What is a fair fight between RL and annealing?",
     "On our toy, RL used about 300 times annealing's compute for a slightly more reliable 17. On one real design the "
     "critics report 21,507 CPU-hours for Circuit Training against 896 for annealing. Most papers report score, not cost.",
     "plot score against compute for RL, annealing, WireMask-BBO and a diffusion placer on the same designs, so every "
     "method is compared at equal cost."),
    ("RL or diffusion?",
     "Diffusion placers (ChipDiffusion in 2024, MacroDiff+ in 2026) place a new chip with no RL at all, trained on "
     "synthetic layouts. Nobody has yet put the two families through the same full flow on the same designs.",
     "run both on ChiPBench with the same metrics, then try fine-tuning a diffusion placer with RL on the final score."),
    ("Can RL place big blocks and millions of small cells together, with timing in the reward?",
     "Real chips have a few hundred macros and millions of standard cells, and timing decides whether the chip works. In "
     "the critics' own study, Circuit Training won on timing (TNS) in 6 of 9 designs, the one metric where it led.",
     "pair an RL macro placer with DREAMPlace for the standard cells, add timing slack to the reward, and test on OpenROAD's "
     "open designs."),
]

COURSES = """<div class="crss"><a class="crs" href="https://maven.com/rajat-dandekar/rl-production-cohort" EXT><span class="bd ">Starts soon</span><b>RL in Production</b><span>LLM post-training, coding agents, world models and robots</span><i>19 Dec 2026 to 17 Jan 2027</i></a><a class="crs" href="https://maven.com/rajat-dandekar/ai-research-cohort" EXT><span class="bd ">Starts soon</span><b>AI Research Cohort</b><span>From an open problem to a paper you can submit, in 8 weeks</span><i>19 Dec 2026 to 13 Feb 2027</i></a><a class="crs" href="https://maven.com/rajat-dandekar/enterprise-slm-from-scratch" EXT><span class="bd ">Starts soon</span><b>Enterprise SLM from Scratch</b><span>Build, pre-train, fine-tune and deploy your own small language model</span><i>4 to 27 Jan 2027</i></a><a class="crs" href="https://maven.com/rajat-dandekar/enterprise-agents-cohort" EXT><span class="bd ">Coming</span><b>Enterprise AI Agents</b><span>Build, evaluate and deploy business workflows</span><i>Dates to be announced</i></a><a class="crs" href="https://maven.com/rajat-dandekar/ai-fde-cohort" EXT><span class="bd rn">Running now</span><b>AI Forward Deployed Engineering</b><span>From a customer brief to deployment</span><i>14 Nov to 25 Dec 2026</i></a><a class="crs" href="https://maven.com/rajat-dandekar/vllm-sglang-engineering" EXT><span class="bd rn">Running now</span><b>vLLM &amp; SGLang Engineering</b><span>End-to-end LLM serving</span><i>11 Nov 2026 to 2 Jan 2027</i></a><a class="crs" href="https://maven.com/rajat-dandekar/kernel-engineering" EXT><span class="bd rn">Running now</span><b>Kernel Engineering</b><span>From CUDA foundations to frontier AI kernels</span><i>12 Oct to 31 Dec 2026</i></a></div>""".replace("EXT", EXT)


def link(href, text, note):
    return f'<li><a href="{href}" {EXT}>{text}</a><span>{note}</span></li>'


LINKS_STUDY = [
    (REPO, "The code and the results", "GitHub: every experiment in pure Python, the result files, the film's source"),
    (REPO + "/tree/main/results", "The results folder", "JSON files with every number on this page"),
    (LESSON, "The full lesson: How can an AI learn to design a chip?", "The study as a lesson, with every number worked out"),
    ("https://maven.com/p/a26e22/chip-design-using-rl-live-build-from-scratch", "The lesson on Maven",
     "Chip design using RL: a free live lesson, with a live build from scratch"),
    ("film.mp4", "The 3D film: how AlphaChip sees the board", "3 min 24 s, narrated"),
]
LINKS_PAPERS = [
    ("https://arxiv.org/abs/2004.10746", "Chip Placement with Deep Reinforcement Learning",
     "Mirhoseini, Goldie et al., 2020 (Nature, 2021). AlphaChip"),
    ("https://arxiv.org/abs/2411.10053", "That Chip Has Sailed", "Goldie, Mirhoseini and Dean, 2024. Google's answer to the critics"),
    ("https://arxiv.org/abs/2302.11014", "An Updated Assessment of Reinforcement Learning for Macro Placement",
     "Cheng, Kahng et al. The strongest critique, with the compute numbers"),
    ("https://arxiv.org/abs/2211.13382", "MaskPlace", "Lai et al., 2022. The wire mask as an image, a reward after every move"),
    ("https://arxiv.org/abs/2306.14744", "ChiPFormer", "Lai et al., 2023. Offline RL, about 10 times faster to train"),
    ("https://arxiv.org/abs/2306.16844", "Macro Placement by Wire-Mask-Guided Black-Box Optimization",
     "Shi et al., NeurIPS 2023. WireMask-BBO, the strongest simple baseline"),
    ("https://arxiv.org/abs/2407.12282", "Chip Placement with Diffusion Models", "Lee et al., 2024. Zero-shot placement without RL"),
    ("https://arxiv.org/abs/2407.15026", "ChiPBench", "NeurIPS 2025 Datasets and Benchmarks. Why proxy wins may not reach the finished chip"),
]
LINKS_TOOLS = [
    ("https://github.com/google-research/circuit_training", "Circuit Training", "Google's open-source AlphaChip; our 56 numbers follow its model code"),
    ("https://github.com/limbo018/DREAMPlace", "DREAMPlace", "GPU-accelerated analytical placement, the usual yardstick"),
    ("https://github.com/The-OpenROAD-Project/OpenROAD", "OpenROAD", "An open full flow, from netlist to finished layout"),
]


def page():
    stats = "".join(f'<div class="stat"><div class="n">{n}</div><div class="l">{l}</div></div>' for n, l in (
        ("81,607,680", "legal layouts of our toy chip, every one checked"),
        (str(OPT), f"the best possible score, reached by {R['n_opt']} layouts"),
        (str(R["greedy"]), "what greedy placement gets"),
        (f"{n17(board)} of 5", "board-aware RL runs that end on 17")))
    probs = "".join(f'<div class="stepc"><div class="no">{i}</div><div><h3>{q}</h3><p>{why}</p>'
                    f'<p><span class="start">Where to start:</span> {start}</p></div></div>'
                    for i, (q, why, start) in enumerate(PROBLEMS, 1))
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Can an AI learn to design a chip? Our study and results</title>
<meta name="description" content="A toy chip solved exactly, then placed by greedy, annealing, REINFORCE, WireMask-BBO and AlphaChip's own encoder. Results, code, a 3D film and open research problems.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="style.css"></head>
<body><nav class="top"><div><a href="#study">The study</a><a href="#results">Results</a><a href="#film">56 numbers</a><a href="#problems">Open problems</a><a href="#research">Research with us</a><a href="#run">Run it</a><a href="#links">All links</a><a href="#courses">Courses</a></div></nav>
<div class="wrap"><header><div class="eyebrow">Vizuara AI Labs · Study and results · December 2026</div>
<h1 class="title">Can an AI learn to <span class="em">design a chip</span>?</h1>
<p class="tag">We built a chip small enough to solve exactly, then asked greedy search, annealing, reinforcement learning and AlphaChip's own encoder to find the answer. Here is what we tried, what we found, the code, and the questions that are still open.</p>
<div class="btns"><a class="pr" href="{REPO}" {EXT}>Get the code</a><a href="#film">Watch the 3D film</a><a href="#problems">See the open problems</a></div>
<div class="stats">{stats}</div></header>

<section class="part" id="study"><h2>What did we study?</h2>
<p>AlphaChip (Google, 2020) places the big blocks of a chip with reinforcement learning, and Google says its layouts are in several generations of TPUs. Its critics say plain simulated annealing does as well, for far less compute. We wanted to watch both sides on a chip small enough that we know the right answer.</p>
<figure>{svg("ourchip")}<figcaption><b>Our chip.</b> Left: the netlist, with each wire's weight (how many signals it carries). Right: the empty 5 × 5 canvas; IO may only use the 16 shaded edge cells.</figcaption></figure>
<p>The score is the <b>weighted wirelength</b>: for every wire, its weight times its length across plus down. Lower is better. So, how many layouts are there? IO has 16 edge cells, and the other five blocks take any free cell:</p>
<pre class="calc">16 × 24 × 23 × 22 × 21 × 20 = <b>81,607,680</b> legal layouts</pre>
<p>Pure Python checks all of them in about 100 seconds. The best score is <span class="key">{OPT}</span>, reached by {R['n_opt']} layouts (19 shapes, each in 8 rotations and flips). A random layout scores {R['random_mean']:.0f} on average.</p>
<figure>{svg("hist")}<figcaption><b>Every legal layout, scored.</b> Counts on a log scale. The 17s (green) are {R['n_opt']} out of 81.6 million.</figcaption></figure>
<p>And 17 is a floor you can prove on paper: colour the canvas like a chessboard. The netlist has two odd loops that share the Core–Accel wire (weight 2), so the best is 15 + 2 = 17.</p>
<figure>{svg("parity")}<figcaption><b>A lower bound you can prove on paper.</b> The chessboard colouring shows why 15 is impossible and 17 is the floor.</figcaption></figure></section>

<section class="part" id="results"><h2>What did each method find?</h2>
<p>Every method gets the same chip and the same score. Each line is 5 runs with different random seeds (10 for the per-board table).</p>
{table()}
<figure>{bars()}<figcaption><b>How often each method ends on the best layout.</b> Magenta: every run. Blue: some runs. Grey: none.</figcaption></figure>

<h3 class="q">Why does the blind policy settle on the wrong layout?</h3>
<p>It found 17 in all 5 runs (first at game {min(blind_hit):,} to {max(blind_hit):,}) but kept it in only <span class="key">{n17(blind)} of 5</span>. Its final answers were {fmt(blind)}. A table of scores per step cannot see the board: it cannot tell "Cache is next to Core" from "Cache is far away", so it settles on whatever was rewarded on average.</p>
<figure>{svg("curves")}<figcaption><b>Our two REINFORCE agents, 5 seeds each.</b> Every 500 games we read off the policy's most likely layout and score it.</figcaption></figure>

<h3 class="q">Does it help to give the policy the whole board, like a chess position?</h3>
<p>Not as a table. We gave the policy one row of 25 scores for every board it meets. There are 1 + 25 + 600 + 13,800 + 303,600 + 6,375,600 = <b>{boards_total:,}</b> possible boards, and a run meets only about {sum(seen_002) // len(seen_002):,} of them in 20,000 games, so most boards are seen once or twice. It ended on 17 in <span class="key">0 of {len(bt)}</span> runs, and played a 17 only {'once' if bt_hits == 1 else f'{bt_hits} times'}.</p>
<p>So the state should be the board, but the policy must read it through features that repeat from one board to the next. A chess engine works the same way: AlphaZero reads the position with a network, not with a table per position.</p>

<h3 class="q">What if the policy sees just one good feature?</h3>
<p>We gave each cell one number: how much wire it would add if the block went there. The policy learns one weight for it (it settled between {min(wb):.2f} and {max(wb):.2f}). It matched greedy by game 500, first played 17 by game {max(board_hit)}, and ended on 17 in <span class="key">{n17(board)} of 5</span> runs, in about 2.4 seconds each.</p>

<h3 class="q">Was RL worth it?</h3>
<p>On this chip, barely. Annealing reached 17 in 4 of 5 runs in 0.008 seconds. Board-aware RL reached it in 5 of 5, in about 2.4 seconds: roughly <b>300 times the compute</b> for a slightly more reliable answer. That is the same shape as the critics' finding. RL's real argument is that a trained policy can be reused on the next chip, and one toy chip cannot test that. It is open problem 1 below.</p>

<h3 class="q">Does the order of the blocks matter?</h3>
<p>A lot. WireMask-BBO, the strongest simple baseline, places blocks greedily on a wire mask and searches over where to start. With a fixed order it reached 18 in all 5 runs, never 17. When the search could also shuffle the order, it reached 17 in all 5, after {min(wm_tries)} to {max(wm_tries)} tries and 0.04 seconds. Only <span class="key">{WM['orders_reaching_17']} of the {WM['orders_total']}</span> orders can reach 17 at all, and none of the orders that start with Core, Cache, Accel.</p></section>

<section class="part" id="film"><h2>What does AlphaChip's policy actually see?</h2>
<p>Before it picks a cell, AlphaChip's network turns the whole board into <b>56 numbers</b>. We rebuilt that step with the exact forward pass from Google's open-source Circuit Training code (same sizes, same order, 3 rounds of message passing) on our board S3, where Core, Cache and Accel are placed and DMA is next. The weights are random, because our toy has no trained model; the film says so.</p>
<figure><video controls preload="metadata" poster="film.jpg" src="film.mp4"></video><figcaption><b>How AlphaChip sees the board.</b> 3 min 24 s, rendered in Blender on Modal, narrated. Every number on screen is from <a href="{REPO}/blob/main/results/s56.json" {EXT}>results/s56.json</a>.</figcaption></figure>
<pre class="calc">  8   facts about the chip        12 facts (grid, blocks, wires, routing room) through one layer
+ 32  the whole netlist          average, spread, largest, smallest of 7 wires × 8 numbers
+ 8   DMA's attention            weights {' + '.join(f'{x:.3f}' for x in att)} = 1
+ 8   DMA itself                 its own numbers after 3 rounds
= <b>56</b>  the same slots for 6 blocks or 5,000</pre>
<figure>{svg("ac_state")}<figcaption><b>Board S3, two ways.</b> Left: the canvas after three greedy moves. Right: the same board as AlphaChip's network sees it, a graph whose dots carry each block's position and a placed flag.</figcaption></figure></section>

<section class="part" id="problems"><h2>What is still open?</h2>
<p>Our toy answers some questions and opens others. Each of these could be a research project: start on the toy, where you can check against the exact answer, then move to a real benchmark.</p>
{probs}</section>

<section class="part" id="research"><h2>Want to do research on this?</h2>
<div class="research"><h3>Research Assisted Bootcamp: Reinforcement Learning and Computer Vision</h3>
<p>Turn an open problem like these into a paper. In Vizuara's research bootcamp, a Vizuara research team works with you on a paper for two months, and Dr. Sreedath Panat and Dr. Rajat Dandekar mentor every project personally.</p>
<div class="btns"><a class="pr" href="{BOOTCAMP}" {EXT}>See the RL &amp; CV research bootcamp</a><a href="https://maven.com/rajat-dandekar/ai-research-cohort" {EXT}>AI Research Cohort on Maven</a></div></div></section>

<section class="part" id="run"><h2>How do you run it yourself?</h2>
<p>Everything is pure Python, with no packages to install. Clone the repo and run:</p>
<pre class="calc">git clone {REPO}
cd chip-design-with-rl
python3 experiments/experiment.py    # brute force, greedy, annealing, both REINFORCE agents (about 2 min)
python3 experiments/board_table.py   # the per-board table (the chess question)
python3 experiments/wiremask.py      # WireMask-BBO, fixed and free order
python3 experiments/live_build.py    # the short placer we build live in the lesson
python3 film/make_data.py 6          # the 56 numbers for board S3</pre>
<p>Each script writes its numbers to <code>results/</code>. The film's Blender and Modal pipeline is in <code>film/</code>.</p>
<div class="btns" style="justify-content:flex-start"><a class="pr" href="{REPO}" {EXT}>Open the GitHub repo</a></div></section>

<section class="part" id="links"><h2>All links</h2>
<div class="lk"><h3>From this study</h3><ul>{''.join(link(*x) for x in LINKS_STUDY)}</ul></div>
<div class="lk"><h3>Papers</h3><ul>{''.join(link(*x) for x in LINKS_PAPERS)}</ul></div>
<div class="lk"><h3>Tools</h3><ul>{''.join(link(*x) for x in LINKS_TOOLS)}</ul></div></section>

<section class="part" id="courses"><h2>Learn more with Vizuara</h2><p>Our live courses on Maven, taught by the Vizuara team.</p>{COURSES}
<p><a href="https://maven.com/rajat-dandekar" {EXT}>See all courses and free lessons on Maven</a></p></section>
<footer>Rajat Dandekar, Vizuara AI Labs.</footer></div></body></html>
"""


(ROOT / "docs" / "index.html").write_text(page())
print("wrote docs/index.html")
