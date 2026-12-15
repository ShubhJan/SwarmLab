"""Playback and draft configuration, independent of the display driver."""

from dataclasses import dataclass, replace
from time import perf_counter

from simulation.config import STRATEGIES, Position, SimulationConfig
from simulation.engine import Simulation

SPEEDS = (1, 5, 10, 15, 30, 60, 120, 240, 480)
TOOLS = ("wall", "food", "erase")


@dataclass(frozen=True)
class Setting:
    label: str
    minimum: float
    maximum: float
    increment: float


SETTINGS = {
    "num_ants": Setting("Ant population", 1, 1000, 10),
    "alpha": Setting("Sensitivity (alpha)", 0, 10, 0.1),
    "evaporation_rate": Setting("Evaporation", 0, 1, 0.01),
    "diffusion_coefficient": Setting("Diffusion", 0, 0.25, 0.01),
    "pheromone_deposit": Setting("Deposit", 0, 100, 0.1),
    "stock": Setting("Food per cell", 1, 999, 10),
}


class Session:
    def __init__(self, config: SimulationConfig, speed: int = 60, paused: bool = False):
        if speed not in SPEEDS:
            raise ValueError(f"Choose a speed from {SPEEDS}")
        if config.num_ants > SETTINGS["num_ants"].maximum:
            raise ValueError("The viewer supports 1 to 1000 ants")
        self.config = config
        self.sim = Simulation(config)
        self.speed = speed
        self.paused = paused or self.finished
        self.show_heat = True
        self.show_ants = True
        self.draft: SimulationConfig | None = None
        self.tool = "wall"
        self.stock = 100
        self.message = ""
        self._credit = 0

    @property
    def finished(self) -> bool:
        return self.sim.metrics.steps_completed >= self.config.steps

    def advance(self, elapsed_ms: int, budget: float | None = None) -> None:
        """One full step costs 1000 units of credit at speed steps per second."""
        if self.paused or self.draft is not None:
            return
        self._credit += elapsed_ms * self.speed
        deadline = perf_counter() + budget if budget is not None else None
        while self._credit >= 1000:
            self.sim.step()
            self._credit -= 1000
            if self.finished:
                self.paused = True
                self._credit = 0
                break
            if deadline is not None and perf_counter() >= deadline:
                # Drop excess wall-clock debt, never skip a simulation transition.
                self._credit = min(self._credit, 250 * self.speed)
                break

    def playback(self, action: str) -> None:
        if self.draft is not None:
            return
        if action == "pause" and not self.finished:
            self.paused = not self.paused
        elif action == "step" and not self.finished:
            self.paused = True
            self._credit = 0
            self.sim.step()
        elif action == "reset":
            self.sim = Simulation(self.config)
            self._credit = 0
            self.paused = True
        elif action in ("faster", "slower"):
            index = SPEEDS.index(self.speed) + (1 if action == "faster" else -1)
            self.speed = SPEEDS[max(0, min(index, len(SPEEDS) - 1))]
        elif action == "heat" and self.sim.pheromones is not None:
            self.show_heat = not self.show_heat
        elif action == "ants":
            self.show_ants = not self.show_ants
        elif action == "setup":
            self._was_paused = self.paused
            self.paused = True
            self.message = ""
            self.draft = replace(self.config, food_sources=self.config.food_sources.copy())

    def close_setup(self, apply: bool) -> None:
        if self.draft is None:
            return
        if apply:
            # Build the complete replacement before touching the old run.
            simulation = Simulation(self.draft)
            self.sim, self.config = simulation, self.draft
            self._credit = 0
            self.paused = True
        else:
            self.paused = self._was_paused
        self.draft = None
        self.message = ""

    def enabled(self, name: str) -> bool:
        if self.draft is None:
            return False
        if name in ("num_ants", "stock"):
            return True
        if name == "alpha":
            return self.draft.strategy == "probabilistic"
        return self.draft.strategy != "random"

    def configure(self, action: str, fine: bool = False) -> None:
        if self.draft is None:
            return
        self.message = ""
        if action in STRATEGIES:
            self.draft = replace(self.draft, strategy=action)
        elif action in TOOLS:
            self.tool = action
        elif action in ("apply", "cancel"):
            self.close_setup(action == "apply")
        elif action.endswith(("+", "-")):
            name = action[:-1]
            if name not in SETTINGS or not self.enabled(name):
                return
            item = SETTINGS[name]
            increment = item.increment / (10 if fine else 1)
            old = self.stock if name == "stock" else getattr(self.draft, name)
            value = round(old + (increment if action.endswith("+") else -increment), 4)
            value = min(item.maximum, max(item.minimum, value))
            if name == "stock":
                self.stock = int(value)
            else:
                if name == "num_ants":
                    value = int(value)
                self.draft = replace(self.draft, **{name: value})

    def edit(self, cell: Position, erase: bool = False) -> bool:
        """Paint only the initial map of the pending run, never live geometry."""
        draft = self.draft
        if draft is None or not self.paused:
            return False
        self.message = ""
        if not self.sim.environment.in_bounds(cell) or cell == draft.nest:
            self.message = "Choose an open cell away from the nest."
            return False
        tool = "erase" if erase else self.tool
        if tool == "erase":
            draft.obstacles = draft.obstacles.difference({cell})
            draft.food_sources.pop(cell, None)
        elif tool == "food":
            if cell in draft.obstacles:
                self.message = "Erase the wall before adding food."
                return False
            draft.food_sources[cell] = self.stock
        elif tool == "wall":
            if cell in draft.food_sources:
                self.message = "Erase the food before adding a wall."
                return False
            draft.obstacles = draft.obstacles.union({cell})
        return True
