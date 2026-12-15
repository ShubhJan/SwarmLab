# SwarmLab interview preparation

Use the short version to introduce the project. For a technical discussion, pick one result, explain how you measured it, and name an observation that could change your interpretation. The [report](RESEARCH_REPORT.md) and [run table](assets/full/raw/runs.csv) contain the evidence.

## 30 seconds

I built a Python simulation to study when local information helps a colony find food. I kept movement and food handling fixed and changed how ants choose their next cell. On 30 held-out shared seeds, probabilistic search delivered 76.13 units on average, compared with 43.20 for random walk (76.2% improvement). Greedy search often stalled. I used path diagnostics, a live Pygame viewer and reproducible experiments to investigate why. The maze results showed how much that conclusion depends on the environment.

## Two minutes

As an M.Tech Mathematics and Computing student, I wanted to connect probability and numerical methods with a software system that lets me test a hypothesis. My question was whether a colony could improve food delivery using only local chemical signals.

I built a discrete grid simulation. Each ant searches among legal neighbours, collects one unit of food and walks its recorded route home. Carriers leave a trail. All searchers read the same field during a step. I update the field afterward with a vectorized diffusion and evaporation rule. I derived the diffusion limit by requiring each new concentration to be a weighted average of nonnegative values.

I compared uniform random movement, a greedy strategy with occasional exploration and a probability distribution based on local concentration. The same engine powers the Pygame dashboard and headless worker processes. Each case has a seed and an atomic checkpoint so I can reproduce outcomes and resume interrupted batches.

The full comparison used 100 ants and 10,000 steps per run. Probabilistic search won 29 of 30 matched pairs and tied one, with a mean difference of 32.93 units. Greedy colonies averaged 8.60 deliveries. By the final step, 100 greedy ants occupied about seven cells on average. Ranking tiny signals still creates strong preferences, so ants can oscillate around a local peak.

The full sign-test p-value is 3.73 × 10⁻⁹, excluding the tie. I would still be careful about generalizing: the full five-seed maze comparison has a paired bootstrap interval crossing zero. My next step would be testing additional layouts and resource budgets.

## Derive the model on a whiteboard

### 1. From scores to probabilities

A cell is a possible **action** only if the environment allows the move. With $k$ legal moves, symmetry gives probability $1/k$ to each. If $k=0$, the ant waits. There is no random draw.

For greedy search, imagine flipping a biased coin. With probability $q$ explore uniformly, otherwise choose uniformly among $m$ tied maxima. A particular maximum receives $q/k+(1-q)/m$. The probabilities add to $q+(1-q)=1$. With $q=0.1$, $k=8$ and one maximum, that neighbour gets 0.9125 even if it is stronger by a tiny amount.

For probabilistic search, assign a positive score $w_i=(c_i+\epsilon)^\alpha$. Dividing by their sum makes a probability distribution. For concentrations 0, 1, 2 and illustrative $\epsilon=1$, $\alpha=2$, scores are 1, 4, 9. A uniform draw in $[0,1)$ below $1/14$ chooses the first cell, below $5/14$ after that chooses the second, otherwise the third.

Dividing all bases by the largest base cancels the common factor in normalization. One scaled weight remains 1 even if others underflow. The implementation handles overflow in the base sum, uses log differences for fractional powers and falls back to uniform choice for invalid data. The uniform special case uses the same integer draw as random walk, preserving seeded behaviour at alpha zero.

### 2. From local exchange to diffusion

Suppose every cell sends fraction $D$ of its deposited concentration $A_i$ to each open cardinal neighbour. With $d_i$ such neighbours it keeps $1-Dd_i$. It also receives $D A_j$ from each neighbour $j$.

$$
B_i = (1-Dd_i)A_i + D\sum_{j\in N_i} A_j,\qquad P'_i=(1-r)B_i.
$$

An interior cell needs $1-4D\ge0$, so $D\le0.25$. The coefficients sum to one. In matrix terms the masked undirected exchange gives a symmetric stochastic operator. Pairwise exchange conserves total mass before evaporation, absent clipping and new deposits. A corner retains more because it has fewer edges. At the stability limit an alternating pattern may oscillate. Two arrays prevent partially updated cells from influencing later ones.

### 3. From runs to evidence

Let $Y_s$ be units delivered in a run with seed $s$. For a paired comparison compute $\Delta_s=Y_{s,\mathrm{prob}}-Y_{s,\mathrm{random}}$. In the preliminary seed order 101–105 these are 40, 44, 30, 40, 30. Their sum is 184, giving a mean difference of 36.8. Relative improvement is $100(36.8/37.6)=97.87\%$. This is a ratio of means. For the full held-out comparison the corresponding calculation is 100(32.9333/43.2) = 76.23%. A zero baseline leaves the percentage undefined.

