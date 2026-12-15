"""Advance the colony in discrete, reproducible steps."""

from time import perf_counter

import numpy as np

from algorithms.base import ForagingStrategy
from algorithms.pheromone import GreedyPheromone, ProbabilisticPheromone
from algorithms.random_walk import RandomWalk
from simulation.ant import Ant, AntState
from simulation.config import SimulationConfig
from simulation.environment import Environment
from simulation.metrics import Metrics
from simulation.pheromone import PheromoneField


def _make_strategy(config: SimulationConfig, environment: Environment) -> ForagingStrategy:
    if config.strategy == "random":
        return RandomWalk()
    field = PheromoneField(environment, config)
    if config.strategy == "greedy":
        return GreedyPheromone(field, config.exploration_probability)
    return ProbabilisticPheromone(field, config.alpha, config.epsilon)


class Simulation:
    def __init__(
        self, config: SimulationConfig, strategy: ForagingStrategy | None = None
    ) -> None:
        self.environment = Environment(config)
        self.ants = [Ant(i, config.nest) for i in range(config.num_ants)]
        self.strategy = strategy if strategy is not None else _make_strategy(config, self.environment)
        self.pheromones: PheromoneField | None = None
        if isinstance(self.strategy, (GreedyPheromone, ProbabilisticPheromone)):
            self.pheromones = self.strategy.field
            grid = self.pheromones.environment
            if (grid.width, grid.height, grid.obstacles) != (
                config.width, config.height, config.obstacles
            ):
                raise ValueError("The strategy field must match the simulation grid")
        self.rng = np.random.default_rng(config.seed)
        self.metrics = Metrics()
        self.step_limit = config.steps

    def step(self) -> None:
        """Give each ant one turn in ID order, applying pickups immediately."""
        start = perf_counter()
        self.metrics.steps_completed += 1
        deposits = []
        for ant in self.ants:
            if ant.state is AntState.RETURNING:
                if self.pheromones is not None:
                    deposits.append(ant.position)
                length = ant.return_move()
                if length is not None:
                    self.metrics.record_delivery(length)
                continue

            moves = self.environment.neighbours(ant.position)
            if not moves:
                continue
            destination = self.strategy.choose_move(ant, moves, self.rng)
            if destination not in moves:
                raise ValueError(f"Strategy selected an illegal move to {destination}")
            ant.search_move(destination)
            if self.environment.take_food(destination):
                ant.state = AntState.RETURNING
                self.metrics.record_discovery()

        # All searchers see the same field, independent of ant update order.
        if self.pheromones is not None:
            for position in deposits:
                self.pheromones.deposit(position)
            self.pheromones.advance()
            self.metrics.total_pheromone = float(self.pheromones.values.sum())
            self.metrics.max_pheromone = float(self.pheromones.values.max())
        self.metrics.elapsed_seconds += perf_counter() - start

    def run(self) -> Metrics:
        """Finish the configured number of steps, including any manual steps."""
        while self.metrics.steps_completed < self.step_limit:
            self.step()
        return self.metrics
