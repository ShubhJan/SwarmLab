# SwarmLab

**When does following a pheromone trail help a colony find food, and when does it trap the ants?** SwarmLab uses a seeded Python simulation to compare three local search rules. The interactive viewer and headless experiments share one engine.

[Research report](RESEARCH_REPORT.md) · [Run data](assets/full/raw/runs.csv) · [Paired comparisons](assets/full/summary/paired.csv) · [Interview guide](INTERVIEW_PREP.md)

![Time-lapse of ants exploring, finding food, depositing pheromones and delivering food to the nest](assets/foraging.gif)

*Seed 42, probabilistic search, steps 0–960.* The time-lapse samples paused dashboard frames. Watch the amber carriers appear after step 276 and the first delivery at step 546. The offline rate counters stay at zero.

| Colony at step 3,240 | Map and parameter editor |
| --- | --- |
| ![Real pheromone field and live food balance](assets/colony.png) | ![Setup showing the original walls, food and nest](assets/setup.png) |

## What the experiment found

Across 30 held-out paired runs on the original obstacle map, **probabilistic search delivered 76.2% more food than random walk on average**, winning 29 pairs and tying one.

| Search rule | Mean deliveries | Sample SD | Mean difference vs. random | Final occupied cells, mean |
| --- | ---: | ---: | ---: | ---: |
| Random walk | 43.20 | 7.15 | — | 99.27 |
| Greedy | 8.60 | 14.58 | −34.60 | 7.13 |
| Probabilistic | 76.13 | 15.36 | +32.93 | 96.80 |

Each run used 100 ants, 200 food units and 10,000 steps. Seeds 1001–1030 were shared across strategies. For probabilistic minus random, the paired bootstrap 95% interval was **+26.80 to +39.63**; the exact two-sided sign test gave **p = 3.73 × 10⁻⁹**, excluding the one tie.

The full suite comprises **255 unique simulations and 311.25 million ant turns**. All recorded food balances were conserved. Results are specific to the tested layouts and settings; the five-seed maze comparison was less conclusive.

[Full run data](assets/full/raw/runs.csv) · [Full statistics](assets/full/summary/statistics.csv) · [Full paired contrasts](assets/full/summary/paired.csv) · [Full time-series summaries](assets/full/summary/curves.csv)

| Preliminary delivery curves | Preliminary path repetition and clustering |
| --- | --- |
| ![Quick-suite cumulative delivery curves](assets/quick/figures/02_cumulative.png) | ![Quick-suite final path and occupancy diagnostics](assets/quick/figures/10_stagnation.png) |

The archived five-seed quick experiment showed a 97.9% improvement; the independent 30-seed result above is the primary finding.

## Run locally

