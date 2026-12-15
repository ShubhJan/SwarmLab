"""Run the nine Phase 2 smoke cases sequentially and print CSV to stdout."""

import csv
import sys

from simulation.config import STRATEGIES, SimulationConfig
from simulation.engine import Simulation


def main() -> None:
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow([
        "strategy", "seed", "delivered", "average_moves", "first_delivery_step",
        "steps_per_second", "in_transit", "remaining", "total_pheromone",
        "max_pheromone", "occupied_cells", "path_revisit_percent",
    ])
    for seed in (42, 43, 44):
        for strategy in STRATEGIES:
            config = SimulationConfig(strategy=strategy, seed=seed, num_ants=100, steps=10_000)
            sim = Simulation(config)
            metrics = sim.run()
            carried = sum(ant.carrying_food for ant in sim.ants)
            remaining = sum(sim.environment.food.values())
            if metrics.food_delivered + carried + remaining != sum(config.food_sources.values()):
                raise RuntimeError(f"Food balance failed for {strategy}, seed {seed}")

            # Snapshot diagnostics after timing. A repeated cell is counted per ant.
            occupied = len({ant.position for ant in sim.ants})
            entries = sum(len(ant.path) for ant in sim.ants)
            distinct = sum(len(set(ant.path)) for ant in sim.ants)
            average = metrics.average_round_trip_length
            writer.writerow([
                strategy, seed, metrics.food_delivered,
                f"{average:.2f}" if average is not None else "N/A",
                metrics.first_delivery_step or "N/A", f"{metrics.steps_per_second:.2f}",
                carried, remaining, f"{metrics.total_pheromone:.6g}",
                f"{metrics.max_pheromone:.6g}", occupied, f"{100 * (1 - distinct / entries):.2f}",
            ])


if __name__ == "__main__":
    main()
