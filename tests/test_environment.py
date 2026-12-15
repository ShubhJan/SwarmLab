import pytest

from simulation.config import SimulationConfig
from simulation.environment import Environment


def test_default_map_and_independent_food_stocks():
    config = SimulationConfig()
    grid = Environment(config)
    assert (grid.width, grid.height) == (100, 100)
    assert grid.is_open(grid.nest)
    assert grid.obstacles
    assert len(grid.food) == 2
    source = next(iter(grid.food))
    assert grid.take_food(source)
    assert grid.food[source] + 1 == Environment(config).food[source]


def test_eight_directions_and_rectangular_boundaries():
    grid = Environment(SimulationConfig(
        width=4, height=3, nest=(1, 1), food_sources={}, obstacles=frozenset()
    ))
    assert set(grid.neighbours((1, 1))) == {
        (0, 0), (1, 0), (2, 0),
        (0, 1),         (2, 1),
        (0, 2), (1, 2), (2, 2),
    }
    assert set(grid.neighbours((0, 0))) == {(1, 0), (0, 1), (1, 1)}
    assert set(grid.neighbours((3, 2))) == {(3, 1), (2, 2), (2, 1)}
    for cell in [(-1, 0), (0, -1), (4, 0), (0, 3)]:
        assert not grid.is_open(cell)
        assert grid.neighbours(cell) == ()


@pytest.mark.parametrize("dx", [-1, 1])
@pytest.mark.parametrize("dy", [-1, 1])
@pytest.mark.parametrize("side", ["horizontal", "vertical", "both"])
def test_diagonals_require_both_clear_sides(dx, dy, side):
    obstacles = set()
    if side in ("horizontal", "both"):
        obstacles.add((1 + dx, 1))
    if side in ("vertical", "both"):
        obstacles.add((1, 1 + dy))
    grid = Environment(SimulationConfig(
        width=3, height=3, nest=(1, 1), food_sources={}, obstacles=frozenset(obstacles)
    ))
    diagonal = (1 + dx, 1 + dy)
    assert grid.is_open(diagonal)
    assert diagonal not in grid.neighbours(grid.nest)
    assert grid.nest not in grid.neighbours(diagonal)
    assert obstacles.isdisjoint(grid.neighbours(grid.nest))


@pytest.mark.parametrize("settings", [
    {"width": 0},
    {"height": -1},
    {"num_ants": 0},
    {"steps": -1},
    {"seed": -1},
    {"nest": (100, 0)},
    {"nest": (0.5, 0)},
    {"obstacles": frozenset({(-1, 0)})},
    {"obstacles": frozenset({(50, 50)})},
    {"obstacles": frozenset({(25, 25)})},
    {"food_sources": {(50, 50): 1}},
    {"food_sources": {(0, 100): 1}},
    {"food_sources": {(0, 0): -1}},
    {"food_sources": {(0, 0): 1.5}},
])
def test_invalid_settings_are_rejected(settings):
    with pytest.raises(ValueError):
        Environment(SimulationConfig(**settings))
