"""Command-line interface for the SwarmLab foraging strategies."""

import argparse

from simulation.config import STRATEGIES, SimulationConfig
from simulation.engine import Simulation


def concentration_cap(value: str) -> float | None:
    return None if value.lower() == "none" else float(value)


def main() -> None:
    defaults = SimulationConfig()
    parser = argparse.ArgumentParser(
        description="Run a SwarmLab foraging simulation.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--ants", type=int, default=defaults.num_ants, help="Colony size")
    parser.add_argument("--steps", type=int, default=defaults.steps, help="Colony steps")
    parser.add_argument("--seed", type=int, default=defaults.seed, help="NumPy random seed")
    parser.add_argument("--strategy", choices=STRATEGIES, default=defaults.strategy,
                        help="Search strategy")
    parser.add_argument("--deposit", type=float, default=defaults.pheromone_deposit,
                        help="Pheromone per return move")
    parser.add_argument("--evaporation", type=float, default=defaults.evaporation_rate,
                        help="Fraction lost per step [0, 1]")
    parser.add_argument("--diffusion", type=float, default=defaults.diffusion_coefficient,
                        help="Fraction exchanged per open edge [0, 0.25]")
    parser.add_argument("--max-pheromone", type=concentration_cap, default=defaults.max_pheromone,
                        help="Concentration cap per cell, or 'none' to disable")
    parser.add_argument("--alpha", type=float, default=defaults.alpha,
                        help="Probabilistic sensitivity (nonnegative)")
    parser.add_argument("--epsilon", type=float, default=defaults.epsilon,
                        help="Positive probabilistic exploration constant")
    parser.add_argument("--exploration", type=float, default=defaults.exploration_probability,
                        help="Greedy random exploration probability [0, 1]")
    args = parser.parse_args()
    try:
        config = SimulationConfig(
            num_ants=args.ants, steps=args.steps, seed=args.seed, strategy=args.strategy,
            pheromone_deposit=args.deposit, evaporation_rate=args.evaporation,
            diffusion_coefficient=args.diffusion, max_pheromone=args.max_pheromone,
            alpha=args.alpha, epsilon=args.epsilon, exploration_probability=args.exploration,
        )
    except ValueError as exc:
        parser.error(str(exc))

    simulation = Simulation(config)
    metrics = simulation.run()
    average = metrics.average_round_trip_length
    average_text = "N/A" if average is None else f"{average:.2f} moves"
    label = "random walk" if config.strategy == "random" else config.strategy
    print(f"SwarmLab {label} | {config.width} x {config.height} grid")
    print(f"Ants: {config.num_ants} | Steps: {metrics.steps_completed} | Seed: {config.seed}")
    print(f"Food delivered to nest: {metrics.food_delivered}")
    print(f"Food in transit: {sum(ant.carrying_food for ant in simulation.ants)}")
    print(f"Food remaining at sources: {sum(simulation.environment.food.values())}")
    print(f"First food discovery (step): {metrics.first_discovery_step or 'N/A'}")
    print(f"First food delivery (step): {metrics.first_delivery_step or 'N/A'}")
    print(f"Completed round trips: {metrics.completed_round_trips}")
    print(f"Average completed round-trip length: {average_text}")
    print(f"Total pheromone: {metrics.total_pheromone:.6g}")
    print(f"Maximum pheromone: {metrics.max_pheromone:.6g}")
    print(f"Simulation steps per second: {metrics.steps_per_second:.2f}")


if __name__ == "__main__":
    main()
