"""Individual ant state and path memory."""

from dataclasses import dataclass, field
from enum import Enum, auto

from simulation.config import Position


class AntState(Enum):
    SEARCHING = auto()
    RETURNING = auto()


@dataclass(slots=True)
class Ant:
    ant_id: int
    nest: Position
    state: AntState = field(default=AntState.SEARCHING, init=False)
    path: list[Position] = field(init=False)
    distance_travelled: int = field(default=0, init=False)
    trip_length: int = field(default=0, init=False)

    def __post_init__(self) -> None:
        self.path = [self.nest]

    @property
    def position(self) -> Position:
        return self.path[-1]

    @property
    def carrying_food(self) -> bool:
        return self.state is AntState.RETURNING

    def search_move(self, destination: Position) -> None:
        self.distance_travelled += 1
        self.trip_length += 1
        if destination == self.nest:
            # An empty-handed visit ends this unsuccessful excursion.
            self.path.clear()
            self.trip_length = 0
        self.path.append(destination)

    def return_move(self) -> int | None:
        """Undo one search move and report the trip length upon delivery."""
        self.path.pop()
        self.distance_travelled += 1
        self.trip_length += 1
        if self.position != self.nest:
            return None

        self.state = AntState.SEARCHING
        completed_length = self.trip_length
        self.trip_length = 0
        return completed_length
