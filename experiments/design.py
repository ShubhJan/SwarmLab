"""Experimental design. Each distinct simulation is executed only once."""

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
from itertools import product
import json

from simulation.config import STRATEGIES, SimulationConfig, default_obstacles
from simulation.environment import Environment


def maze():
    # Two offset doors on each side of the nest. The walls never touch a source.
    return frozenset((x, y) for x, gap in [(30, 32), (40, 57), (60, 43), (70, 68)]
                     for y in range(100) if abs(y-gap) > 4)


MAPS = {"obstacles": default_obstacles(), "open": frozenset(), "maze": maze()}
POPULATIONS = (25, 50, 100, 200, 500)
ALPHAS = (0., 0.5, 1., 2., 5.)
EVAPORATIONS = (0.001, 0.01, 0.05, 0.1)
DIFFUSIONS = (0., 0.05, 0.1, 0.2)


@dataclass(frozen=True)
class Case:
    strategy: str
    seed: int
    steps: int
    environment: str = "obstacles"
    ants: int = 100
    alpha: float = 1.
    evaporation: float = 0.01
    diffusion: float = 0.1

    def config(self) -> SimulationConfig:
        return SimulationConfig(strategy=self.strategy, seed=self.seed, steps=self.steps,
                                obstacles=MAPS[self.environment], num_ants=self.ants,
                                alpha=self.alpha, evaporation_rate=self.evaporation,
                                diffusion_coefficient=self.diffusion)

    @property
    def id(self):
        data = json.dumps(asdict(self), sort_keys=True)
        return sha256(data.encode()).hexdigest()[:16]


def check_map(name: str) -> None:
    grid = Environment(SimulationConfig(obstacles=MAPS[name]))
    pending = [grid.nest]
    seen = {grid.nest}
    while pending and not seen.issuperset(grid.food):
        for cell in grid.neighbours(pending.pop()):
            if cell not in seen:
                seen.add(cell)
                pending.append(cell)
    if not seen.issuperset(grid.food):
        raise ValueError(f"Unreachable food in {name}")


def design(mode="quick", *, seeds=None, sweep_seeds=None, steps=10_000, aux_steps=None,
           ants=100, strategies=STRATEGIES, environments=tuple(MAPS), populations=POPULATIONS,
           alphas=ALPHAS, evaporations=EVAPORATIONS, diffusions=DIFFUSIONS, interaction=True):
    """Map a unique case to its study memberships, avoiding pseudoreplication."""
    full = mode == "full"
    if seeds is None:
        seeds = range(1001, 1031) if full else range(101, 106)
    if sweep_seeds is None:
        sweep_seeds = range(2001, 2006) if full else (201, 202)
    if set(seeds) & set(sweep_seeds):
        raise ValueError("Use disjoint evaluation and sensitivity seeds")
    if aux_steps is None:
        aux_steps = steps if full else min(3000, steps)
    if min(steps, aux_steps) < 1:
        raise ValueError("Step budgets must be positive")
    cases = {}

    def register(case, study):
        case.config()  # Validate the plan before launching any work.
        cases.setdefault(case, set()).add(study)

    for strategy, seed in product(strategies, seeds):
        register(Case(strategy, seed, steps, ants=ants), "comparison")
    for strategy, seed in product(strategies, seeds[:5 if full else 2]):
        base = Case(strategy, seed, aux_steps, ants=ants)
        for count in populations:
            register(replace(base, ants=count), "population")
        for name in environments:
            register(replace(base, environment=name), "environment")
    if "probabilistic" in strategies:
        for seed in sweep_seeds:
            base = Case("probabilistic", seed, aux_steps, ants=ants)
            for factor, levels in (("alpha", alphas), ("evaporation", evaporations),
                                   ("diffusion", diffusions)):
                for level in levels:
                    register(replace(base, **{factor: level}), factor)
            if interaction:
                for a, e in product((0.5, 1., 2.), (0.001, 0.01, 0.05)):
                    register(replace(base, alpha=a, evaporation=e), "interaction")
    return cases
