"""Playback, transactional edits and rendering with a real SDL dummy display."""

from dataclasses import replace

import numpy as np
import pygame as pg
import pytest

from simulation.config import STRATEGIES, SimulationConfig
from simulation.engine import Simulation
from visualization.app import App
from visualization.board import GROUND, cell_at, heat_rgb
from visualization.session import SPEEDS, Session
from visualization.view import font, glyph


def config(strategy="probabilistic"):
    return SimulationConfig(
        strategy=strategy, width=12, height=8, nest=(6, 4), food_sources={(3, 3): 12, (10, 5): 12},
        obstacles=frozenset({(5, 3), (5, 4)}), num_ants=24, steps=120, seed=42,
    )


@pytest.fixture(scope="module")
def display():
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("SDL_VIDEODRIVER", "dummy")
        pg.display.init()
        pg.font.init()
        try:
            screen = pg.display.set_mode((1050, 740), pg.RESIZABLE)
            assert pg.display.get_driver() == "dummy"
            yield screen
        finally:
            glyph.cache_clear()
            font.cache_clear()
            pg.quit()


def test_pause_step_reset_speed_and_finish():
    s = Session(config(), speed=10)
    s.advance(199)
    assert s.sim.metrics.steps_completed == 1
    s.playback("pause")
    s.advance(1000)
    assert s.sim.metrics.steps_completed == 1
    s.playback("step")
    assert s.paused and s.sim.metrics.steps_completed == 2
    s.playback("faster")
    assert s.speed == 15
    s.playback("pause")
    s.advance(1000)
    assert s.sim.metrics.steps_completed == 17
    s.advance(100_000)
    s.playback("step")
    assert s.finished and s.paused and s.sim.metrics.steps_completed == 120
    s.playback("reset")
    assert s.sim.metrics.steps_completed == 0 and s.paused
    assert s.sim.environment.food == s.config.food_sources
    assert not s.sim.pheromones.values.any()
    for action, limit in [("slower", min(SPEEDS)), ("faster", max(SPEEDS))]:
        for _ in range(20):
            s.playback(action)
        assert s.speed == limit


def test_invalid_playback_configuration():
    with pytest.raises(ValueError):
        Session(config(), speed=0)
    with pytest.raises(ValueError):
        Session(replace(config(), num_ants=1001))


def test_setup_parameter_bounds_and_strategy_controls():
    s = Session(config())
    s.playback("setup")
    for _ in range(30):
        s.configure("diffusion_coefficient+")
        s.configure("alpha-")
        s.configure("num_ants-")
    assert s.draft.diffusion_coefficient == 0.25
    assert s.draft.alpha == 0 and s.draft.num_ants == 1
    s.configure("num_ants+", fine=True)
    s.configure("pheromone_deposit+")
    s.configure("evaporation_rate-", fine=True)
    assert s.draft.num_ants == 2 and s.draft.pheromone_deposit == 1.1
    assert s.draft.evaporation_rate == 0.009
    s.configure("greedy")
    s.configure("alpha+")
    assert s.draft.alpha == 0
    s.configure("random")
    s.configure("diffusion_coefficient-")
    assert s.draft.diffusion_coefficient == 0.25
    s.configure("apply")
    assert s.config.strategy == "random" and s.sim.pheromones is None
    assert len(s.sim.ants) == 2


@pytest.mark.parametrize("cell", [(-1, 0), (12, 0), (6, 4), (1, 8)])
def test_nest_and_boundaries_are_protected(cell):
    s = Session(config())
    s.playback("setup")
    for tool in ("wall", "food", "erase"):
        s.configure(tool)
        assert not s.edit(cell)
        assert s.message
    assert s.draft == s.config


def test_conflicts_and_cancel_preserve_every_live_path_and_stock():
    s = Session(config())
    s.advance(500)
    sim = s.sim
    assert not s.edit((2, 2))
    s.playback("setup")
    assert s.paused
    assert not s.edit((3, 3))
    s.configure("food")
    assert not s.edit((5, 3))
    assert s.edit((5, 3), erase=True)
    s.configure("stock+")
    assert s.edit((5, 3))
    assert s.draft.food_sources[(5, 3)] == 110
    s.playback("step")
    s.advance(1000)
    s.configure("cancel")
    assert s.sim is sim and not s.paused and s.config == config()
    assert sim.metrics.steps_completed == 30
    assert (5, 3) in sim.environment.obstacles
    assert (5, 3) not in sim.environment.food