Use **Python 3.12**. From the cloned repository root in Windows Command Prompt, run

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python visualize.py
```

On macOS or Linux use `python3.12 -m venv .venv` and `source .venv/bin/activate` before installing. Windows is the verified platform. The viewer needs a desktop. The terminal commands work without a display.

```cmd
python visualize.py --strategy probabilistic --ants 100 --seed 42 --paused
python main.py --strategy random --ants 100 --steps 10000 --seed 42
python benchmark.py
```

The viewer defaults to probabilistic search. The terminal defaults to random walk. `benchmark.py` prints the original nine smoke cases for seeds 42–44, separate from the research dataset.

### Interactive controls

| Action | Controls |
| --- | --- |
| Play, pause, single step, reset | Space, N, R |
| Change target speed | Minus or plus |
| Toggle heatmap or ants | H or A |
| Inspect a cell | Hover for local concentration and stock or ant count |
| Pause and edit a draft | E |
| Select random, greedy or probabilistic | 1, 2 or 3 in Setup |
| Adjust population, alpha, evaporation, diffusion, deposit or stock | Click ± or scroll on a row. Hold Shift for fine changes |
| Paint walls, set food, erase | O, F or X, then left-click. Drag walls or eraser. Right-drag erases |
| Apply and reset, or cancel | Enter or Esc |

The logarithmic heatmap reads actual field values. Setup edits require a reset to protect recorded return paths. See the [viewer guide](PHASE3.md) for rendering and performance checks.

## How it works

An ant can move to eight neighbours. Walls and boundaries block movement, and a diagonal requires both side cells to be open. Each ant sees only legal local destinations. A successful ant carries one unit home by reversing its recorded path, including loops.

- **Random walk** gives each of $k$ legal moves probability $1/k$.
- **Greedy** chooses a maximum concentration, breaking ties uniformly. It explores uniformly with probability 0.1.
- **Probabilistic** samples neighbour $i$ according to its concentration $c_i$. The positive background $\epsilon$ preserves exploration. Setting $\alpha=0$ recovers uniform choice.

$$
p_i=\frac{(c_i+\epsilon)^\alpha}{\sum_j(c_j+\epsilon)^\alpha}
$$

After every ant moves, apply carrier deposits to get capped concentrations $A_i$. With open cardinal neighbours $N_i$, diffusion $D$ and evaporation $r$, the next field is

$$
P'_i=(1-r)\left[(1-D|N_i|)A_i+D\sum_{j\in N_i}A_j\right].
$$

For $0\le D\le 1/4$, diffusion is a weighted average. NumPy exchanges concentration only across open edges. [Model details and stability](PHASE2.md)

```mermaid
flowchart LR
    CLI[Terminal] --> Engine[Simulation engine]
    UI[Pygame session] --> Engine
    Jobs[Experiment workers] --> Engine
    Engine --> Grid[Grid and ant paths]
    Engine --> Policy[Local search strategy]
    Engine --> Field[Optional pheromone field]
    Engine --> Metrics[Run metrics]
    Metrics --> UI
    Metrics --> CSV[Checkpoints and CSV]
    CSV --> Analysis[Paired statistics and figures]
```

## Reproduce the analysis

```cmd
python -m experiments --mode quick --workers 4
python -m experiments --mode full --dry-run
```

Quick mode runs 87 distinct cases covering strategy, population, environment, one-factor sweeps and a 3 × 3 interaction grid. It uses separate sensitivity seeds. **Repeat the quick command** to resume or regenerate summaries and plots from matching checkpoints in `results/quick/`. Use `--output results/replay` with a fresh destination for an independent run. The [archived snapshot](assets/quick/) remains separate. The [readiness report](PHASE6.md) includes ranked follow-up experiments.

The 255-case full design has been executed; reproduce it explicitly with the command below. Runtime depends on hardware and worker load.

```cmd
python -m experiments --mode full --workers 4
```

See [the protocol, uncertainty estimates and all ten plots](RESEARCH_REPORT.md). For options use `python -m experiments --help`.

## Test and regenerate the demo

```cmd
python -m pytest -q
python make_demo.py
```

The exporter uses the existing engine, SDL dummy display and Pillow to write the GIF and both PNGs in `assets/`. Fonts and rasterization can vary by platform.

If Windows denies access to pytest's temporary directory or cache, run this in **CMD** with the environment active.

```cmd
python -m pytest -q --basetemp=.pytest_temp_%RANDOM% -p no:cacheprovider
```

All 116 tests passed with this workaround. CMD chooses a temporary suffix. Pytest clears its selected base directory, so reserve that prefix for disposable files. Git ignores these directories.

## Limits and next questions

SwarmLab is a research-inspired model of decentralized foraging. Scalar trails have no direction, fixed ant order resolves pickup ties, and exact returns reinforce loops. Completed-trip averages omit unfinished trips. Finite food caps throughput. The held-out seed evaluation is complete. Next steps are to repeat across more layouts and separate resource saturation from population effects.

## Research background

- G. Theraulaz and E. Bonabeau (1999). [A Brief History of Stigmergy](https://pubmed.ncbi.nlm.nih.gov/10633572/). *Artificial Life*. Background on indirect coordination through the environment.
- J.-L. Deneubourg, S. Aron, S. Goss and J. M. Pasteels (1990). [The self-organizing exploratory pattern of the Argentine ant](https://link.springer.com/article/10.1007/BF01417909). *Journal of Insect Behavior*. Biological motivation for trail feedback.
- B. Efron (1979). [Bootstrap Methods: Another Look at the Jackknife](https://doi.org/10.1214/aos/1176344552). *The Annals of Statistics*. Background on resampling.
