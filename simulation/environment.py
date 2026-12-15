"""Static grid geometry and the remaining food on each source cell."""

from simulation.config import Position, SimulationConfig


class Environment:
    def __init__(self, config: SimulationConfig) -> None:
        self.width = config.width
        self.height = config.height
        self.nest = config.nest
        self.obstacles = frozenset(config.obstacles)
        self.food = config.food_sources.copy()
        self._neighbours: dict[Position, tuple[Position, ...]] = {}

        for position in self.obstacles:
            if not self.in_bounds(position):
                raise ValueError(f"Obstacle outside the grid at {position}")
        if not self.is_open(self.nest):
            raise ValueError("The nest must be on an open grid cell")
        for position, quantity in self.food.items():
            if not self.is_open(position) or position == self.nest:
                raise ValueError(f"Invalid food source at {position}")
            if type(quantity) is not int or quantity < 0:
                raise ValueError("Food quantities must be non-negative integers")

    def in_bounds(self, position: Position) -> bool:
        x, y = position
        return (
            type(x) is int
            and type(y) is int
            and 0 <= x < self.width
            and 0 <= y < self.height
        )

    def is_open(self, position: Position) -> bool:
        return self.in_bounds(position) and position not in self.obstacles

    def neighbours(self, position: Position) -> tuple[Position, ...]:
        """Cache legal moves in a fixed order. Ants and food never block a cell."""
        if position in self._neighbours:
            return self._neighbours[position]
        if not self.is_open(position):
            return ()

        x, y = position
        moves = []
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == dy == 0:
                    continue
                target = (x + dx, y + dy)
                if not self.is_open(target):
                    continue
                # Both side cells must be clear for a diagonal step.
                if dx and dy and (
                    (x + dx, y) in self.obstacles or (x, y + dy) in self.obstacles
                ):
                    continue
                moves.append(target)

        self._neighbours[position] = tuple(moves)
        return self._neighbours[position]

    def take_food(self, position: Position) -> bool:
        """Take at most one unit, even when multiple ants visit in one step."""
        if self.food.get(position, 0) == 0:
            return False
        self.food[position] -= 1
        return True
