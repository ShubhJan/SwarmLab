# Decentralized food trails · Phase 2

## What ants learn from a trail

An ant can change another ant's behaviour without meeting it. The first ant leaves a chemical trace in the environment and a later ant responds to that trace. This indirect coordination is called **stigmergy**.

Here a trace means that a carrier passed through a cell recently. It contains no direction, distance or guarantee of remaining food. Repeated passages add more pheromone (**reinforcement**). Each step removes a fraction of the signal (**evaporation**) and shares some with nearby open cells (**diffusion**). Diffusion broadens a trail and can blur the distinction between two paths.

## One colony step

1. Increment the step number. Visit ants in ascending ID order. The field is unchanged throughout these turns.
2. An ant starting in SEARCHING sees the same legal destinations as in Phase 1. It can move in eight directions, subject to walls, bounds and the diagonal corner rule. If isolated, it waits. After a move it takes one available unit immediately. Finite stock and ID order resolve competing pickups. A successful ant starts returning on its **next** turn.
3. An ant starting in RETURNING queues one deposit on the cell it leaves. It reverses one recorded move, including any loops, and delivers upon arrival at the nest. This convention marks the food source and all intervening departure cells. There is no deposit for the final arrival at the nest or for an empty source visit. A carrier still marks its valid return if it picked up the last unit.
4. Once all ants have moved, add the deposits and enforce the cap. Diffuse once, evaporate once, then clamp and measure total and maximum concentration. Searchers see this result next step. Random walk allocates no field and skips these operations.

No searcher reads a distant food location or a route computed for the colony. Food updates remain sequential, while field updates are simultaneous.

## Movement probabilities

For $k$ legal moves and local concentrations $c_1,\ldots,c_k$, the three strategies work as follows.

- **Random walk** draws one uniform integer, giving probability $1/k$ to each move.
- **Greedy** explores uniformly with probability $q$. Otherwise it samples uniformly among the $m$ neighbours tied for the largest value. Each maximum therefore has probability $q/k + (1-q)/m$. Each other cell receives $q/k$.
- **Probabilistic** uses the following normalized weights.

$$
w_i=(c_i+\epsilon)^\alpha,\qquad p_i=\frac{w_i}{\sum_j w_j}.
$$

The positive background $\epsilon$ allows exploration on weak trails. With $\alpha=0$ all moves are equally likely. For example, levels 0, 1 and 2 with $\epsilon=1$ and $\alpha=2$ give weights 1, 4 and 9 and probabilities 1/14, 4/14 and 9/14.

The implementation divides every base by the largest base before exponentiation. This common scale cancels in normalization. At least one scaled weight is 1 and none can overflow. If adding epsilon could exceed the floating-point range, both terms are scaled first. For fractional powers, log differences avoid losing a tiny ratio before taking its root. Invalid local levels or unusable totals fall back to uniform probabilities. Invalid simulation parameters are rejected at setup.

A NumPy generator draws a uniform number in $[0,1)$ and the first cumulative probability above it selects the move. When all levels are equal, both trail strategies use the baseline's integer draw. This also applies to probabilistic search with zero sensitivity. The all-zero field therefore produces the same initial walk for a given seed.

## Field equation and stability

The float64 NumPy array uses `values[y, x]` for grid cell `(x, y)`. Let $P_i$ be the concentration at the start of the turn, $n_i$ the number of carriers leaving the cell, $b$ the deposit per carrier, and $M$ the cap. Write $N_i$ for the open north, south, east and west neighbours and $d_i$ for their count. With diffusion coefficient $D$ and evaporation fraction $r$, the update for an open cell is

$$
A_i = \min(M, P_i+b n_i)
$$

$$
B_i = (1-Dd_i)A_i + D\sum_{j\in N_i}A_j
$$

$$
P_i^{\mathrm{next}} = \operatorname{clip}((1-r)B_i,0,M).
$$

Disabling the cap removes the upper bound. Each open edge transfers a fraction $D$ in **both directions**. For instance, at $D=0.1$ a pulse of 10 in an interior cell leaves 6 there and sends 1 to each of four neighbours before evaporation. A corner with two open neighbours retains 8. This is a four-neighbour discretization of diffusion on a grid with unit spacing and unit time step. Ant movement still uses eight directions.

**Why it is stable.** Each cell has at most four open edges. For $0\le D\le 1/4$, the retained coefficient is nonnegative and all coefficients sum to 1. Diffusion is a weighted average, so it cannot create a new maximum or make a nonnegative field negative. At the upper limit an interior cell may retain nothing and alternating patterns may oscillate. Evaporation with $0\le r\le1$ cannot increase a concentration. The configuration rejects values outside these bounds.

**Why mass stays inside the domain.** Each open edge contributes equal and opposite net transfers to its endpoints. With no deposits, evaporation or clipping, total concentration stays constant up to floating-point rounding. Horizontal and vertical slices pair adjacent cells only. Boolean masks remove edges touching obstacles. No array index connects opposite borders. A separate destination array prevents partial updates from influencing the same diffusion step.

## Reproduce the experiments

