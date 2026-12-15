# SwarmLab · Decentralized ant foraging

SwarmLab compares random walk, greedy pheromone and probabilistic pheromone search on the same grid. Each ant picks up one unit at a time and walks its recorded route backward to deliver it. The interactive Pygame viewer and the terminal commands use the same seeded engine.

See the [Phase 3 report](PHASE3.md) for rendering, performance measurements and manual checks. The [Phase 2 report](PHASE2.md) covers the model equations, stability constraints and preliminary experiments.

## Reproducible experiments · Phases 4 and 5

The [research report](RESEARCH_REPORT.md) describes the experimental design, preliminary quick-mode results, statistical caveats and commands. SwarmLab is a research-inspired grid model of decentralized foraging. Its scope excludes paper replication and classical traveling-salesperson ACO.

In CMD, use the existing Python 3.12 environment. These commands do not start a display.

```cmd
cd /d "D:\Projects\SwarmLab"
".venv\Scripts\python.exe" -m experiments --mode quick --workers 4
".venv\Scripts\python.exe" -m experiments --mode full --dry-run
".venv\Scripts\python.exe" -m experiments --help
```

To start the larger **full** evaluation explicitly, run

```cmd
".venv\Scripts\python.exe" -m experiments --mode full --workers 4
```

Quick mode runs 87 unique cases. Full mode runs 255, including 30 shared evaluation seeds and five separate sensitivity seeds. A four-worker full run is estimated at about 10 minutes of simulation on the measured machine, subject to CPU load. Inspect the workload with `--dry-run` first. The default is one worker.

Each mode writes into `results/quick/` or `results/full/`. The manifest records seeds, conditions, maps and a simulation source fingerprint. Completed cases are checkpointed separately. Repeat the same command to resume an interruption or regenerate tables and figures from existing checkpoints. Use a **new** `--output` directory to recompute timings or change the design. Run one writer per output directory. Generated data are ignored by Git.

For example, the following custom run changes the step budgets, seeds, strategies and sampling interval.

```cmd
".venv\Scripts\python.exe" -m experiments --output results\pilot --steps 2000 --aux-steps 1000 --seeds 301 302 --sweep-seeds 401 402 --strategies random probabilistic --interval 100 --no-interaction --workers 2
```

The CLI also accepts `--ants`, `--populations`, `--environments`, `--alphas`, `--evaporations` and `--diffusions`. The optional fixed 3 × 3 interaction grid is enabled by default. The `--simulate-only` option writes checkpoints and skips analysis until you rerun without that flag. The original nine-case `benchmark.py` remains available.

## Launch the interactive viewer

Open the project folder in VS Code. In a terminal with the existing virtual environment active, run

```powershell
python visualize.py
```

Without activation, use the environment's interpreter directly.

```powershell
Set-Location D:\Projects\SwarmLab
.\.venv\Scripts\python.exe visualize.py
.\.venv\Scripts\python.exe visualize.py --strategy greedy --ants 300 --seed 43 --speed 30 --paused
```

The viewer starts running probabilistic search with 100 ants, seed 42 and a target of 60 steps/s. The terminal default remains random walk. The map starts with no trails. On the default run, the first pickup is at step 276 and the first return deposit is at step 277. A completed run stops at 10,000 steps.

### Playback and view controls

| Shortcut | Action |
| --- | --- |
| Space | Pause or resume |
| N | Advance exactly one step and pause |
| R | Restart with the applied map, parameters and seed, paused at step zero |
| Minus / plus | Decrease or increase the target speed from 1 to 480 steps/s |
| H | Toggle the pheromone heatmap for trail strategies |
| A | Toggle ants |
| E | Pause and open Setup |

The sidebar buttons perform the same actions. The header shows achieved steps/s and render FPS. The sidebar tracks the colony, food balance, average successful trip length and pheromone total and peak. A trip average of N/A means no ant has delivered food yet.

Searching ants are pale blue and returning ants are amber. Green food markers show remaining units, empty rings mark depleted sources, the nest is cyan and walls are gray. Hover a cell to inspect its coordinates, local pheromone value (P) and ant count or food quantity. The logarithmic heatmap uses one fixed scale. Concentrations at or above 5 share the brightest colour. A random walk has no pheromone field.

