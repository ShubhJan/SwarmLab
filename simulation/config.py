"""Settings for one simulation. Coordinates are (x, y), starting at zero."""

from dataclasses import dataclass, field
from math import isfinite

type Position = tuple[int, int]
STRATEGIES = ("random", "greedy", "probabilistic")


def default_obstacles() -> frozenset[Position]:
    return frozenset(
        [(40, y) for y in range(30, 46)] + [(60, y) for y in range(55, 71)]
    )


@dataclass(slots=True)
class SimulationConfig:
    width: int = 100
    height: int = 100
    nest: Position = (50, 50)
    food_sources: dict[Position, int] = field(
        default_factory=lambda: {(25, 25): 100, (75, 75): 100}
    )
    obstacles: frozenset[Position] = field(default_factory=default_obstacles)
    num_ants: int = 100
    steps: int = 10_000
    seed: int = 42
    strategy: str = "random"
    pheromone_deposit: float = 1.0
    evaporation_rate: float = 0.01
    diffusion_coefficient: float = 0.1
    max_pheromone: float | None = 100.0
    alpha: float = 1.0
    epsilon: float = 0.1
    exploration_probability: float = 0.1

    def __post_init__(self) -> None:
        for name in ("width", "height", "num_ants", "steps", "seed"):
            value = getattr(self, name)
            minimum = 1 if name in ("width", "height", "num_ants") else 0
            if type(value) is not int or value < minimum:
                raise ValueError(f"{name} must be an integer >= {minimum}")

        if self.strategy not in STRATEGIES:
            raise ValueError(f"strategy must be one of {STRATEGIES}")
        for name in ("pheromone_deposit", "alpha", "epsilon", "max_pheromone"):
            value = getattr(self, name)
            if name == "max_pheromone" and value is None:
                continue
            if not isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and nonnegative")
        if self.epsilon == 0:
            raise ValueError("epsilon must be positive")
        if not 0 <= self.evaporation_rate <= 1:
            raise ValueError("evaporation_rate must be between 0 and 1")
        if not 0 <= self.diffusion_coefficient <= 0.25:
            raise ValueError("diffusion_coefficient must be between 0 and 0.25")
        if not 0 <= self.exploration_probability <= 1:
            raise ValueError("exploration_probability must be between 0 and 1")
