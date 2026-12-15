"""Food trails with reflecting boundaries and a four-neighbour diffusion stencil."""

import math

import numpy as np

from simulation.config import Position, SimulationConfig
from simulation.environment import Environment


class PheromoneField:
    def __init__(self, environment: Environment, config: SimulationConfig) -> None:
        self.environment = environment
        self.deposit_amount = config.pheromone_deposit
        self.maximum = config.max_pheromone
        self.evaporation_rate = config.evaporation_rate
        self.diffusion = config.diffusion_coefficient
        self.values = np.zeros((environment.height, environment.width), dtype=np.float64)
        self._next = np.empty_like(self.values)

        # Each open edge exchanges the same fraction in both directions.
        free = np.ones(self.values.shape, dtype=bool)
        for x, y in environment.obstacles:
            free[y, x] = False
        horizontal = free[:, :-1] & free[:, 1:]
        vertical = free[:-1, :] & free[1:, :]
        degree = np.zeros_like(self.values)
        degree[:, :-1] += horizontal
        degree[:, 1:] += horizontal
        degree[:-1, :] += vertical
        degree[1:, :] += vertical
        self._horizontal = self.diffusion * horizontal
        self._vertical = self.diffusion * vertical
        self._retained = 1.0 - self.diffusion * degree

    def reset(self) -> None:
        self.values.fill(0.0)

    def deposit(self, position: Position, amount: float | None = None) -> None:
        if not self.environment.is_open(position):
            raise ValueError(f"Cannot deposit outside the open grid at {position}")
        if amount is None:
            amount = self.deposit_amount
        if not math.isfinite(amount) or amount < 0:
            raise ValueError("Deposit must be finite and nonnegative")
        x, y = position
        new_value = float(self.values[y, x]) + amount
        if self.maximum is not None:
            new_value = min(new_value, self.maximum)
        if not math.isfinite(new_value):
            raise OverflowError("Uncapped pheromone deposit exceeds float64 range")
        self.values[y, x] = new_value

    def sample(self, neighbours: tuple[Position, ...]) -> list[float]:
        """Read an ordered list of local concentrations for a searching ant."""
        return [float(self.values[y, x]) for x, y in neighbours]

    def advance(self) -> None:
        """Diffuse simultaneously from the old field, then evaporate and clamp."""
        old, new = self.values, self._next
        if self.diffusion:
            np.multiply(old, self._retained, out=new)
            new[:, :-1] += self._horizontal * old[:, 1:]
            new[:, 1:] += self._horizontal * old[:, :-1]
            new[:-1, :] += self._vertical * old[1:, :]
            new[1:, :] += self._vertical * old[:-1, :]
            self.values, self._next = new, old
        self.values *= 1.0 - self.evaporation_rate
        np.clip(self.values, 0.0, self.maximum, out=self.values)
