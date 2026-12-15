"""Local movement rules for searching ants."""

from dataclasses import dataclass
from math import exp, isfinite, log

from numpy.random import Generator

from simulation.ant import Ant
from simulation.config import Position
from simulation.pheromone import PheromoneField


@dataclass(slots=True)
class GreedyPheromone:
    field: PheromoneField
    exploration_probability: float

    def choose_move(
        self, ant: Ant, neighbours: tuple[Position, ...], rng: Generator
    ) -> Position:
        levels = self.field.sample(neighbours)
        peak = max(levels)
        if min(levels) == peak or rng.random() < self.exploration_probability:
            return neighbours[int(rng.integers(len(neighbours)))]
        best = [cell for cell, value in zip(neighbours, levels) if value == peak]
        return best[int(rng.integers(len(best)))]


def movement_probabilities(levels: list[float], alpha: float, epsilon: float) -> list[float]:
    """Normalize (level + epsilon)**alpha without raising large bases to a power."""
    if not levels:
        raise ValueError("At least one neighbour is required")
    count = len(levels)
    if alpha == 0 or any(v < 0 or not isfinite(v) for v in levels):
        return [1.0 / count] * count

    # Divide bases by the largest base first. At least one weight stays 1
    # even if all smaller ratios underflow. Scale before adding if needed.
    peak = max(levels)
    denominator = peak + epsilon
    if not isfinite(denominator):
        scale = max(peak, epsilon)
        levels = [v / scale for v in levels]
        epsilon /= scale
        denominator = max(levels) + epsilon
    if denominator <= 0:
        return [1.0 / count] * count
    if 0 < alpha < 1 and epsilon > 0:
        # The ratio itself may underflow even when its fractional power is large.
        log_max = log(denominator)
        weights = [exp(alpha * (log(v + epsilon) - log_max)) for v in levels]
    else:
        weights = [((v + epsilon) / denominator) ** alpha for v in levels]
    total = sum(weights)
    if total <= 0 or not isfinite(total):
        return [1.0 / count] * count
    return [weight / total for weight in weights]


@dataclass(slots=True)
class ProbabilisticPheromone:
    field: PheromoneField
    alpha: float
    epsilon: float

    def choose_move(
        self, ant: Ant, neighbours: tuple[Position, ...], rng: Generator
    ) -> Position:
        levels = self.field.sample(neighbours)
        if self.alpha == 0 or min(levels) == max(levels):
            return neighbours[int(rng.integers(len(neighbours)))]
        probabilities = movement_probabilities(levels, self.alpha, self.epsilon)
        # Inverse CDF sampling over at most eight destinations.
        draw = rng.random()
        cumulative = 0.0
        for cell, probability in zip(neighbours, probabilities):
            cumulative += probability
            if draw < cumulative:
                return cell
        return neighbours[-1]  # Round-off in the cumulative sum.
