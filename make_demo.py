"""Export a time-lapse and stills from the existing Pygame dashboard."""

import os
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame as pg
from PIL import Image

from simulation.config import SimulationConfig
from visualization.session import Session
from visualization.view import View

ASSETS = Path(__file__).resolve().parent / "assets"


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    pg.display.init()
    pg.font.init()
    try:
        screen = pg.display.set_mode((960, 700))
        view = View()
        session = Session(SimulationConfig(strategy="probabilistic", seed=42), paused=True)
        sim = session.sim
        frames, durations = [], []
        for step in range(3241):
            if step:
                sim.step()
            if step > 960:
                continue
            event = step in (sim.metrics.first_discovery_step, sim.metrics.first_delivery_step)
            first_deposit = sim.metrics.first_discovery_step == step - 1
            if step % 12 and not event and not first_deposit:
                continue
            # Offline snapshots have no live throughput. Keep the dashboard paused.
            view.draw(screen, session, (-1, -1))
            rgb = pg.image.tobytes(screen, "RGB")
            frame = Image.frombytes("RGB", screen.get_size(), rgb)
            frames.append(frame.quantize(colors=160, dither=Image.Dither.NONE))
            durations.append(600 if event or step == 960 else 100)

        frames[0].save(ASSETS / "foraging.gif", save_all=True, append_images=frames[1:],
                       loop=0, duration=durations, disposal=1)
        screen = pg.display.set_mode((1179, 865))
        view.draw(screen, session, (-1, -1))
        pg.image.save(screen, ASSETS / "colony.png")
        session.playback("setup")
        view.draw(screen, session, (-1, -1))
        pg.image.save(screen, ASSETS / "setup.png")
        print(f"{len(frames)} frames, {sum(durations)/1000:.1f} seconds. "
              f"Discovery {sim.metrics.first_discovery_step}, "
              f"delivery {sim.metrics.first_delivery_step}, "
              f"{sim.metrics.food_delivered} delivered by step 3240.")
    finally:
        pg.quit()


if __name__ == "__main__":
    main()
