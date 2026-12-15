"""Launch the SwarmLab interactive viewer."""

import argparse
import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame as pg

from simulation.config import STRATEGIES, SimulationConfig
from visualization.app import App
from visualization.session import SPEEDS, Session


def main() -> None:
    parser = argparse.ArgumentParser(description="Explore a seeded SwarmLab colony.")
    parser.add_argument("--strategy", choices=STRATEGIES, default="probabilistic")
    parser.add_argument("--ants", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--speed", type=int, choices=SPEEDS, default=60)
    parser.add_argument("--paused", action="store_true")
    parser.add_argument("--frames", type=int, help="Exit after this many frames and print measured rates")
    args = parser.parse_args()
    if args.frames is not None and args.frames < 1:
        parser.error("--frames must be positive")
    try:
        config = SimulationConfig(num_ants=args.ants, strategy=args.strategy, seed=args.seed)
        session = Session(config, args.speed, args.paused)
    except ValueError as exc:
        parser.error(str(exc))

    pg.display.init()
    pg.font.init()
    try:
        width, height = pg.display.get_desktop_sizes()[0]
        h = min(900, height-95, width-345)
        size = (max(640, h+314), max(480, h))
        pg.display.set_caption("SwarmLab   |   Foraging simulator")
        screen = pg.display.set_mode(size, pg.RESIZABLE)
        App(screen, session).run(args.frames)
    finally:
        pg.quit()


if __name__ == "__main__":
    main()
