from numpy.random import Generator

from simulation.ant import Ant
from simulation.config import Position


class RandomWalk:
    def choose_move(
        self, ant: Ant, neighbours: tuple[Position, ...], rng: Generator
    ) -> Position:
        """Give each legal destination the same probability."""
        return neighbours[int(rng.integers(len(neighbours)))]
