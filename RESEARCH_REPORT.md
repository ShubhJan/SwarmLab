# Does local pheromone guidance improve food delivery?

**Full held-out evaluation and archived quick-suite evidence** · [Methods and setup](README.md) · [Individual runs](assets/quick/raw/runs.csv) · [Paired contrasts](assets/quick/summary/paired.csv)

In 30 held-out paired runs of 10,000 steps on the original obstacle map, probabilistic search delivered **76.13** food units per run, random walk **43.20** and greedy search **8.60**. Probabilistic search improved mean delivery by **76.23%**, winning 29 comparisons, tying one and losing none. The full suite includes 255 unique simulations; all recorded food balances were conserved. This supports improved food delivery on the tested obstacle map, not universal superiority.

[Full runs](assets/full/raw/runs.csv) · [Full paired contrasts](assets/full/summary/paired.csv) · [Full statistics](assets/full/summary/statistics.csv) · [Full time-series summaries](assets/full/summary/curves.csv)

The following quick-suite figure is retained as historical preliminary evidence.

![Quick-suite seed-level outcomes, means and intervals](assets/quick/figures/01_comparison.png)

## Study design

SwarmLab is a research-inspired simulation of decentralized ant foraging. It explores indirect coordination through changes in a shared environment. It makes no claim of reproducing a particular paper or implementing classical traveling-salesperson Ant Colony Optimization.

The primary outcome is cumulative units **delivered to the nest by the final step**. A colony run is the experimental unit. Ants within a colony share stock and trails and cannot be treated as independent replicates. Strategy comparisons use matching seeds, resources, maps, colony sizes and time budgets. Once decisions diverge, the strategies may consume random draws differently. The study evaluates the existing algorithms without changing their parameters based on these results.

| Study | Quick mode, executed | Full mode, executed | Conditions |
| --- | --- | --- | --- |
| Algorithm comparison | 101–105, 10,000 steps | 1001–1030, 10,000 steps | All strategies, original map, 100 ants |
| Population | 101–102, 3,000 steps | 1001–1005, 10,000 steps | All strategies, original map, 25, 50, 100, 200 and 500 ants |
| Environment | 101–102, 3,000 steps | 1001–1005, 10,000 steps | All strategies, 100 ants, open, original and maze maps |
| One-factor sensitivity | 201–202, 3,000 steps | 2001–2005, 10,000 steps | Probabilistic, 100 ants, original map |
| Alpha and evaporation | Same sensitivity seeds and budget | Same full sensitivity seeds and budget | Nine combinations at diffusion 0.1 |

The seed ranges are inclusive. These blocks exclude the original smoke seeds 42–44. The evaluation and sensitivity blocks are disjoint. Retain the full evaluation block as a holdout if selecting a candidate setting using sensitivity data. Do not count shared controls as additional evidence. The 107 quick study memberships correspond to 87 unique simulations. Control cases shared between studies run once. Different step budgets remain separate. The quick secondary runs are shorter than the primary comparison.

### What stays fixed

All maps are 100 × 100 grids with a nest at (50, 50) and 100 units at each of (25, 25) and (75, 75). Open has no walls. The original map has two 16-cell walls. The maze has four vertical walls at x = 30, 40, 60 and 70 with nine-cell doorways centered at y = 32, 57, 43 and 68 respectively. Before simulation, the runner checks that both sources can be reached from the nest using the engine's actual movement rules.

Ants can overlap and take eight-direction steps without crossing blocked corners. On pickup each carrier retraces its exact outbound path, including loops, and delivers one unit. Empty-handed nest visits reset the current path. Ants update in fixed ID order. The field updates after the colony moves. The default deposit is 1, per-cell cap 100, diffusion 0.1, evaporation 0.01, alpha 1, epsilon 0.1 and greedy exploration probability 0.1. Each simulation starts from the same initial state except for the named experimental factors.

## Mathematical background

For $k$ legal moves, random walk assigns $1/k$ to each. A greedy searcher explores uniformly with probability $q$ and otherwise selects a maximum at random. If $m$ cells share that maximum, each receives probability $q/k+(1-q)/m$ and the others receive $q/k$. Probabilistic search uses

$$
p_i=\frac{(c_i+\epsilon)^\alpha}{\sum_j(c_j+\epsilon)^\alpha}.
$$