### Setup and map editing

Setup previews the **initial** map and food quantities for a new run. Ants and trails are hidden while editing. Speed and visibility are live controls. Strategy, population, alpha, evaporation, diffusion, deposit and all map edits require a reset.

| Shortcut or mouse action | Effect in Setup |
| --- | --- |
| 1 / 2 / 3 | Choose random, greedy or probabilistic search |
| Click minus or plus, or scroll over a value | Adjust an enabled setting. Hold Shift for smaller increments |
| O | Select Wall, then click or drag to paint obstacles |
| F | Select Food, adjust Food per cell, then click to place or update a source |
| X | Select Erase, then click or drag to remove walls or food |
| Right-click or right-drag | Erase with any tool |
| Enter | Apply the draft and reset to step zero, paused |
| Esc | Discard the draft and restore the previous run and playback state |

The editor protects the nest and prevents overlapping walls and food. Erase a conflicting object before replacing it. Draft edits cannot affect active return paths. After applying, press Space to run. Edits last for the current viewer session.

## Run headless on Windows

Open the SwarmLab folder in VS Code and select `.venv\Scripts\python.exe` as the Python interpreter. These PowerShell commands use the existing virtual environment directly.

```powershell
Set-Location D:\Projects\SwarmLab
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe main.py --ants 100 --steps 10000 --seed 42
```

The two simulation commands use the same settings. Compare strategies or run all nine smoke cases with the following commands.

```powershell
.\.venv\Scripts\python.exe main.py --strategy random --ants 100 --steps 10000 --seed 42
.\.venv\Scripts\python.exe main.py --strategy greedy --ants 100 --steps 10000 --seed 42
.\.venv\Scripts\python.exe main.py --strategy probabilistic --ants 100 --steps 10000 --seed 42
.\.venv\Scripts\python.exe -u benchmark.py
```

Use `python main.py --help` inside the activated environment to list the options. The colony needs at least one ant. Step counts and seeds are non-negative integers. These initial experimental values have not been optimized.

| CLI option | SimulationConfig field | Default | Meaning |
| --- | --- | ---: | --- |
| `--strategy` | `strategy` | random | random, greedy or probabilistic |
| `--deposit` | `pheromone_deposit` | 1.0 | Amount deposited per return move, at least zero |
| `--evaporation` | `evaporation_rate` | 0.01 | Fraction lost per step, from 0 to 1 |
| `--diffusion` | `diffusion_coefficient` | 0.1 | Fraction sent across each open cardinal edge, from 0 to 0.25 |
| `--max-pheromone` | `max_pheromone` | 100 | Per-cell cap, use `none` on the CLI or `None` in Python to disable |
| `--alpha` | `alpha` | 1.0 | Nonnegative sensitivity for probabilistic search |
| `--epsilon` | `epsilon` | 0.1 | Positive background for probabilistic search |
| `--exploration` | `exploration_probability` | 0.1 | Uniform exploration probability for greedy search, from 0 to 1 |

### Windows CMD workaround for pytest permission errors

If pytest reports `PermissionError` or `WinError 5` while creating temporary files or writing its cache, open **Command Prompt (CMD)** in the project root with the virtual environment active. The first command creates the parent folder if needed.

```cmd
if not exist .pytest_temp mkdir .pytest_temp
python -m pytest -q --basetemp=.pytest_temp\_%RANDOM% -p no:cacheprovider
```

CMD expands `%RANDOM%` to a number. This gives pytest a local temporary subfolder and reduces the chance of reusing a folder owned by another account. Pytest clears an existing base directory before use, so reserve `.pytest_temp` for disposable test files. The cache option disables pytest's cache for this run only. All tests still run.

## Configure the map

Coordinates are zero-based `(x, y)` pairs. The default 100 × 100 grid has a nest at `(50, 50)` and 100 units of food at each of `(25, 25)` and `(75, 75)`. Two vertical walls occupy `x = 40` for `y = 30…45` and `x = 60` for `y = 55…70`, including both endpoints.

For another map, pass a `SimulationConfig` to `Simulation`. When resizing the grid, supply coordinates and obstacles that fit inside it. Each run gets its own copy of the food stocks.

