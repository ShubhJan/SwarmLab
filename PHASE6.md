# SwarmLab release readiness

**Local review complete.** The working tree contains the proposed release files. No license was applied and no commit, push or publication was performed. The research evidence is preliminary. Start with the [README](README.md), [report](RESEARCH_REPORT.md) or [interview guide](INTERVIEW_PREP.md).

## Repository audit

- The three strategies use a common simulation engine. The viewer and experiments depend on it in one direction. Phase 6 changes no simulation, visualization, statistical or experiment logic.
- The original `benchmark.py` remains useful as a quick historical regression with seeds 42–44. It shares the snapshot diagnostic routine with the larger experiment runner. The CLI and viewer deliberately expose different subsets of settings. The phase notes preserve design rationale and prior measurements.
- The requirements file matches the verified Python 3.12 environment. NumPy, SciPy, Pandas, Matplotlib, Pygame, Pillow and pytest are used directly. The remaining pins cover dependencies of these packages. A clean virtual environment installed successfully and `pip check` found no broken requirements. The pins target the verified environment. Other OS and Python combinations need separate checks.
- The audit found local Windows paths in documentation and research links into an ignored output tree. Commands now start in the repository root. The [archived dataset](assets/quick/) includes the five CSV exports, ten figures, settings and manifest. It excludes temporary checkpoints and plotting caches. The original research outputs remain intact.
- No credentials or unexpectedly tracked temporary files were identified in the current repository files. This was a working-tree check, not an exhaustive historical secret scan. Generated outputs, virtual environments, local environment files, IDE settings, pytest caches and both temporary directory patterns are ignored. Old preview captures and an earlier generated archive are outside the release file set.
- The only new executable is `make_demo.py`. It captures real, paused Pygame surfaces on the dummy SDL driver. The 960 × 700 GIF samples the first 960 simulation steps every 12 steps plus event frames. The 1,179 × 865 colony image uses step 3,240. Setup shows a draft of the initial map. Frame duration is edited for readability and conveys no performance claim.

## Verification record

| Check | Outcome |
| --- | --- |
| Standard suite in existing environment | 116 passed in 33.69 seconds |
| Windows CMD workaround in isolated environment | 116 passed in 52.93 seconds |
| Added tests | None. Existing tests were unchanged |
| Headless baseline, seed 42 | 38 delivered, 24 carried, 138 remaining. First delivery at step 546 |
| Pygame smoke checks | Dummy SDL driver, 20 running frames and 5 paused frames |
| Research archive | 87 matching cases, 1,551 curve observations, 980 metric summaries, 721 curve summaries and 18 paired contrasts |
| Re-export | All five tables agreed with a recomputation from the saved checkpoints. All ten PNGs decoded |
| Full protocol | Dry run only, 255 distinct cases |

The tested commands are in the [README](README.md). Repeat the quick command to rebuild summaries and plots. Exact timings and font rasterization depend on the machine. Pygame desktop interaction, actual GitHub rendering and cross-platform installation still require manual checks. A private preview of the Markdown and animation is advisable before publication.

## Findings to defend

With the original obstacles, 100 ants and 10,000 steps, probabilistic search delivered 74.4 units on average, random walk 37.6 and greedy search 4.2 across the same five seeds. The paired improvement over random was 36.8 units. The bootstrap interval was 32.0–41.6 units, but the exact sign test yielded p = 0.0625. On the two shorter maze runs probabilistic and random both averaged four deliveries. Greedy obtained 89 and 1. These results justify investigating sensitivity to early discoveries rather than claiming a universal winner.

The strongest limitations are the small seed blocks, one layout per environment class, a scalar trail without direction, repeated loops during exact retracing, fixed ID order, finite stocks and censoring of unfinished trips. End-of-run path diagnostics cannot establish when a colony began to cluster.

## Recommended experiments in priority order

Use an activated Python 3.12 environment at the project root. All three commands were checked with `--dry-run` only. Append that flag to preview a plan. Use distinct output directories to keep comparisons auditable.

**1. Confirm the original-map comparison on reserved seeds.** Freeze the default parameters first. The standard full protocol includes 30 paired evaluation seeds and separate sensitivity seeds. Inspect the distribution of paired differences and report all outcomes. Budget about **10 minutes** for 255 simulations and 311.25 million ant turns.

```cmd
python -m experiments --mode full --workers 4
```

**2. Check whether the maze result survives a longer horizon.** Use five new shared evaluation seeds, all three maps and 10,000 steps. Look for rare high-yield greedy runs and plateaus. This is a replication on the existing layouts. The extra five single-setting sensitivity controls are required by the current runner. Budget about **1.5–2 minutes** for 50 simulations and 50 million ant turns.

```cmd
python -m experiments --mode full --output results/map-replay --seeds 3001 3002 3003 3004 3005 --sweep-seeds 4001 4002 4003 4004 4005 --populations 100 --alphas 1 --evaporations 0.01 --diffusions 0.1 --no-interaction --workers 4
```

**3. Repeat the alpha × evaporation grid on ten separate sensitivity seeds.** Keep diffusion at 0.1. Assess whether the direction of the evaporation response varies with alpha before choosing any candidate parameters. The additional comparison case is a single probabilistic control and cannot estimate a paired difference. Budget about **1 minute** for 91 simulations and 27.3 million ant turns.

```cmd
python -m experiments --mode quick --output results/interaction-replay --steps 3000 --strategies probabilistic --seeds 5001 --sweep-seeds 6001 6002 6003 6004 6005 6006 6007 6008 6009 6010 --populations 100 --environments obstacles --alphas 0.5 1 2 --evaporations 0.001 0.01 0.05 --diffusions 0.1 --workers 4
```

These projections use measured seconds per step by strategy and population from the four-worker quick run, divided across four workers. They exclude analysis and figure export. The runner includes all requested study memberships even when a control is shared. CPU contention and changes in carrier counts can affect timing.

## License and commit review

[MIT](https://opensource.org/license/mit) is a suitable permissive option for an educational Python project if the author wants broad reuse with preservation of the required notice. Confirm the copyright holder and any institutional obligations before choosing. No license is granted by this recommendation.

Review the proposed changes locally. Run the final line only if the staged files are correct and you are ready to commit.

```cmd
git status --short
git add .gitattributes .gitignore README.md PHASE2.md PHASE3.md RESEARCH_REPORT.md PHASE6.md INTERVIEW_PREP.md make_demo.py assets
git diff --cached --stat
git diff --cached --check
git commit -m "Package SwarmLab demo, verified research snapshot and reproducibility guides"
```
