"""Independent simulation workers and atomic, run-level checkpoints."""

from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict
from hashlib import sha256
import json
import multiprocessing
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

from experiments.design import Case, MAPS, check_map
from simulation.engine import Simulation


def diagnostics(sim: Simulation) -> dict:
    entries = sum(len(a.path) for a in sim.ants)
    unique = sum(len(set(a.path)) for a in sim.ants)
    return {
        "occupied_cells": len({a.position for a in sim.ants}),
        "path_revisit_percent": 100 * (1 - unique / entries),
        "reversals": sum(len(a.path) >= 3 and a.path[-1] == a.path[-3] for a in sim.ants),
    }


def simulate(case: Case, interval: int) -> dict:
    if min(case.steps, interval) < 1:
        raise ValueError("Steps and sampling interval must be positive")
    config = case.config()
    sim = Simulation(config)
    initial = sum(config.food_sources.values())
    m = sim.metrics
    curve = [[0, 0]]
    while m.steps_completed < case.steps:
        stop = min(m.steps_completed + interval, case.steps)
        while m.steps_completed < stop:
            sim.step()
        remaining = sum(sim.environment.food.values())
        carried = sum(a.carrying_food for a in sim.ants)
        if m.food_delivered + remaining + carried != initial or min(sim.environment.food.values()) < 0:
            raise RuntimeError(f"Food balance failed for {case} at step {stop}")
        curve.append([stop, m.food_delivered])

    return dict(
        case_id=case.id, **asdict(case), initial_food=initial, delivered=m.food_delivered,
        remaining=remaining, in_transit=carried, per_1000_steps=m.food_delivered*1000/case.steps,
        per_ant=m.food_delivered/case.ants, first_discovery=m.first_discovery_step,
        first_delivery=m.first_delivery_step, completed_trips=m.completed_round_trips,
        average_trip=m.average_round_trip_length, total_trip_length=m.total_round_trip_length,
        discovery_success=int(m.first_discovery_step is not None),
        delivery_success=int(m.first_delivery_step is not None),
        exhausted=int(remaining == 0), total_pheromone=m.total_pheromone,
        max_pheromone=m.max_pheromone, steps_per_second=m.steps_per_second,
        engine_seconds=m.elapsed_seconds, **diagnostics(sim), curve=curve,
    )


def write_json(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, sort_keys=True, indent=2, allow_nan=False), encoding="utf8")
    temp.replace(path)


def manifest(plan, mode, interval):
    project = Path(__file__).resolve().parents[1]
    code = [p for name in ("simulation", "algorithms") for p in (project / name).glob("*.py")]
    code += [Path(__file__), Path(__file__).with_name("design.py")]
    digest = sha256()
    for path in sorted(code):
        digest.update(path.read_text(encoding="utf8").encode())
    return {
        "mode": mode, "interval": interval, "python": sys.version.split()[0],
        "numpy": np.__version__, "source_sha256": digest.hexdigest(),
        "maps": {name: [list(cell) for cell in sorted(cells)] for name, cells in MAPS.items()},
        "cases": {c.id: dict(**asdict(c), studies=sorted(tags)) for c, tags in plan.items()},
    }


def execute(plan, folder: Path, mode: str, interval: int, workers: int):
    if min(interval, workers) < 1:
        raise ValueError("Interval and worker count must be positive")
    for name in {case.environment for case in plan}:
        check_map(name)
    cache = folder / "checkpoints"
    cache.mkdir(parents=True, exist_ok=True)
    path = folder / "manifest.json"
    spec = manifest(plan, mode, interval)
    if path.exists() and json.loads(path.read_text(encoding="utf8")) != spec:
        raise ValueError("Plan or simulator changed. Select a fresh --output directory.")
    write_json(path, spec)
    results, todo = {}, []
    for case in plan:
        file = cache / f"{case.id}.json"
        if file.exists():
            row = json.loads(file.read_text(encoding="utf8"))
            if row["case_id"] != case.id or row["curve"][-1] != [case.steps, row["delivered"]]:
                raise ValueError(f"Inconsistent checkpoint {file}")
            results[case] = row
        else:
            todo.append(case)
    start = perf_counter()
    print(f"{len(results)} resumed, {len(todo)} pending, {workers} worker(s)", flush=True)

    def save(case, row):
        write_json(cache / f"{case.id}.json", row)
        results[case] = row
        print(f"[{len(results)}/{len(plan)}] {perf_counter()-start:.1f}s "
              f"{case.strategy} seed {case.seed} delivered {row['delivered']}", flush=True)

    if workers == 1:
        for case in todo:
            save(case, simulate(case, interval))
    elif todo:
        with ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn")) as pool:
            futures = {pool.submit(simulate, case, interval): case for case in todo}
            for task in as_completed(futures):
                save(futures[task], task.result())
    print(f"Simulation wall time {perf_counter()-start:.2f}s")
    return [dict(**results[c], studies="|".join(sorted(plan[c]))) for c in plan]
