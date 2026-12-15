"""Measurements for a single run, with event times in simulation steps."""

from dataclasses import dataclass, field


@dataclass(slots=True)
class Metrics:
    steps_completed: int = 0
    food_delivered: int = 0
    first_discovery_step: int | None = None
    first_delivery_step: int | None = None
    total_round_trip_length: int = 0
    # Wall time varies between otherwise identical runs.
    elapsed_seconds: float = field(default=0.0, compare=False)
    total_pheromone: float = 0.0
    max_pheromone: float = 0.0

    def record_discovery(self) -> None:
        if self.first_discovery_step is None:
            self.first_discovery_step = self.steps_completed

    def record_delivery(self, length: int) -> None:
        if self.first_delivery_step is None:
            self.first_delivery_step = self.steps_completed
        self.food_delivered += 1
        self.total_round_trip_length += length

    @property
    def completed_round_trips(self) -> int:
        # Each ant delivers exactly one unit per successful trip.
        return self.food_delivered

    @property
    def average_round_trip_length(self) -> float | None:
        if not self.completed_round_trips:
            return None
        return self.total_round_trip_length / self.completed_round_trips

    @property
    def steps_per_second(self) -> float:
        return self.steps_completed / self.elapsed_seconds if self.elapsed_seconds else 0.0
