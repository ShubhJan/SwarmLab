# SwarmLab Phase 3 · Interactive Pygame viewer

## Launch

Run `python visualize.py` from the project folder with the existing virtual environment active. The viewer opens a resizable window and starts probabilistic search with 100 ants, seed 42 and 60 requested steps per second. This default makes trail formation observable. The original terminal program still defaults to random walk.

```powershell
Set-Location D:\Projects\SwarmLab
.\.venv\Scripts\python.exe visualize.py
.\.venv\Scripts\python.exe visualize.py --strategy greedy --ants 250 --speed 30 --seed 43 --paused
.\.venv\Scripts\python.exe visualize.py --help
```

## Architecture and files

| File | Role |
| --- | --- |
| `visualize.py` | Parses viewer arguments, creates the window and closes Pygame on exit. A bounded frame count enables repeatable smoke checks. |
| `visualization/__init__.py` | Defines the viewer package. |
| `visualization/session.py` | Owns a Phase 2 Simulation, the playback clock, visibility flags and the separate setup draft. It has no Pygame dependency. |
| `visualization/app.py` | Maps keyboard and mouse events to actions, translates scaled window coordinates, presents frames and measures wall-clock rates. |
| `visualization/view.py` | Draws the responsive panels, status, shortcut labels, colour legend and inspector. Hit testing uses the rectangles drawn on screen. |
| `visualization/board.py` | Projects grid coordinates, maps concentrations to RGB and draws walls, ants, nest and labelled sources. |
| `tests/test_visualization.py` | Exercises scheduling, map edits, control boundaries, SDL events, pixel data, scaled input and replay. |
| `README.md` | Adds launch instructions, live controls and setup instructions. |
| `PHASE3.md` | Records design decisions, verification, performance and limitations. |

The engine, strategies, dependencies, headless CLI and benchmark are unchanged. Importing the two headless entry points leaves Pygame unloaded. NumPy and Pygame provide the required array and surface operations. No extra interpolation or SciPy filtering is needed.

### Independent simulation clock

Each frame adds elapsed milliseconds multiplied by the target steps/s to an integer accumulator. Each 1,000 units pays for one call to `Simulation.step()`. A frame can have zero, one or several updates. The renderer reads state without consuming random numbers. All movement, food, path history, deposition, diffusion and evaporation remain inside the existing engine.

The event loop targets 60 frames/s. It yields to input and drawing after about 10 ms of simulation work, checking between whole steps. It retains at most 250 ms of pending work when that budget runs out. The achieved rate can fall below the target under load. No ant turn is skipped to catch up. A pause accumulates no new work. Reset replaces the simulation, and single step clears fractional credit. A run pauses at the configured step limit.

Header rates use actual elapsed time over approximately half-second windows. The step rate measures automatic playback including rendering and waiting. The headless CLI's engine throughput times simulation work only. The two measures answer different questions.

### Live controls and safe editing

Space toggles playback, N pauses after a single step, R resets the applied configuration, and minus/plus change speed. A and H toggle ants and heatmap. These display switches leave the engine state alone. Random walk has no field, so its heatmap switch is disabled.

E pauses the simulation and opens an editable copy of the initial configuration. Select a strategy with 1, 2 or 3. Adjust enabled rows by clicking minus or plus or using the wheel. Shift reduces the increment tenfold. The viewer supports 1–1,000 ants, alpha 0–10, evaporation 0–1, diffusion 0–0.25, deposits 0–100 and 1–999 units per placed food source. Only probabilistic search uses alpha. The random strategy disables all trail settings.

Select O to paint walls, F to set food or X to erase. Right-drag erases with any tool. Food clicks set the chosen initial quantity, including at existing sources. The setup map shows one-cell footprints for precise editing. Placement rejects out-of-bounds cells, the nest and conflicting objects. Erasing food or a wall first allows replacing it with the other type. The editor permits isolated regions just as the engine does.

Esc discards the draft and returns to the exact previous simulation. Enter builds a fresh simulation before replacing the old one. It starts paused at step zero with a new seeded generator, fresh food stocks, empty paths beyond the nest, rebuilt movement rules and fresh field masks. An obstacle can never invalidate the path of a returning ant in the active run.

## Rendering actual data

- The board preserves cell aspect ratio. The sidebar scales independently. Below 916 × 680, the complete layout is scaled down with matching pointer coordinates.
- Field samples are read from `sim.pheromones.values[y, x]`. For a concentration $c$, the normalized colour index is $\log(1+30\min(5,\max(0,c)))/\log(151)$. A fixed logarithmic scale makes weaker signals visible while allowing old trails to fade. Values above 5 saturate **only on screen**. The hover readout and statistics use unscaled values.
- NumPy computes all colour indices together, then a 256-colour palette supplies RGB triples. Swapping the spatial axes matches Pygame's X-first array convention. One `surfarray.blit_array` and a nearest-neighbour scale fill the board. There is no synthetic trail, smoothing across walls or per-cell Python heatmap loop.
- A cached transparent surface contains the grid and obstacles. Cached, oriented ant sprites are submitted together. Searchers are pale blue and carriers amber. Returning ant orientation follows the next recorded waypoint. The cyan hexagon identifies the nest and green markers carry stock labels. Depleted sources become gray rings.
- The sidebar computes in-transit food from the number of carriers, remaining food from the source stocks and the completed-trip average from the engine metrics. N/A appears until the first delivery. The display distinguishes the target playback speed from achieved steps/s and render FPS.

## Automated verification

Environment used for the checks was Windows, Python 3.12.10, NumPy 2.5.5, Pygame 2.6.1, SDL 2.28.4 and pytest 9.2.0.

