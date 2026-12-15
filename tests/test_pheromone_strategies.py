from collections import Counter
from dataclasses import replace

import numpy as np
import pytest

from algorithms.pheromone import GreedyPheromone, movement_probabilities
from main import main
from simulation.config import STRATEGIES, SimulationConfig
from simulation.engine import Simulation
from simulation.environment import Environment
from simulation.pheromone import PheromoneField


@pytest.mark.parametrize("levels,alpha,epsilon,expected", [
    ([0, 1, 2], 2, 1, [1 / 14, 4 / 14, 9 / 14]),
    ([0, 1, 1e300], 0, 0.1, [1 / 3] * 3),
    ([0, 0], 5, 0.1, [0.5, 0.5]),
    ([0, 0], 1, 0, [0.5, 0.5]),
    ([1e308, 0], 1, 1e308, [2 / 3, 1 / 3]),
    ([0, 1e300], 1 / 600, 1e-300, [1 / 11, 10 / 11]),
    ([0, 1e300, 1e300], 1e300, 1e-300, [0, 0.5, 0.5]),
    ([np.nan, 1], 1, 0.1, [0.5, 0.5]),
    ([np.inf, 1], 1, 0.1, [0.5, 0.5]),
    ([-1, 0], 1, 0.1, [0.5, 0.5]),
])
def test_probability_normalization_and_extremes(levels, alpha, epsilon, expected):
    probabilities = movement_probabilities(levels, alpha, epsilon)
    assert sum(probabilities) == pytest.approx(1)
    assert all(np.isfinite(p) and p >= 0 for p in probabilities)
    assert probabilities == pytest.approx(expected)


def small_config(**settings):
    return SimulationConfig(
        width=7, height=5, nest=(3, 2), food_sources={(0, 0): 8, (6, 4): 10},
        obstacles=frozenset({(2, 1), (2, 2), (4, 3)}), num_ants=12,
        steps=250, seed=88, **settings,
    )


def test_greedy_ties_exploration_and_probabilistic_preference():
    def sample(strategy, exploration):
        sim = Simulation(small_config(strategy=strategy, exploration_probability=exploration))
        ant = sim.ants[0]
        choices = sim.environment.neighbours(ant.position)[:3]
        for cell in choices[:2]:
            sim.pheromones.deposit(cell, 5)
        counts = Counter(sim.strategy.choose_move(ant, choices, sim.rng) for _ in range(3000))
        return [counts[cell] for cell in choices]

    first, second, weak = sample("greedy", 0)
    assert weak == 0 and 1300 < first < 1700 and first + second == 3000
    assert all(850 < n < 1150 for n in sample("greedy", 1))
    first, second, weak = sample("probabilistic", 0)
    assert first > 1200 and second > 1200 and 0 < weak < 100


@pytest.mark.parametrize("strategy", ["greedy", "probabilistic"])
def test_return_only_deposition_exact_path_and_depleted_source(strategy):
    config = SimulationConfig(
        width=3, height=1, nest=(0, 0), food_sources={(2, 0): 1},
        obstacles=frozenset(), seed=0, num_ants=1, strategy=strategy,
        pheromone_deposit=2, evaporation_rate=0.5, diffusion_coefficient=0,
    )
    sim = Simulation(config)
    sim.step()
    sim.step()
    assert sim.ants[0].carrying_food
    assert sim.metrics.total_pheromone == 0
    sim.step()
    np.testing.assert_array_equal(sim.pheromones.values, [[0, 0, 1]])
    sim.step()
    np.testing.assert_array_equal(sim.pheromones.values, [[0, 1, 0.5]])
    assert sim.metrics.total_pheromone == 1.5
    assert sim.metrics.max_pheromone == 1
    assert sim.metrics.food_delivered == 1
    assert sim.ants[0].position == config.nest
    for _ in range(10):
        sim.step()
    assert sim.metrics.total_pheromone == 1.5 / 1024
    assert sim.metrics.food_delivered == 1
    assert not sim.ants[0].carrying_food


def test_deposits_are_summed_after_all_searchers_read_the_old_field(monkeypatch):
    config = SimulationConfig(
        width=2, height=1, nest=(0, 0), food_sources={(1, 0): 2},
        obstacles=frozenset(), num_ants=3, strategy="greedy",
        max_pheromone=1.5, evaporation_rate=0, diffusion_coefficient=0.25,
    )
    sim = Simulation(config)
    sim.step()
    reads = []
    sample = sim.pheromones.sample

    def observe(neighbours):
        reads.append(sim.pheromones.values.sum())
        return sample(neighbours)

    monkeypatch.setattr(sim.pheromones, "sample", observe)
    sim.step()
    assert reads == [0]
    assert sim.metrics.food_delivered == 2
    np.testing.assert_array_equal(sim.pheromones.values, [[0.375, 1.125]])


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_seeded_replay_legality_and_food_balance(strategy):
    config = small_config(strategy=strategy)
    sim, repeat = Simulation(config), Simulation(config)
    for _ in range(config.steps):
        origins = [ant.position for ant in sim.ants]
        sim.step()
        repeat.step()
        assert sim.metrics == repeat.metrics
        assert sim.ants == repeat.ants
        assert sim.environment.food == repeat.environment.food
        for ant, origin in zip(sim.ants, origins):
            assert ant.position in sim.environment.neighbours(origin)
        carried = sum(ant.carrying_food for ant in sim.ants)
        assert sim.metrics.food_delivered + carried + sum(sim.environment.food.values()) == 18
        if strategy == "random":
            assert sim.pheromones is None
            assert sim.metrics.total_pheromone == sim.metrics.max_pheromone == 0
        else:
            np.testing.assert_array_equal(sim.pheromones.values, repeat.pheromones.values)
    assert sim.metrics.food_delivered > 0


def test_zero_alpha_replays_baseline_even_with_active_trails():
    config = small_config()
    baseline = Simulation(config)
    probabilistic = Simulation(replace(config, strategy="probabilistic", alpha=0))
    baseline.run()
    probabilistic.run()
    assert probabilistic.metrics.total_pheromone > 0
    assert baseline.ants == probabilistic.ants
    assert baseline.environment.food == probabilistic.environment.food
    assert baseline.metrics.food_delivered == probabilistic.metrics.food_delivered


def test_injected_strategy_uses_its_field_and_checks_geometry():
    config = small_config()
    field = PheromoneField(Environment(config), config)
    strategy = GreedyPheromone(field, exploration_probability=0.1)
    sim = Simulation(config, strategy)
    sim.run()
    assert sim.pheromones is field
    assert field.values.sum() > 0
    with pytest.raises(ValueError, match="grid"):
        Simulation(replace(config, width=8), strategy)


def test_pheromone_cli(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", [
        "main.py", "--strategy", "probabilistic", "--steps", "1", "--ants", "2",
        "--deposit", "2", "--evaporation", "0.05", "--diffusion", "0.2",
        "--max-pheromone", "20", "--alpha", "2", "--epsilon", "0.7", "--exploration", "1",
    ])
    main()
    output = capsys.readouterr().out
    assert "SwarmLab probabilistic" in output
    assert "Total pheromone: 0" in output
    assert "Maximum pheromone: 0" in output
