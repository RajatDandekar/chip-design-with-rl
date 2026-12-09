# Can an AI learn to design a chip?

We built a chip small enough to solve exactly, then asked greedy search, simulated annealing, reinforcement learning and AlphaChip's own encoder to find the best layout. This repo has every experiment, every result file, and the source of our 3D film, so you can check each number yourself.

**The website:** https://rajatdandekar.github.io/chip-design-with-rl/

**What we studied:** a 5 × 5 canvas, 6 blocks (Core, Cache, Accel, DMA, MemCtrl, IO) and 7 weighted wires. IO must sit on the edge. The score is the weighted wirelength: for every wire, its weight times its length across plus down. Lower is better.

**What we found:**
- There are 16 × 24 × 23 × 22 × 21 × 20 = **81,607,680** legal layouts. We checked all of them. The best score is **17**, reached by 152 layouts. A random layout averages 51.
- Greedy placement gets 18. Simulated annealing gets 17 in 4 of 5 runs, in 0.008 seconds.
- A REINFORCE policy that cannot see the board finds 17 in every run but keeps it in only **1 of 5**.
- A policy with one row of scores for every board fails: there are 6,693,626 possible boards and a run meets about 27,000 of them. **0 of 10** runs end on 17.
- A policy that sees one feature (how much wire a cell would add) ends on 17 in **5 of 5** runs, in about 2.4 seconds each. That is roughly **300 times** annealing's compute.
- WireMask-BBO with a fixed block order gets 18 every time. Let it search the order too and it gets 17 every time. Only 132 of the 720 orders can reach 17.

More numbers, run by run: [`results/`](results/README.md).

## Run it

Everything is pure Python 3, with no packages to install.

```bash
git clone https://github.com/RajatDandekar/chip-design-with-rl && cd chip-design-with-rl
```
```bash
python3 experiments/experiment.py
```

That runs the brute force, greedy, annealing and both REINFORCE agents (about 2 minutes) and writes `results/results.json`. Then:

```bash
python3 experiments/board_table.py
```
```bash
python3 experiments/wiremask.py
```
```bash
python3 experiments/live_build.py
```
```bash
python3 film/make_data.py 6
```

`board_table.py` is the per-board table (7 seconds), `wiremask.py` is WireMask-BBO (2 seconds), `live_build.py` is the 63-line placer we build live in the lesson (3 seconds, ends on 17), and `make_data.py` computes AlphaChip's 56 numbers for board S3 with the forward pass from Google's [Circuit Training](https://github.com/google-research/circuit_training) code. We re-ran all of them from this repo and got the committed result files back exactly.

## What is in here

| Folder | What |
|---|---|
| `experiments/` | The four experiments |
| `results/` | The JSON files every number on the website comes from, and a [README](results/README.md) with tables |
| `film/` | The 3D film's source: narration script, data, Blender scene, Pillow overlays, Modal render pipeline |
| `docs/` | The website (GitHub Pages). `python3 docs/make_site.py` rebuilds it from `results/` |

The film renders on [Modal](https://modal.com) with Blender 4.2 (Cycles, on an L40S GPU) and needs an ElevenLabs key in `ELEVENLABS_API_KEY` for the narration. The audio, music and render files are not in the repo; the finished film is `docs/film.mp4`.

## Open research problems

Each of these can start on this toy, where you know the right answer, and then move to a real benchmark. The website explains each one and says where to start.

1. Does pre-training really carry over to a new chip?
2. What should the reward be, when proxy wins track the finished chip only weakly?
3. Who should decide the order of the blocks?
4. What does a policy need to see the board, and what do AlphaChip's 56 numbers keep?
5. What is a fair fight between RL and annealing, at equal compute?
6. RL or diffusion, on the same designs and the same full flow?
7. Can RL place big blocks and millions of small cells together, with timing in the reward?

**Want to turn one into a paper?** Vizuara's [Research Assisted Bootcamp for RL and Computer Vision](https://rl-cv-research.vizuara.ai) pairs you with a research team for two months, mentored by Dr. Sreedath Panat and Dr. Rajat Dandekar.

## Links

- The full lesson: [How can an AI learn to design a chip?](https://how-can-an-ai-learn-to-design-a-chi.vercel.app)
- The lesson on Maven: [Chip design using RL, live build from scratch](https://maven.com/p/a26e22/chip-design-using-rl-live-build-from-scratch)
- AlphaChip: Mirhoseini, Goldie et al., [arXiv 2004.10746](https://arxiv.org/abs/2004.10746) (Nature, 2021)
- The critique: Cheng, Kahng et al., [arXiv 2302.11014](https://arxiv.org/abs/2302.11014)
- Google's reply: [That Chip Has Sailed](https://arxiv.org/abs/2411.10053)
- WireMask-BBO: Shi et al., [arXiv 2306.16844](https://arxiv.org/abs/2306.16844)
- ChiPBench: [arXiv 2407.15026](https://arxiv.org/abs/2407.15026)

Rajat Dandekar, [Vizuara AI Labs](https://maven.com/rajat-dandekar). MIT licence.