Here $c_i$ is the local trail concentration. Alpha zero gives uniform movement, and positive epsilon makes weak gradients less decisive. With $n_i$ carriers leaving cell $i$, deposit $b$, cap $M$, diffusion $D$, evaporation $r$ and open cardinal neighbours $N_i$, the field advances by

$$
A_i=\min(M,P_i+b n_i),\qquad
P'_i=(1-r)\left[(1-D|N_i|)A_i+D\sum_{j\in N_i}A_j\right].
$$

The engine clips to the valid range. The coefficient $D\leq1/4$ keeps all weights nonnegative. Obstacle edges carry no flux. See [Phase 2](PHASE2.md) for derivation and update timing.

### Measurements and censoring

The runner samples cumulative delivery at step zero, every 250 steps and at the horizon even if it falls between intervals. Every sample checks that delivered, carried and remaining food sum to 200. With $Y$ deliveries, $T$ steps and $A$ ants, throughput is $1000Y/T$ and per-ant efficiency is $Y/A$. Steps/s measures engine updates only. Parallel workers share hardware, so their rates are descriptive.

One delivery equals one completed round trip. Food still carried at the horizon is recorded separately. Failed discovery or delivery stays in the delivery mean as zero when appropriate. Absent event times and undefined trip lengths are blank in CSV. Event-time means use only observed events, with valid counts and success indicators. They do not estimate unrestricted time to event. The trip average is the mean of **run-level** completed-trip averages. Long incomplete trips contribute no length to it. All 87 quick runs had at least one delivery.

Repeated path entries are $100(1-\sum_a | \mathrm{unique}(L_a)| / \sum_a |L_a|)$ for each ant's currently stored path $L_a$. Counts include the nest and exclude portions already popped on return. Occupancy counts distinct final ant cells. Reversals count stored paths ending A–B–A. These are end-of-run snapshots, not cumulative movement histories.

### Uncertainty and comparisons

For every metric the summary records valid count, total runs, mean, median, sample standard deviation and the 95% Student interval $\bar{x}\pm t_{0.975,n-1}s/\sqrt{n}$. Intervals and sample SD are blank for fewer than two observations. Time-curve intervals are pointwise. Intervals can extend outside the physical range, especially at two seeds. Equal observed values can produce zero-width intervals without establishing certainty.

For paired comparisons define $\Delta_s=Y_{s,\mathrm{strategy}}-Y_{s,\mathrm{random}}$. Resample these differences with replacement 10,000 times using NumPy seed 75319. The 2.5th and 97.5th percentiles of the resampled means give the paired bootstrap interval. Relative improvement is $100\bar{\Delta}/\bar{Y}_{\mathrm{random}}$, left blank for a zero baseline. The standardized paired effect $d_z=\bar{\Delta}/s_\Delta$ is blank for zero or undefined SD. The exact two-sided sign test uses wins and losses, excluding ties. Its p-values are unadjusted exploratory diagnostics.

## Preliminary primary results (quick suite)

| Seed | Random | Greedy | Probabilistic | Greedy minus random | Probabilistic minus random |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 101 | 34 | 4 | 74 | −30 | +40 |
| 102 | 40 | 1 | 84 | −39 | +44 |
| 103 | 35 | 4 | 65 | −31 | +30 |
| 104 | 31 | 8 | 71 | −23 | +40 |
| 105 | 48 | 4 | 78 | −44 | +30 |

| Strategy | Mean | Median | Sample SD | 95% t interval | Food per 1,000 steps | First delivery, mean step | Completed trip, mean moves |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| Random | 37.6 | 35 | 6.66 | 29.34 to 45.86 | 3.76 | 890.2 | 4,282.28 |
| Greedy | 4.2 | 4 | 2.49 | 1.11 to 7.29 | 0.42 | 868.0 | 991.30 |
| Probabilistic | 74.4 | 74 | 7.16 | 65.51 to 83.29 | 7.44 | 890.2 | 3,769.55 |

| Compared with random | Mean difference | Paired bootstrap 95% interval | Relative change | Paired $d_z$ | Wins / ties / losses |
| --- | ---: | --- | ---: | ---: | --- |
| Greedy | −33.4 | −39.8 to −27.4 | −88.8% | −4.07 | 0 / 0 / 5 |
| Probabilistic | +36.8 | +32.0 to +41.6 | +97.9% | +5.73 | 5 / 0 / 0 |