For each metric, sample SD uses $n-1$ in the denominator. The 95% mean interval is $\bar x\pm t_{0.975,n-1}s/\sqrt n$. The paired bootstrap draws $n$ whole differences with replacement, computes their mean, repeats 10,000 times and uses the 2.5th and 97.5th percentiles. The standardized paired effect $d_z=\bar\Delta/s_\Delta$ is undefined for zero SD. For a two-sided sign test with five non-tied pairs, the probability of all signs agreeing under equal chances is $2(1/2)^5=0.0625$.

## Algorithms and update order

```text
for each colony step
    start an empty deposit list
    visit ants by increasing ID
        if carrying
            queue the departure cell if a field exists
            pop the last cell of the stored path
            if home, deliver one unit and record the completed length
            continue to the next ant
        get the cached legal neighbours
        if isolated, wait
        otherwise choose a move using the selected strategy and seeded generator
        check legality, append the move, reset the route if back at the nest
        if stock is available, decrement it immediately and start returning
    if a field exists
        add queued deposits up to the cell cap
        diffuse across open edges into the second array
        evaporate, clamp and measure the resulting field
```

```text
plan distinct cases and record their study memberships
check that every map has a legal route to both sources
verify the manifest and load matching checkpoints
for each missing case in an independent worker
    construct a fresh simulation and generator
    step to each sampling boundary and verify food conservation
    return the end metrics, snapshot diagnostics and cumulative curve
parent writes each finished checkpoint atomically
group runs by condition, align strategies by seed and export tables and figures
```

## Architecture to explain from the code

| Decision | Where to look | Trade-off |
| --- | --- | --- |
| Engine owns food, movement validation and returns | [engine.py](simulation/engine.py), [ant.py](simulation/ant.py) | Fair comparisons across rules. Return behaviour is fixed. |
| Search uses a structural protocol | [base.py](algorithms/base.py), [pheromone.py](algorithms/pheromone.py) | Strategies share an interface. The engine still explicitly recognizes field-using classes. |
| Static, ordered neighbour cache | [environment.py](simulation/environment.py) | Fast repeated queries and reproducible RNG indexing. Changing walls requires rebuilding the grid. |
| Vectorized masked edges | [pheromone.py](simulation/pheromone.py) | Avoids Python cell loops. Each update still touches the whole grid. |
| Separate playback clock | [session.py](visualization/session.py), [app.py](visualization/app.py) | Frames may cover zero or multiple steps. Under load the viewer can fall behind the requested speed. |
| Spawned workers and parent-only writes | [runner.py](experiments/runner.py) | Independent cases parallelize. Startup, memory and file I/O impose costs. |
| Run-level statistics | [analysis.py](experiments/analysis.py) | Preserves seed pairing. Small samples cannot reveal rare outcomes reliably. |

## Complexity of the implementation

Let $A$ denote ants, $G=WH$ cells, $k\le8$ legal moves, $T$ steps, $L$ total current path entries and $V$ distinct visited cells. Hash lookups are expected constant time.

| Operation | Time | Space |
| --- | --- | --- |
| Neighbour lookup | Expected $O(1)$ on a hit. At most eight candidates on a miss. | $O(Vk)$ cached destinations |
| Search decision | Random $O(1)$, greedy and probabilistic $O(k)$, plus $O(k)$ engine legality check | $O(k)$ temporary scores or tied choices |
| Return movement | Amortized $O(1)$ per list pop | $O(L)$ across stored routes |
| Diffuse, evaporate, compute field metrics | $O(G)$ per step | $O(G)$ buffers, masks and NumPy temporaries |
| Random run | Amortized $O(TAk)$ | $O(A+L+Vk+B)$ with $B$ obstacle and source cells |
| Trail run | Amortized $O(T(Ak+G))$ | $O(A+L+G)$ for bounded $k$ |
| Final revisit diagnostic | Expected $O(L)$ | A temporary set for one path at a time, plus $O(A)$ occupancy |
| Paired bootstrap | $O(Rn)$ draws for $R=10{,}000$ and $n$ pairs, plus quantiles | $O(Rn)$ sampled differences |

Path clearing can take linear time in that path's length. Its cost amortizes over earlier appends. Worst-case $L$ grows as $O(A(T+1))$. Research sampling adds $O(A+F)$ per observation for $F$ sources and stores a curve per run. The parent also holds completed results and analysis tables. Each active worker needs its own simulation memory. A rendered heatmap adds $O(G)$ colour mapping and a blit proportional to displayed pixel count. Headless runs avoid that cost.