| Check | Observed result |
| --- | --- |
| Original suite before edits, warnings enabled | 84 passed, 0 warnings |
| Original suite with warnings as errors | 84 passed |
| Full suite with `-W error` | 103 passed in 5.51 s |
| Full suite via standalone pytest with `-W always` | 103 passed in 5.27 s, 0 warnings |
| Headless baseline with 100 ants, 10,000 steps, seed 42 | 38 delivered, 24 in transit, 138 remaining, first delivery at 546, mean 4,143.58 moves |
| Existing nine-case benchmark | All non-timing results matched Phase 2 for seeds 42, 43 and 44. Mean deliveries were 38.67 random, 2.00 greedy and 57.67 probabilistic. |
| Equal-step replay | All three strategies matched the engine after 120 steps at two different render cadences |

**Warning investigation.** The single warning from independent verification did not recur. The original suite was checked via both launchers, with warnings forced on, with warnings promoted to errors and with pytest's cache provider disabled. Pygame also imported cleanly with warnings enabled. No warning filter was added to the project. The original warning category and message are unavailable, so its cause remains unknown.

The 19 new cases exercise the dummy video driver, event loop, pause and resume, end-of-run behaviour, speed limits, draft cancellation, wall placement on an existing route, parameter ranges, map conflicts, wheel controls and resize mapping. A pixel test checks a known field value at a non-symmetric coordinate with heat visibility on and off. The replay test renders 200 frames of 10 ms and 20 frames alternating 75 and 125 ms, toggling layers during both. Ants, complete paths, food stocks, non-timing metrics, generator state and field arrays match the headless run exactly.

```powershell
.\.venv\Scripts\python.exe -m pytest -q -W error
.\.venv\Scripts\pytest.exe -q -W always
.\.venv\Scripts\python.exe -m pytest -q tests/test_visualization.py
.\.venv\Scripts\python.exe main.py --strategy random --ants 100 --steps 10000 --seed 42
.\.venv\Scripts\python.exe -u benchmark.py
```

## Measured performance and visual inspection

The following are short runs at 1,179 × 865 with probabilistic search, seed 42, a target of 60 steps/s and both layers visible. The rate includes frame pacing. It does not measure maximum throughput.

| Display driver | Ants | Starting step | Frames | Elapsed seconds | FPS | Steps/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Windows | 500 | 0 | 360 | 5.979 | 60.21 | 59.88 |
| SDL dummy | 100 | 3,000 | 240 | 4.021 | 59.69 | 59.69 |
| SDL dummy | 500 | 3,000 | 240 | 4.012 | 59.83 | 59.83 |

The native Windows run opened a display, presented frames, advanced 358 steps and exited normally. The two off-screen runs started with field totals of about 1,053 and 1,608 respectively. Their 3,000 warm-up steps were outside the timed interval. Dummy measurements exclude real desktop presentation costs. System load, window size, population and playback speed affect these rates.

I inspected captured Pygame surfaces showing the running and setup layouts, active trails, depleted sources, ant colours, legend and sidebar. Automated tests cover pointer transforms down to 640 × 480. The Windows smoke test was automated. Live motion quality, monitor scaling and physical input still need human review.

Run the native check from a shell without an SDL driver override.

```powershell
.\.venv\Scripts\python.exe visualize.py --ants 500 --speed 60 --frames 360
```

For a short off-screen launch, set the driver for the Python process only.

```powershell
.\.venv\Scripts\python.exe -c "import os, runpy; os.environ['SDL_VIDEODRIVER']='dummy'; runpy.run_path('visualize.py',run_name='__main__')" --frames 30
```

To repeat the warmed-up measurements, run this from the project root. The script also saves screenshots in the ignored outputs folder.

```powershell
@'
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"
from pathlib import Path
import pygame as pg
from simulation.config import SimulationConfig
from visualization.app import App
from visualization.session import Session

pg.display.init()
pg.font.init()
screen = pg.display.set_mode((1179, 865), pg.RESIZABLE)
Path("outputs").mkdir(exist_ok=True)
for count in (100, 500):
    session = Session(SimulationConfig(strategy="probabilistic", num_ants=count))
    session.advance(50000)
    print(count, "ants, initial step", session.sim.metrics.steps_completed,
          "initial field total", session.sim.metrics.total_pheromone)
    app = App(screen, session)
    app.run(frames=240)
    pg.image.save(screen, f"outputs/colony-{count}.png")
    app.activate("setup")
    pg.image.save(screen, "outputs/setup.png")
pg.quit()
'@ | .\.venv\Scripts\python.exe -
```

## Limitations

- Each cell can hold several ants. Sprites can overlap. Hover and colony counts provide additional information. Nearby sources can hide overlapping quantity labels. With more than 50 sources, individual stock is available on hover.
- Scaling a very small window reduces text and cell legibility. Very high population and speed combinations may fall short of the requested playback speed.
- The viewer does not save maps or change the active run's model parameters in place. Resetting restores the configured stock and seed. Cancelling Setup preserves the live run.
- Greedy search can still stagnate around tiny signals, even when those signals are below the display's colour resolution. The Phase 2 movement rules are unchanged.

## Manual verification checklist

- [ ] Launch on the intended monitor and check text, key badges and colours at the desktop's DPI setting.
- [ ] Resize, maximize and restore while running. Check that the pointer selects the expected cell at corners and edges.
- [ ] Pause, single-step and resume using both buttons and keys. Confirm the step indicator and food balance.
- [ ] From the default run, watch the heatmap appear after food discovery. Toggle ants and heat independently.
- [ ] In Setup, click and drag walls, erase them, change food quantities and try to overwrite the nest. Verify the feedback.
- [ ] Cancel a draft with active carriers. Reopen Setup, switch strategy, apply and check for a paused fresh run.
- [ ] Check wheel sensitivity, Shift adjustments, responsiveness with 500 ants and behaviour at the final step.
