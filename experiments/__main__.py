"""Run with python -m experiments. Spawned workers never execute main()."""

import argparse
from importlib.metadata import version
from multiprocessing import freeze_support
import os
from pathlib import Path

from experiments.design import ALPHAS, DIFFUSIONS, EVAPORATIONS, MAPS, POPULATIONS, design
from experiments.runner import execute, write_json
from simulation.config import STRATEGIES, SimulationConfig


def main():
    cli = argparse.ArgumentParser(description="Run or resume the SwarmLab research suite.")
    cli.add_argument("--mode", choices=["quick", "full"], default="quick")
    cli.add_argument("--output", type=Path, help="Run directory (default results/MODE)")
    cli.add_argument("--workers", type=int, default=1)
    cli.add_argument("--interval", type=int, default=250)
    cli.add_argument("--steps", type=int, default=10000)
    cli.add_argument("--aux-steps", type=int)
    cli.add_argument("--ants", type=int, default=100)
    cli.add_argument("--seeds", nargs="+", type=int)
    cli.add_argument("--sweep-seeds", nargs="+", type=int)
    cli.add_argument("--strategies", nargs="+", choices=STRATEGIES, default=STRATEGIES)
    cli.add_argument("--environments", nargs="+", choices=MAPS, default=tuple(MAPS))
    cli.add_argument("--populations", nargs="+", type=int, default=POPULATIONS)
    cli.add_argument("--alphas", nargs="+", type=float, default=ALPHAS)
    cli.add_argument("--evaporations", nargs="+", type=float, default=EVAPORATIONS)
    cli.add_argument("--diffusions", nargs="+", type=float, default=DIFFUSIONS)
    cli.add_argument("--no-interaction", dest="interaction", action="store_false")
    cli.add_argument("--dry-run", action="store_true", help="Print workload without running simulations")
    cli.add_argument("--simulate-only", action="store_true", help="Stop after writing checkpoints")
    args = vars(cli.parse_args())
    folder = args.pop("output") or Path("results") / args["mode"]
    workers, interval = args.pop("workers"), args.pop("interval")
    dry, only = args.pop("dry_run"), args.pop("simulate_only")
    try:
        plan = design(**args)
        turns = sum(c.ants * c.steps for c in plan)
        print(f"{len(plan)} unique cases, {turns:,} ant turns, output {folder}", flush=True)
        if dry:
            return
        rows = execute(plan, folder, args["mode"], interval, workers)
    except ValueError as exc:
        cli.error(str(exc))
    if not only:
        os.environ.setdefault("MPLCONFIGDIR", str((folder / ".matplotlib").resolve()))
        from experiments.analysis import export
        from experiments.plots import render
        cfg = SimulationConfig()
        write_json(folder / "settings.json", {
            "width": cfg.width, "height": cfg.height, "nest": cfg.nest,
            "food_sources": [[x, y, stock] for (x, y), stock in cfg.food_sources.items()],
            "deposit": cfg.pheromone_deposit, "cap": cfg.max_pheromone,
            "epsilon": cfg.epsilon, "exploration": cfg.exploration_probability,
            "analysis_versions": {p: version(p) for p in ("numpy", "scipy", "pandas", "matplotlib")},
        })
        frames = export(rows, folder)
        render(frames, folder)
        print(f"Exported results to {folder}")


if __name__ == "__main__":
    freeze_support()
    main()