The intervals summarize the observed pairs. With only five differences all of the same sign, percentile resampling cannot produce the opposite sign. The exact two-sided sign test gives **p = 0.0625** for each contrast, the smallest attainable two-sided value with five non-tied pairs. Neither clears a 5% threshold on that test. The sign test measures consistency of direction, while the bootstrap estimates uncertainty in the average magnitude under resampling of these five observations. Neither tells us how often a rare, high-yield recruitment event would arise on an unseen map. The large standardized effects are sensitive to the small sample SD. The independent 30-seed evaluation is reported below.

![Cumulative deliveries](assets/quick/figures/02_cumulative.png)

### Why greedy search stalled

Mean first discovery was 458.8 steps in every strategy. The difference emerged after pickup. By step 2,000 greedy search had already delivered every unit it would deliver in all five runs. Over the next 8,000 steps probabilistic search added 65.0 units per run on average and random walk added 32.8. Greedy ended with an average of 195.8 units still available and no food in transit. Depletion cannot explain its plateau.

| Strategy | Repeated entries | Occupied cells | A–B–A endings | Remaining | In transit |
| --- | ---: | ---: | ---: | ---: | ---: |
| Random | 68.02% | 99.4 | 9.4 | 136.2 | 26.2 |
| Greedy | 96.63% | 6.0 | 82.4 | 195.8 | 0.0 |
| Probabilistic | 70.21% | 96.0 | 14.4 | 96.8 | 28.8 |

Greedy final peaks ranged from about $7.9\times10^{-43}$ to $1.0\times10^{-40}$. Even these tiny differences still rank neighbours. A local maximum can attract ants back on the next move. Repeated visits in a carrier's recorded route can also reinforce loops. Probabilistic search retains exploration as levels fade toward zero. With a unique maximum among eight neighbours, a greedy ant selects it with probability 0.9 + 0.1/8 = 0.9125, whether the peak is strong or almost zero. By contrast, when all concentrations are tiny compared with epsilon, the probabilistic weights approach equality. The observations support a stagnation explanation but do not isolate the causal contributions of retracing, diffusion and reinforcement. The earlier [zero-deposit control](PHASE2.md) offers supporting evidence from a separate seed.

![End-of-run path diagnostics](assets/quick/figures/10_stagnation.png)

## Preliminary secondary experiments (quick suite)

Each point below is based on just **two seeds and 3,000 steps**. The tables and figures are exploratory. No parameter was selected for final evaluation from these observations.

### Population and computational cost

| Ants | Random delivered | Greedy delivered | Probabilistic delivered | Probabilistic food / ant | Probabilistic food / 1,000 steps |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 25 | 3.0 | 1.0 | 5.0 | 0.200 | 1.67 |
| 50 | 6.0 | 1.0 | 4.5 | 0.090 | 1.50 |
| 100 | 9.0 | 2.5 | 14.5 | 0.145 | 4.83 |
| 200 | 16.0 | 2.0 | 52.0 | 0.260 | 17.33 |
| 500 | 51.0 | 19.0 | 186.5 | 0.373 | 62.17 |

At 500 ants, both probabilistic runs exhausted the sources. They delivered 190 and 183 units with 10 and 17 still in transit. Supply limits delivery to 200 units, 0.4 per ant and 66.67 per 1,000 steps at this budget. Extrapolating gains beyond this point would confound search performance with resource scarcity.

In the 100-ant population panel, mean steps/s were 2,482 random, 1,195 greedy and 1,067 probabilistic. At 500 they fell to 502, 265 and 235. The observed runs use concurrent workers. Timing is machine dependent.

![Population](assets/quick/figures/03_population.png)
![Cost](assets/quick/figures/09_performance.png)

### One-factor sweeps and interaction

| Factor | Levels in plotted order | Mean deliveries in the same order |
| --- | --- | --- |
| Alpha | 0, 0.5, 1, 2, 5 | 8, 18, 19, 9, 6 |
| Evaporation | 0.001, 0.01, 0.05, 0.1 | 27, 19, 10.5, 10 |
| Diffusion | 0, 0.05, 0.1, 0.2 | 6.5, 14.5, 19, 20 |

The default control averaged 19. At alpha 2, reducing evaporation from 0.01 to 0.001 changed mean delivery from 9 to 23. At alpha 0.5 the same change moved the mean from 18 to 18.5. This suggests a possible interaction worth checking on additional sensitivity seeds. The 3 × 3 grid does not establish an optimum.

[Alpha](assets/quick/figures/04_alpha.png) · [Evaporation](assets/quick/figures/05_evaporation.png) · [Diffusion](assets/quick/figures/06_diffusion.png)

