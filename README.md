# SwarmLab Phase 2

SwarmLab compares random walk, greedy pheromone and probabilistic pheromone search on the same grid. Each ant picks up one unit at a time and walks its recorded route backward to deliver it. The simulation runs in the terminal. Random walk remains the default.

See the [Phase 2 report](PHASE2.md) for the equations, stability constraints, update order, measured results and investigation of greedy stagnation.

## Run on Windows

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
