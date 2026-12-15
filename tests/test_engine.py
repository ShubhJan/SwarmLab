from collections import Counter

import numpy as np
import pytest

from algorithms.random_walk import RandomWalk
from main import main
from simulation.ant import Ant, AntState
from simulation.config import SimulationConfig
from simulation.engine import Simulation


class ScriptedWalk:
    """Supply a known search route so the engine's return path can be checked."""

    def __init__(self, route):
        self.route = iter(route)

    def choose_move(self, ant, neighbours, rng):
        return next(self.route)


def test_random_walk_samples_all_legal_neighbours_uniformly():
    ant = Ant(0, (1, 1))
    moves = ((1, 0), (2, 0), (2, 1), (2, 2), (1, 2))
    walk = RandomWalk()
    rng = np.random.default_rng(42)
    counts = Counter(walk.choose_move(ant, moves, rng) for _ in range(20_000))
    assert set(counts) == set(moves)
    assert all(3_600 < count < 4_400 for count in counts.values())


def test_loop_retraced_exactly_and_empty_excursion_excluded():
    config = SimulationConfig(
        width=4, height=2, nest=(0, 0), food_sources={(3, 0): 2},
        obstacles=frozenset(), num_ants=1,
    )
    route = [(1, 0), (1, 1), (1, 0), (2, 0), (3, 0)]
    walk = ScriptedWalk([(0, 1), config.nest, *route, (0, 1)])
    sim = Simulation(config, walk)
    ant = sim.ants[0]
    assert ant.state is AntState.SEARCHING and not ant.carrying_food
    sim.step()
    sim.step()
    assert ant.path == [config.nest]
    assert ant.distance_travelled == 2
    for position in route:
        sim.step()
        assert ant.position == position

    assert ant.path == [config.nest, *route]
    assert ant.state is AntState.RETURNING and ant.carrying_food
    assert sim.metrics.first_discovery_step == 7
    assert sim.metrics.first_delivery_step is None
    assert sim.metrics.food_delivered == 0
    assert sim.environment.food[(3, 0)] == 1
    for expected in reversed(route[:-1]):
        sim.step()
        assert ant.position == expected
        assert ant.carrying_food
        assert sim.metrics.food_delivered == 0

    sim.step()
    assert ant.position == config.nest
    assert ant.state is AntState.SEARCHING and not ant.carrying_food
    assert ant.distance_travelled == 12
    assert sim.metrics.first_delivery_step == 12
    assert sim.metrics.food_delivered == sim.metrics.completed_round_trips == 1
    assert sim.metrics.average_round_trip_length == 10
    sim.step()
    assert ant.path == [config.nest, (0, 1)]


def test_shared_cell_last_unit_and_depletion():
    config = SimulationConfig(
        width=2, height=1, nest=(0, 0), food_sources={(1, 0): 1},
        obstacles=frozenset(), num_ants=3, steps=10,
    )
    sim = Simulation(config)
    sim.step()
    assert [ant.ant_id for ant in sim.ants] == [0, 1, 2]
    assert all(ant.position == (1, 0) for ant in sim.ants)
    assert [ant.carrying_food for ant in sim.ants] == [True, False, False]
    assert sim.environment.food[(1, 0)] == 0
    metrics = sim.run()
    assert metrics.steps_completed == 10
    assert metrics.first_discovery_step == 1
    assert metrics.first_delivery_step == 2
    assert metrics.food_delivered == 1
    assert metrics.average_round_trip_length == 2
    assert all(ant.distance_travelled == 10 for ant in sim.ants)
    assert sim.environment.food[(1, 0)] == 0


def test_average_includes_only_completed_trips_and_first_times_are_preserved():
    config = SimulationConfig(
        width=3, height=1, nest=(0, 0), food_sources={(1, 0): 1, (2, 0): 2},
        obstacles=frozenset(), num_ants=1, steps=8,
    )
    walk = ScriptedWalk([(1, 0), (1, 0), (2, 0), (1, 0), (2, 0)])
    sim = Simulation(config, walk)
    metrics = sim.run()
    assert metrics.first_discovery_step == 1
    assert metrics.first_delivery_step == 2
    assert metrics.completed_round_trips == 2
    assert metrics.average_round_trip_length == 3  # (2 + 4) / 2
    assert sim.ants[0].carrying_food


def test_isolated_ants_wait_without_recording_fake_steps():
    sim = Simulation(SimulationConfig(
        width=2, height=2, nest=(0, 0), food_sources={(1, 1): 10},
        obstacles=frozenset({(0, 1), (1, 0)}), num_ants=2, steps=20,
    ))
    metrics = sim.run()
    assert metrics.steps_completed == 20
    assert metrics.food_delivered == 0
    assert metrics.first_discovery_step is metrics.first_delivery_step is None
    assert metrics.average_round_trip_length is None
    for ant in sim.ants:
        assert ant.path == [(0, 0)]
        assert ant.distance_travelled == 0


def test_reproducibility_movement_and_conservation_each_step():
    config = SimulationConfig(
        width=7, height=5, nest=(3, 2), food_sources={(0, 0): 8, (6, 4): 10},
        obstacles=frozenset({(2, 1), (2, 2), (4, 3)}), num_ants=12, steps=250,
        seed=88,
    )
    sim = Simulation(config)
    repeat = Simulation(config)
    initial = sum(config.food_sources.values())
    for _ in range(config.steps):
        previous = [ant.position for ant in sim.ants]
        sim.step()
        repeat.step()
        assert sim.ants == repeat.ants
        assert sim.environment.food == repeat.environment.food
        assert sim.metrics == repeat.metrics
        for origin, ant in zip(previous, sim.ants):
            assert ant.position in sim.environment.neighbours(origin)
        remaining = sum(sim.environment.food.values())
        carried = sum(ant.carrying_food for ant in sim.ants)
        assert remaining + carried + sim.metrics.food_delivered == initial
        assert min(sim.environment.food.values()) >= 0
    assert sim.metrics.food_delivered > 0
    assert sim.metrics.steps_per_second > 0


def test_different_seeds_change_trajectories():
    first = Simulation(SimulationConfig(seed=1, num_ants=10))
    second = Simulation(SimulationConfig(seed=2, num_ants=10))
    first.step()
    second.step()
    assert first.ants != second.ants


def test_engine_rejects_illegal_strategy_move():
    sim = Simulation(SimulationConfig(num_ants=1), ScriptedWalk([(0, 0)]))
    with pytest.raises(ValueError, match="illegal move"):
        sim.step()
    assert sim.ants[0].position == sim.environment.nest


def test_cli_zero_steps(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["main.py", "--ants", "4", "--steps", "0", "--seed", "7"])
    main()
    output = capsys.readouterr().out
    assert "Ants: 4 | Steps: 0 | Seed: 7" in output
    assert "Food delivered to nest: 0" in output
    assert "First food discovery (step): N/A" in output
    assert "First food delivery (step): N/A" in output
    assert "Average completed round-trip length: N/A" in output
