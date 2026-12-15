import numpy as np
import pytest

from simulation.config import SimulationConfig
from simulation.environment import Environment
from simulation.pheromone import PheromoneField


def make_field(**overrides):
    settings = dict(
        width=7, height=5, obstacles=frozenset(), nest=(0, 0), food_sources={},
        evaporation_rate=0, diffusion_coefficient=0, max_pheromone=None,
    )
    config = SimulationConfig(**(settings | overrides))
    return PheromoneField(Environment(config), config)


def test_deposition_cap_evaporation_and_reset():
    field = make_field(pheromone_deposit=2.5, max_pheromone=4, evaporation_rate=0.25)
    assert field.values.shape == (5, 7)
    field.deposit((6, 1))
    assert field.values[1, 6] == 2.5
    field.deposit((6, 1))
    assert field.values.sum() == 4
    field.advance()
    assert field.values.sum() == 3
    field.reset()
    assert not field.values.any()


def test_single_pulse_symmetry_and_no_diagonal_transfer():
    field = make_field(diffusion_coefficient=0.1)
    field.deposit((3, 2), 10)
    field.advance()
    expected = np.zeros((5, 7))
    expected[2, 3] = 6
    expected[2, 2] = expected[2, 4] = 1
    expected[1, 3] = expected[3, 3] = 1
    np.testing.assert_allclose(field.values, expected)
    field.reset()
    field.advance()
    assert not field.values.any()


def test_corner_conserves_mass_without_wrapping():
    field = make_field(diffusion_coefficient=0.25)
    field.deposit((0, 0))
    field.advance()
    assert field.values[0, 0] == 0.5
    assert field.values[0, 1] == field.values[1, 0] == 0.25
    assert not field.values[-1, :].any()
    assert not field.values[:, -1].any()
    assert field.values.sum() == 1


def test_solid_wall_blocks_flux_and_mass_is_conserved_at_stability_limit():
    wall = frozenset((3, y) for y in range(5))
    field = make_field(obstacles=wall, diffusion_coefficient=0.25)
    field.deposit((2, 1), 17)
    field.deposit((1, 4), 3)
    for _ in range(200):
        field.advance()
        assert np.all(field.values >= 0)
        assert field.values.sum() == pytest.approx(20, abs=1e-11)
        assert not field.values[:, 3:].any()


def test_isolated_cell_only_evaporates():
    field = make_field(width=1, height=1, evaporation_rate=0.1, diffusion_coefficient=0.25)
    field.deposit((0, 0), 1000)
    field.advance()
    assert field.values[0, 0] == 900


@pytest.mark.parametrize("position", [(-1, 0), (7, 0), (0, -1), (0, 5), (1, 1)])
def test_invalid_deposit_locations(position):
    field = make_field(obstacles=frozenset({(1, 1)}))
    with pytest.raises(ValueError):
        field.deposit(position)
    assert field.values.sum() == 0


@pytest.mark.parametrize("amount", [-1, float("nan"), float("inf")])
def test_invalid_deposit_amounts(amount):
    with pytest.raises(ValueError):
        make_field().deposit((0, 0), amount)


@pytest.mark.parametrize("settings", [
    {"strategy": "unknown"}, {"pheromone_deposit": -0.01}, {"max_pheromone": -1},
    {"evaporation_rate": -0.1}, {"evaporation_rate": 1.01}, {"evaporation_rate": np.nan},
    {"diffusion_coefficient": -1}, {"diffusion_coefficient": 0.25001},
    {"alpha": -1}, {"alpha": np.inf}, {"epsilon": 0}, {"epsilon": np.nan},
    {"exploration_probability": -0.01}, {"exploration_probability": 1.01},
])
def test_invalid_pheromone_settings(settings):
    with pytest.raises(ValueError):
        SimulationConfig(**settings)