```python
from simulation.config import SimulationConfig
from simulation.engine import Simulation

config = SimulationConfig(
    strategy="probabilistic",
    width=12,
    height=8,
    nest=(6, 4),
    food_sources={(1, 1): 5, (10, 6): 8},
    obstacles=frozenset({(4, 3), (4, 4), (4, 5)}),
    num_ants=12,
    steps=500,
    seed=42,
)
simulation = Simulation(config)
simulation.step()  # Advance the colony once.
metrics = simulation.run()  # Finish the remaining 499 steps.
print(metrics.food_delivered)
```

## How one step works

One simulation step gives every ant one turn in increasing ID order. Step 1 is the first opportunity to move. All ants start together at the nest.

1. A **searching** ant asks the grid for its legal neighbours. The grid checks the eight surrounding cells, dropping obstacles and out-of-bounds cells. A diagonal requires both adjacent side cells to be open. For example, moving northeast requires clear cells to the north and east. Other ants never block movement.
2. With **k** legal moves, random walk gives each move probability **1/k**. Greedy search usually selects the highest local trail, breaking ties randomly. Probabilistic search gives stronger trails higher probability when alpha is positive. All three use the simulation's seeded NumPy generator. An isolated ant waits.
3. The ant records its move. Its path is a list from the nest to its current position, including repeated cells. An empty-handed visit to the nest starts a fresh path.
4. On reaching food, the ant immediately removes one available unit and switches to **returning**. Empty sources remain walkable. If several ants reach the last unit together, the lowest ID among those searching ants gets it.
5. An ant that started its turn **returning** queues a deposit at its departure cell when trails are enabled. It removes the last cell from its path, reversing one move, including loops. Upon reaching the nest, it delivers its unit, records the trip length and resumes searching on its next turn.
6. After all turns, apply queued deposits, diffuse, evaporate, clamp and measure the field. Searchers see the updated field on the next step. Random walk skips this entire field update.

For example, a route from the nest to A to B to food takes three moves out. Returning through B and A takes three more, for a completed length of six moves.

## Reading the measurements

- **Food delivered** counts units deposited at the nest. Each successful round trip brings exactly one unit, so the two counts agree. At every step, initial stock equals food remaining at sources plus food in transit plus food delivered.
- **First discovery** is the first successful pickup anywhere in the colony. **First delivery** is the first deposit by any ant. These events can involve different ants. Both use step numbers.
- **Average completed round-trip length** divides the total moves in successful trips by the number of deliveries. Every move costs one, including diagonals. Waiting costs zero. Earlier unsuccessful excursions still count toward an ant's lifetime distance. Trips in progress are excluded from the average.
- **N/A** means the event has yet to occur or there are no completed trips to average.
- **Steps per second** measures full colony steps divided by time spent updating the simulation. It excludes setup and printing. It varies with hardware and system load.

- **Total and maximum pheromone** describe the sum and largest cell value after the current step. Both are zero for random walk.

### Historical Phase 1 default run

With Python 3.12.10, NumPy 2.5.5, 100 ants, 10,000 steps and seed 42, the default and explicit commands produced the same non-timing output.

| Measurement | Observed value |
| --- | ---: |
| Food delivered | 38 |
| Food in transit | 24 |
| Food remaining | 138 |
| First discovery | Step 276 |
| First delivery | Step 546 |
| Completed round trips | 38 |
| Average completed length | 4,143.58 moves |
| Default run throughput | 1,109.12 steps/s |
| Explicit repeat throughput | 1,080.75 steps/s |

The food balance is 38 + 24 + 138 = 200. This is one seeded scenario. Repeating it checks reproducibility. Estimating typical performance would require multiple independent seeds.

## File guide