## 25 likely interview questions

1. **What was your hypothesis?** A weak bias toward recently successful paths might improve delivery while retaining enough exploration to escape poor trails. The primary outcome was food at the nest at a fixed horizon.
2. **Where is the intelligence decentralized?** Each decision uses local legal moves and local concentrations. The central loop schedules turns and physical updates. It supplies no planned route.
3. **What is stigmergy?** One ant modifies the environment and another responds to that trace later. A returning ant can influence a searcher without exchanging a direct message.
4. **How does this differ from classical TSP ACO?** Here agents search a spatial grid with finite food. They neither construct complete graph tours nor evaluate a global tour objective.
5. **Is a policy learned?** No. The choice rules have fixed parameters. The field evolves during each run, and there is no reward-driven parameter update.
6. **How do you prevent diagonal tunnelling?** Check the destination and both side cells. A northeast step needs the north and east cells clear.
7. **Why use eight moves and four diffusion directions?** The movement model allows diagonal travel. Cardinal exchange gives a simple conservative stencil with explicit wall masks. Both are model assumptions.
8. **How do you prevent negative food?** Each turn checks and decrements remaining stock immediately. Competing ants see the updated stock. Lower IDs have priority.
9. **Why delay trail updates?** All searchers should read one field snapshot. An earlier carrier cannot expose a new deposit to only the later searchers in that step.
10. **Why retrace exactly?** It gives every strategy the same feasible return mechanism without a shortest-path oracle. It also repeats detours and can reinforce loops.
11. **What happens when a source is depleted?** Its cell stays walkable. Existing carriers finish their trips. Old signals can still attract ants until they fade.
12. **Why can a tiny signal trap greedy ants?** Ranking ignores magnitude. Even when all signals are close to zero, the largest one wins most decisions. A neighbour may send the ant straight back.
13. **Why include epsilon?** It provides a background score and reduces the influence of weak gradients. With positive alpha and finite arithmetic, extreme weight ratios can still underflow.
14. **How would you test alpha zero?** Compare the complete ant paths and food stocks against random walk for the same seed. Only the probabilistic simulation maintains a field.
15. **How did you test diffusion?** A central pulse tests symmetry. A corner tests wrapping. A solid wall tests isolation. With evaporation and clipping disabled, total mass should remain constant within floating-point tolerance.
16. **What makes a replay deterministic?** Fixed seed, initial map, enumerated neighbour order, ID order, code and dependency versions. Compare at equal step counts and exclude wall-clock timing.
17. **How do you keep editing safe?** Edit a separate configuration. Applying creates a fresh simulation and rebuilds field masks. Cancelling preserves the old paths and RNG state.
18. **Why multiprocessing on Windows?** Independent simulations can run in separate interpreters. A guarded entry point and top-level worker function support spawn. Only the parent writes files.
19. **How does resume avoid double-counting?** The plan maps each unique case to its study memberships. The manifest checks the plan and simulation fingerprint. A completed case supplies one observation per applicable study.
20. **Why pair by seed?** It controls the initial random stream and enables a within-seed difference. After choices diverge, the strategies consume draws differently.
21. **Why not count each ant as a replicate?** Ants share resources and chemical signals. Treating them as independent would inflate sample size and understate uncertainty.
22. **Why did the preliminary bootstrap interval exclude zero while its sign test exceeded 0.05?** All five differences are positive, so resampling the observed differences cannot create a negative mean. The exact sign test has only 32 possible sign sequences and uses direction alone.
23. **Why is greedy's short trip average misleading?** Only completed trips enter the denominator. A strategy can complete a few short journeys and leave most searches unfinished. Check total delivery and censoring alongside duration.
24. **What result most challenged your interpretation?** Greedy delivered 89 units on maze seed 101 and only one on seed 102. Both ended on eight occupied cells. Final clustering cannot reconstruct earlier recruitment.
25. **What would you test next?** The held-out evaluation is complete. Freeze the current parameters and replicate across additional map layouts. Vary stock separately from ant count to identify saturation. At 500 ants the present stock caps delivery at 0.4 units per ant.

## Three résumé bullets

- Developed a decentralized multi-agent simulation comparing three stochastic foraging strategies on a 100 × 100 grid, implementing vectorized pheromone diffusion, evaporation and an interactive Pygame dashboard.
- Engineered a reproducible multiprocessing experiment pipeline spanning 255 simulations and 311.25 million ant turns, with resumable checkpoints and 116 passing automated tests.
- Measured 76.2% higher mean food delivery than random walk across 30 held-out paired seeds on the tested obstacle map (29 wins, one tie), using bootstrap intervals and exact sign tests.