![Interaction](assets/quick/figures/07_interaction.png)

### Robustness depends on the map and seed

Each entry shows deliveries for seeds **101 / 102** in that order.

| Map | Random | Greedy | Probabilistic |
| --- | --- | --- | --- |
| Open | 10 / 6 | 41 / 2 | 37 / 17 |
| Original obstacles | 9 / 9 | 4 / 1 | 7 / 22 |
| Maze | 3 / 5 | 89 / 1 | 5 / 3 |

On the maze, greedy's mean of 45 hides extreme variation. On seed 101 the colony delivered 65 units between steps 2,000 and 2,250, then none through step 3,000. Seed 102 delivered only one unit. Both runs finished on eight occupied cells. A late snapshot of clustering alone cannot tell whether a colony found a productive trail earlier. Probabilistic and random walk both averaged 4 in this maze. The primary ordering did not hold uniformly. Within the original obstacle map, probabilistic also trailed random at 3,000 steps on seed 101 (7 versus 9) before overtaking it at 10,000 (74 versus 34). The horizon is part of the comparison.

![Environment](assets/quick/figures/08_environment.png)

## Full held-out evaluation

The uploaded full-run CSV contains 255 unique case IDs, all with 10,000 steps, representing 311,250,000 ant turns. Delivered, remaining and in-transit food sum to the initial stock of 200 in every record. The primary comparison includes exactly 30 matched seeds (1001–1030) per strategy. The means, paired win counts and sign-test result below were independently recomputed from the run records; bootstrap intervals are taken from the exported paired summary.

| Strategy | Mean deliveries | Median | Sample SD | 95% t interval | Mean completed-trip moves |
| --- | ---: | ---: | ---: | --- | ---: |
| Random | 43.20 | 44.5 | 7.15 | 40.53–45.87 | 4,133.54 |
| Greedy | 8.60 | 2.0 | 14.58 | 3.16–14.04 | 766.37 |
| Probabilistic | 76.13 | 72.0 | 15.36 | 70.40–81.87 | 3,601.22 |

| Compared with random | Mean difference | Paired bootstrap 95% interval | Relative change | Wins / ties / losses | Exact two-sided sign p |
| --- | ---: | --- | ---: | --- | ---: |
| Greedy | −34.60 | −39.73 to −28.70 | −80.09% | 2 / 0 / 28 | 8.68 × 10⁻⁷ |
| Probabilistic | +32.93 | +26.80 to +39.63 | +76.23% | 29 / 1 / 0 | 3.73 × 10⁻⁹ |

The held-out comparison confirms the direction of the quick-suite result without preserving its larger 97.9% effect estimate. Greedy still showed strong clustering (7.13 occupied cells on average) and repetition (96.68% of currently stored path entries), but won two comparisons. These diagnostics support, rather than prove, the stagnation mechanism.

### Full secondary experiments

Each secondary condition uses five seeds. The environment and population panels share a subset of primary evaluation cases; sensitivity seeds remain separate.

| Environment | Random | Greedy | Probabilistic | Probabilistic relative change |
| --- | ---: | ---: | ---: | ---: |
| Open | 43.8 | 3.8 | 82.4 | +88.13% |
| Original obstacles | 41.8 | 8.8 | 73.0 | +74.64% |
| Maze | 16.2 | 1.0 | 22.0 | +35.80% |

The maze paired bootstrap interval is −1.6 to +13.4 deliveries, so a reliable maze benefit is not established.

| Ants | Random | Greedy | Probabilistic |
| ---: | ---: | ---: | ---: |
| 25 | 11.6 | 3.2 | 12.2 |
| 50 | 19.4 | 1.8 | 32.8 |
| 100 | 41.8 | 8.8 | 73.0 |
| 200 | 89.2 | 18.2 | 151.2 |
| 500 | 177.4 | 80.4 | 200.0 |

All five 500-ant probabilistic runs reached the 200-unit delivery ceiling. The resulting saturation prevents an unrestricted scalability conclusion.

| Factor | Tested levels | Mean deliveries in order |
| --- | --- | --- |
| Alpha | 0, 0.5, 1, 2, 5 | 45.0, 63.8, 62.8, 55.4, 27.0 |
| Evaporation | 0.001, 0.01, 0.05, 0.1 | 96.6, 62.8, 47.2, 43.6 |
| Diffusion | 0, 0.05, 0.1, 0.2 | 35.0, 82.0, 62.8, 82.8 |

