from typing import Protocol

from numpy.random import Generator

from simulation.ant import Ant
from simulation.config import Position


class ForagingStrategy(Protocol):
    def choose_move(
        self, ant: Ant, neighbours: tuple[Position, ...], rng: Generator
    ) -> Position:
        """Select one of the supplied legal moves. The tuple is never empty."""
        ...