From PowerShell in `D:\Projects\SwarmLab`, using the existing Python 3.12.10 environment with NumPy 2.5.5 and pytest 9.2.0, run

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -u benchmark.py
```

The benchmark prints CSV to the terminal. It starts a fresh simulation for each strategy and seed, checks the food balance and computes snapshot diagnostics after timing. All nine cases use the Phase 1 map with 200 initial units, 100 ants and 10,000 steps. Seeds are 42, 43 and 44. The two field strategies use $b=1$, $r=0.01$, $D=0.1$ and $M=100$. Greedy uses $q=0.1$. Probabilistic uses $\alpha=1$ and $\epsilon=0.1$. These are experimental starting values. The cap of 100 was chosen for this implementation.

## Verification

All 84 tests passed, including the original 37 Phase 1 cases. The new tests cover field physics, boundary conditions, numerical extremes, local sampling, delayed deposition, depletion, deterministic replay, food conservation and CLI options. Running the complete nine-case benchmark a second time reproduced every reported value except throughput. The table shows the first run. Random walk with seed 42 also reproduced the historical Phase 1 delivery count, first delivery and average length.

## Observed results

First delivery is a one-based colony step. Average length counts moves in completed trips, including both legs. Throughput measures full colony steps per second inside the engine, including field updates, and varies with machine load.

| Strategy | Seed | Delivered | Average moves | First delivery | Steps/s | In transit | Remaining |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 42 | 38 | 4143.58 | 546 | 3482.61 | 24 | 138 |
| greedy | 42 | 1 | 540.00 | 546 | 1436.04 | 0 | 199 |
| probabilistic | 42 | 48 | 4401.71 | 546 | 1213.03 | 24 | 128 |
| random | 43 | 33 | 4497.58 | 640 | 3268.92 | 24 | 143 |
| greedy | 43 | 2 | 698.00 | 640 | 1432.12 | 0 | 198 |
| probabilistic | 43 | 45 | 2945.73 | 640 | 1264.87 | 39 | 116 |
| random | 44 | 45 | 4364.44 | 959 | 3414.37 | 35 | 120 |
| greedy | 44 | 3 | 950.00 | 933 | 1095.07 | 0 | 197 |
| probabilistic | 44 | 80 | 3536.28 | 945 | 481.78 | 20 | 100 |

Across these three seeds, mean deliveries were **38.67 random**, **2.00 greedy** and **57.67 probabilistic**. Probabilistic delivered more in all three comparisons. Its seed 42 average completed trip was longer than random walk's, so more deliveries did not always coincide with shorter routes. Three seeds on one map provide little evidence about performance on other maps or parameter sets. Each run balanced all 200 food units.

### Why greedy search stalled

The following measurements are final snapshots. Occupied cells count distinct ant positions. The revisit percentage counts repeated entries within each ant's **currently stored** path, divided by the total number of path entries. Reversed portions and earlier completed trips have already been removed.

| Strategy | Seed | Total pheromone | Peak | Occupied cells | Repeated entries (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| random | 42 | 0 | 0 | 100 | 68.65 |
| greedy | 42 | 5.02311e-40 | 7.06037e-44 | 8 | 96.36 |
| probabilistic | 42 | 2122.92 | 2.90105 | 94 | 69.38 |
| random | 43 | 0 | 0 | 99 | 68.11 |
| greedy | 43 | 7.13746e-39 | 7.96061e-43 | 7 | 96.79 |
| probabilistic | 43 | 3837.14 | 4.33278 | 98 | 69.39 |
| random | 44 | 0 | 0 | 100 | 68.37 |
| greedy | 44 | 1.22983e-37 | 1.49743e-41 | 5 | 95.63 |
| probabilistic | 44 | 1976.91 | 3.78794 | 97 | 69.82 |

With seed 42, greedy search occupied 97 cells at step 275, before the first discovery. By step 546 the colony occupied 10 cells. At step 10,000, 47 ants occupied (0, 38) and 36 occupied (0, 37). The strongest remaining concentration was only $7.06\times10^{-44}$. In 72 of the 100 current paths, the last position matched the position two moves earlier. A separate control with deposits set to zero restored the baseline's 38 deliveries for this seed.

Greedy search ranks even extremely small differences. Evaporation alone preserves the ranking when it multiplies nearby levels by the same factor. An ant cannot stay on the peak, so moving to a nearby cell and immediately returning is common. The measurements support stagnation around fading gradients. Repeated path entries can also reinforce loops on return. The short greedy averages reflect just one to three completed trips per run and exclude thousands of unfinished search moves.

To reproduce the control and inspect the final positions, run

```powershell
.\.venv\Scripts\python.exe main.py --strategy greedy --seed 42 --deposit 0
@'
from collections import Counter
from simulation.config import SimulationConfig
from simulation.engine import Simulation

sim = Simulation(SimulationConfig(strategy="greedy", seed=42))
for step in range(1, 10001):
    sim.step()
    if step in (275, 546, 10000):
        positions = Counter(a.position for a in sim.ants)
        reversals = sum(len(a.path) >= 3 and a.path[-1] == a.path[-3] for a in sim.ants)
        print(step, len(positions), positions.most_common(2), reversals, sim.metrics.max_pheromone)
'@ | .\.venv\Scripts\python.exe -
```

### Limitations and further checks

- A single scalar trail cannot indicate which direction leads to the source. A depleted source can continue attracting ants while its old signal fades.
- Each return can reinforce loops. Exact path retracing also uses memory proportional to the length of the current excursion.
- ID order favours earlier ants competing for the same final food unit. Equal seeds align initial movements, but strategies consume random numbers differently once trails appear.
- Further experiments could test more maps and seeds, different exploration rates and a minimum detectable signal. A detection threshold would change the greedy rule and was left out of this benchmark.