| File | Responsibility |
| --- | --- |
| `experiments/__main__.py` | Parses the experiment plan and starts Windows-safe workers and analysis. |
| `experiments/design.py` | Defines maps, balanced seed blocks, factor levels and reusable controls. |
| `experiments/runner.py` | Runs headless simulations, samples deliveries, checks food and resumes checkpoints. |
| `experiments/analysis.py` | Exports run data, summary statistics and paired comparisons. |
| `experiments/plots.py` | Generates high-resolution PNGs with Matplotlib's noninteractive backend. |
| `tests/test_experiments.py` | Verifies experiment integrity, statistics, multiprocessing and exported files. |
| `RESEARCH_REPORT.md` | Documents the protocol, preliminary findings and limitations. |
| `visualize.py` | Launches the resizable desktop viewer. |
| `visualization/session.py` | Manages playback, speed, draft settings and safe map resets. |
| `visualization/app.py` | Routes input, schedules steps and measures display rates. |
| `visualization/board.py` | Renders the real field, map, ant sprites and food labels. |
| `visualization/view.py` | Lays out the sidebar, controls, legend and cell information. |
| `tests/test_visualization.py` | Checks playback, edits, headless rendering and seeded replay. |
| `PHASE3.md` | Explains the viewer architecture and verification results. |
| `main.py` | Reads command-line options, runs the colony and prints the measurements. |
| `benchmark.py` | Runs each strategy and seed in sequence, verifies food balance and prints CSV rows. |
| `simulation/__init__.py` | Marks the simulation folder as a Python package. |
| `simulation/config.py` | Defines coordinates, default map, run settings and numeric limits. |
| `simulation/environment.py` | Checks map validity, remembers legal moves for visited cells and manages food stocks. |
| `simulation/pheromone.py` | Stores the field, samples neighbours, deposits, diffuses, evaporates and resets concentrations. |
| `simulation/ant.py` | Stores each ant's ID, state, path and distances. The end of its path gives its position. Returning means it carries one unit. |
| `simulation/engine.py` | Builds the selected strategy, coordinates turns and applies queued deposits after movement. |
| `simulation/metrics.py` | Records food, event times, lengths, throughput and current field statistics. |
| `algorithms/__init__.py` | Marks the strategy folder as a Python package. |
| `algorithms/base.py` | Describes the method every search strategy supplies. |
| `algorithms/random_walk.py` | Chooses uniformly from the legal destinations. |
| `algorithms/pheromone.py` | Implements greedy and probabilistic local choices and stable weight normalization. |
| `tests/__init__.py` | Makes the tests a package so both pytest launch methods can import the project. |
| `tests/test_environment.py` | Checks map validation, boundaries, diagonal rules and independent food stocks. |
| `tests/test_engine.py` | Checks movement, pickup and delivery, state changes, trip lengths, conservation, seeded replay, isolated cells and CLI output. |
| `tests/test_pheromone_field.py` | Checks the diffusion stencil, mass conservation, walls, bounds, reset and input validation. |
| `tests/test_pheromone_strategies.py` | Checks probabilities, field timing, replays, food conservation, strategy injection and CLI controls. |
| `requirements.txt` | Preserves the existing pinned environment. The engine uses NumPy at runtime and pytest for tests. |
| `.gitignore` | Keeps the virtual environment, caches, build files and generated output directories out of Git. |
| `README.md` | Explains setup, usage, measurements and assumptions. |
| `PHASE2.md` | Explains the model, its limitations and the three-seed benchmark. |

## Design decisions and limitations

- The engine supplies each search strategy with an ant, a nonempty tuple of legal moves and the run's random generator. A strategy implements `choose_move(ant, neighbours, rng)` and returns a destination. The engine checks that choice and handles food and returns. No display code is required.
- Fixed neighbour order, fixed ant order and one seeded generator make a run repeatable with the same code, settings and NumPy version. Fixed update order gives earlier ants priority in a tie.
- Walls stay fixed during a run. This lets the grid reuse legal moves and ensures every return step remains valid. Isolated or unreachable food can remain forever. The simulation runs to the configured step count even if all sources are empty.
- Only the two pheromone strategies communicate indirectly via trails. No strategy receives a global route to food. An explicitly supplied strategy object overrides the configuration's strategy name. Use a fresh field for each independent run. In a trail simulation, `simulation.pheromones.reset()` clears only the concentrations. Field metrics refresh at the next step.
- Search paths can grow long, and storing them uses memory proportional to their length. A run can end with ants still carrying food. Short runs can favour shorter completed trips in the reported average.