def test_wall_on_recorded_path_requires_new_simulation():
    s = Session(config())
    s.advance(500)
    old = s.sim
    cell = next(cell for ant in old.ants if ant.carrying_food for cell in ant.path
                if cell != s.config.nest and cell not in old.environment.food)
    s.playback("pause")
    assert not s.edit(cell)
    s.playback("setup")
    assert s.edit(cell)
    assert old.environment.is_open(cell)
    s.configure("apply")
    assert s.sim is not old and s.paused
    assert not s.sim.environment.is_open(cell)
    assert s.sim.metrics.steps_completed == 0
    assert all(a.path == [s.config.nest] for a in s.sim.ants)
    assert s.sim.metrics.food_delivered == 0
    assert not s.sim.pheromones.values.any()


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_render_cadence_does_not_change_seeded_run(display, strategy):
    cfg = config(strategy)
    baseline = Simulation(cfg)
    baseline.run()
    for durations in ([10]*200, [75, 125]*10):
        s = Session(cfg, speed=60)
        app = App(display, s)
        for i, ms in enumerate(durations):
            s.advance(ms)
            if i % 7 == 0:
                s.playback("ants")
                s.playback("heat")
            app.draw()
        assert s.finished
        assert s.sim.metrics == baseline.metrics
        assert s.sim.ants == baseline.ants
        assert s.sim.environment.food == baseline.environment.food
        if strategy != "random":
            np.testing.assert_array_equal(s.sim.pheromones.values, baseline.pheromones.values)
        assert s.sim.rng.bit_generator.state == baseline.rng.bit_generator.state


def test_live_field_pixels_respect_xy_and_toggles(display):
    s = Session(config(), paused=True)
    app = App(display, s)
    s.sim.pheromones.deposit((2, 6), 1.5)
    app.draw()
    grid = app.view.grid
    pixel = grid.x + round(2.5*grid.w/12), grid.y + round(6.5*grid.h/8)
    assert cell_at(grid, pixel, 12, 8) == (2, 6)
    assert cell_at(grid, grid.bottomright, 12, 8) is None
    expected = heat_rgb(np.array([[1.5]]))[0, 0]
    assert tuple(display.get_at(pixel)[:3]) == tuple(expected)
    app.activate("heat")
    app.draw()
    assert display.get_at(pixel)[:3] == GROUND
    assert s.sim.pheromones.values.sum() == 1.5


@pytest.mark.parametrize("size", [(640, 480), (916, 680), (1280, 720), (1150, 900)])
def test_responsive_setup_and_pointer_mapping(display, size):
    s = Session(config())
    screen = pg.Surface(size)
    app = App(screen, s)

    def pointer(point):
        view = app._viewport
        w, h = app.view.surface.get_size()
        return view.x + round(point[0]*view.w/w), view.y + round(point[1]*view.h/h)

    def click(point, button=1):
        app.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, pos=pointer(point), button=button))
        app.handle(pg.event.Event(pg.MOUSEBUTTONUP, pos=pointer(point), button=button))

    click(app.view.buttons["setup"].center)
    assert s.draft is not None and s.paused
    grid = app.view.grid
    assert all(app.view.surface.get_rect().contains(r) for r in app.view.buttons.values())
    assert all(not grid.colliderect(r) for r in app.view.buttons.values())
    click(app.view.buttons["food"].center)
    pos = grid.x + round(grid.w*1.5/12), grid.y + round(grid.h*1.5/8)
    click(pos)
    assert (1, 1) in s.draft.food_sources
    click(pos, 3)
    assert (1, 1) not in s.draft.food_sources
    click(app.view.buttons["apply"].center)
    assert s.draft is None and s.paused


def test_dummy_event_loop_keyboard_and_drag(display):
    s = Session(config(), paused=True)
    app = App(display, s)
    for key in (pg.K_n, pg.K_h, pg.K_a):
        pg.event.post(pg.event.Event(pg.KEYDOWN, key=key))
    app.run(frames=2)
    assert s.sim.metrics.steps_completed == 1 and not s.show_heat and not s.show_ants
    app.handle(pg.event.Event(pg.KEYDOWN, key=pg.K_e))
    grid = app.view.grid
    app.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=(grid.x+2, grid.y+2)))
    app.handle(pg.event.Event(pg.MOUSEMOTION, pos=(grid.right-2, grid.y+2)))
    assert all((x, 0) in s.draft.obstacles for x in range(12))
    app.handle(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE))
    assert s.draft is None and s.paused
    app.handle(pg.event.Event(pg.QUIT))
    assert not app.running


def test_wheel_only_adjusts_enabled_draft_row(display, monkeypatch):
    s = Session(config())
    app = App(display, s)
    app.activate("setup")
    position = app.view.adjusters["num_ants"].center
    monkeypatch.setattr(pg.mouse, "get_pos", lambda: position)
    app.handle(pg.event.Event(pg.MOUSEWHEEL, y=3))
    assert s.draft.num_ants == 54 and len(s.sim.ants) == 24
    app.activate("cancel")
    app.handle(pg.event.Event(pg.MOUSEWHEEL, y=2))
    assert s.config.num_ants == 24