These are exploratory sensitivity estimates, not a validated optimum. No settings are changed in the primary comparison. The full CSV exports are linked at the top of this report; the quick-suite plots above remain explicitly preliminary.

## Validity limits

1. A scalar field carries no explicit food direction, remaining quantity or distance. A depleted source can leave an attractive residual signal.
2. Exact path retracing reinforces repeated cells and makes successful trip duration dependent on exploration history. The short greedy trip average reflects a small selected set of completed trips.
3. ID order favours earlier ants competing for a last unit. The same rule applies to every strategy.
4. Only one layout represents each map class. Shared seeds help pairing within a condition. Reusing them across panels does not add independent replicates.
5. There is no adjustment for multiple exploratory comparisons. Report uncertainty and test more layouts before generalizing; the held-out seed protocol is now complete.

## Reproduce and audit

After [installing the dependencies](README.md), run these commands from the repository root in Windows CMD.

```cmd
".venv\Scripts\python.exe" -m pytest -q -W error
".venv\Scripts\python.exe" -m experiments --mode quick --workers 4
".venv\Scripts\python.exe" -m experiments --mode full --dry-run
```

The archived [quick snapshot](assets/quick/) is a reference dataset. On a fresh clone, the quick command runs the simulations and writes local checkpoints under `results/quick/`. Repeat that command with the same configuration to regenerate all CSVs and plots from the checkpoints. They are deliberately separate from the archived data. Use one writer per directory. For independent timing or a clean replay, append `--output results\quick-replay` using an unused directory. To reproduce the larger held-out suite explicitly, run

```cmd
".venv\Scripts\python.exe" -m experiments --mode full --workers 4
```

The quick simulation phase took **83.57 seconds** using four spawned workers for 43.35 million ant turns. Plotting and analysis are additional. The completed full suite has 255 unique simulations and 311.25 million ant turns. Weighting measured seconds per step by strategy and colony size gives about 2,354 aggregate engine seconds, or roughly 10 minutes with four workers at similar load. This was a pre-run projection, not measured full wall-clock time. Hardware, scheduling, late-stage depletion and unequal worker loads can change it.

### Generated artifacts and verification

- [Run manifest](assets/quick/manifest.json) and [settings](assets/quick/settings.json) describe the exact cases, obstacles, fixed parameters and software. Quick and full outputs are separate. A changed simulation source fingerprint, design or interval requires a new directory.
- [Runs](assets/quick/raw/runs.csv) contains 87 unique simulations. Join the 1,551 [cumulative observations](assets/quick/raw/cumulative.csv) by `case_id`. The pipe-separated `studies` field records every use of a shared simulation.
- [Metric summaries](assets/quick/summary/statistics.csv) has 980 rows. [Curve summaries](assets/quick/summary/curves.csv) has 721 rows. [Paired contrasts](assets/quick/summary/paired.csv) has 18 rows. Ten 300-dpi figures are in [figures](assets/quick/figures/).
- All 116 tests passed with warnings promoted to errors. Checks included the original 103 tests, seed matching, missing events, analytic confidence intervals, percentage calculations, Windows spawn equivalence, checkpoint recovery and headless plot export.
- An independent read-back checked all quick CSV counts, food balances, cumulative endpoints, means, medians, SDs, paired differences and percentage changes. All PNGs decoded and were visually inspected together. A second export reused all 87 checkpoints. The legacy nine-case smoke benchmark reproduced its non-timing results. The original CLI and a 15-frame dummy Pygame launch completed successfully.

## Research context

The first two sources motivate indirect communication and local reinforcement. The specific maps, movement rules, exact return paths and parameters are modeling choices in SwarmLab. Efron provides the statistical background for the resampling procedure. All numerical outcomes above come from SwarmLab.

- G. Theraulaz and E. Bonabeau (1999). [A Brief History of Stigmergy](https://pubmed.ncbi.nlm.nih.gov/10633572/). *Artificial Life*. Background on indirect coordination through the environment.
- J.-L. Deneubourg, S. Aron, S. Goss and J. M. Pasteels (1990). [The self-organizing exploratory pattern of the Argentine ant](https://link.springer.com/article/10.1007/BF01417909). *Journal of Insect Behavior*. Biological motivation for trail feedback.
- B. Efron (1979). [Bootstrap Methods: Another Look at the Jackknife](https://doi.org/10.1214/aos/1176344552). *The Annals of Statistics*. Background on resampling.
