"""Grid projection and data layers. All coordinates entering the engine are (x, y)."""

from functools import lru_cache
from math import atan2, cos, pi, sin

import numpy as np
import pygame as pg

from simulation.config import Position
from visualization.session import Session

GROUND = (12, 20, 31)
SEARCH = (196, 232, 246)
CARRY = (255, 178, 64)
NEST = (89, 206, 255)
FOOD = (172, 239, 107)
WALL = (123, 141, 163)
MUTED = (151, 169, 190)
# Equal swatch widths correspond to equal changes in log(1 + 30 * concentration).
STOPS = np.array([GROUND, (21, 52, 81), (35, 96, 148), (104, 91, 216),
                  (193, 99, 232), (255, 182, 218)])
PALETTE = np.stack([np.interp(np.linspace(0, 5, 256), np.arange(6), channel)
                    for channel in STOPS.T], axis=1).astype(np.uint8)


def heat_rgb(values: np.ndarray) -> np.ndarray:
    """Fixed scale from zero to five. No per-frame normalization or spatial blur."""
    intensity = np.log1p(30 * np.clip(values, 0, 5)) / np.log1p(150)
    return PALETTE[np.rint(255 * intensity).astype(np.uint8)]


def grid_rect(area: pg.Rect, width: int, height: int) -> pg.Rect:
    scale = min(area.w / width, area.h / height)
    rect = pg.Rect(0, 0, round(width * scale), round(height * scale))
    rect.center = area.center
    return rect


def cell_at(board: pg.Rect, point: Position, width: int, height: int) -> Position | None:
    if not board.collidepoint(point):
        return None
    return ((point[0] - board.x) * width // board.w,
            (point[1] - board.y) * height // board.h)


def marker(surface: pg.Surface, kind: str, center: Position, size: int) -> None:
    x, y = center
    if kind == "nest":
        for radius, color, line in ((size, NEST, 0), (size - 2, GROUND, 0),
                                    (max(2, size // 2), NEST, 0)):
            points = [(x + round(radius * sin(i * pi / 3)),
                       y + round(radius * cos(i * pi / 3))) for i in range(6)]
            pg.draw.polygon(surface, color, points, line)
    elif kind == "food":
        pg.draw.circle(surface, GROUND, center, size + 1)
        pg.draw.circle(surface, FOOD, center, size, 1)
        r = size - 2
        pg.draw.polygon(surface, FOOD, [(x, y-r), (x+r, y), (x, y+r), (x-r, y)])
    elif kind == "wall":
        pg.draw.rect(surface, WALL, (x-4, y-4, 9, 9), border_radius=2)
    else:
        pg.draw.circle(surface, CARRY if kind == "carry" else SEARCH, center, 4)


@lru_cache(maxsize=128)
def ant_sprite(size: int, carrying: bool, dx: int, dy: int) -> pg.Surface:
    """Draw a segmented silhouette once per size, direction and state."""
    large = pg.Surface((64, 64), pg.SRCALPHA)
    color = CARRY if carrying else SEARCH
    for shift, radius in ((-12, 11), (3, 7), (15, 8)):
        pg.draw.circle(large, GROUND, (32 + shift, 32), radius + 3)
    for sign in (-1, 1):
        for offset in (-12, 0, 12):
            pg.draw.line(large, color, (33, 32), (33 + offset, 32 + sign * 15), 4)
    for shift, radius in ((-12, 11), (3, 7), (15, 8)):
        pg.draw.circle(large, color, (32 + shift, 32), radius)
    if carrying:
        pg.draw.circle(large, (255, 237, 172), (55, 32), 7)
    turned = pg.transform.rotate(large, -atan2(dy, dx) * 180 / pi)
    side = round(size * turned.get_width() / 64)
    return pg.transform.smoothscale(turned, (side, side))


class Board:
    def __init__(self, font: pg.font.Font):
        self.font = font
        self._key = None
        self._heat: pg.Surface | None = None

    def _terrain(self, rect: pg.Rect, width: int, height: int, walls: frozenset) -> pg.Surface:
        key = rect.size, width, height, walls
        if key == self._key:
            return self._overlay
        self._key = key
        layer = pg.Surface(rect.size, pg.SRCALPHA)
        sx, sy = rect.w / width, rect.h / height
        for x in range(0, width, 10):
            px = round(x * sx)
            pg.draw.line(layer, (139, 165, 190, 27), (px, 0), (px, rect.h))
        for y in range(0, height, 10):
            py = round(y * sy)
            pg.draw.line(layer, (139, 165, 190, 27), (0, py), (rect.w, py))
            for x in range(0, width, 10):
                pg.draw.circle(layer, (153, 178, 201, 67), (round(x * sx), py), 1)
        for x, y in walls:
            tile = pg.Rect(round(x*sx), round(y*sy), round((x+1)*sx) - round(x*sx),
                           round((y+1)*sy) - round(y*sy))
            pg.draw.rect(layer, (48, 63, 81), tile)
            pg.draw.rect(layer, WALL, tile.inflate(-1, -1), border_radius=1)
        self._overlay = layer
        return layer

    def draw(self, target: pg.Surface, rect: pg.Rect, session: Session, hover: Position | None):
        sim = session.sim
        config = session.draft or session.config
        width, height = config.width, config.height
        sx, sy = rect.w / width, rect.h / height
        cell_size = min(sx, sy)

        def center(cell):
            return rect.x + int((cell[0]+0.5)*sx), rect.y + int((cell[1]+0.5)*sy)

        if session.draft is None and session.show_heat and sim.pheromones is not None:
            if self._heat is None or self._heat.get_size() != (width, height):
                self._heat = pg.Surface((width, height), depth=32)
            pg.surfarray.blit_array(self._heat, heat_rgb(sim.pheromones.values).swapaxes(0, 1))
            pg.transform.scale(self._heat, rect.size, target.subsurface(rect))
        else:
            target.fill(GROUND, rect)
        target.blit(self._terrain(rect, width, height, config.obstacles), rect)
        target.set_clip(rect)
        if session.draft is None and session.show_ants:
            sprites = []
            for ant in sim.ants:
                x, y = ant.position
                u, v = ant.path[-2] if len(ant.path) > 1 else (x - 1, y)
                direction = -1 if ant.carrying_food else 1
                size = min(22, max(9, round(1.5 * cell_size))) + 2 * ant.carrying_food
                sprite = ant_sprite(size, ant.carrying_food, (x-u)*direction, (y-v)*direction)
                sprites.append((sprite, sprite.get_rect(center=center(ant.position))))
            target.blits(sprites, doreturn=False)

        stocks = config.food_sources if session.draft else sim.environment.food
        # Dense maps use exact cell footprints and the hover readout. Avoid
        # covering one source with another source's quantity label.
        occupied = [pg.Rect(0, 0, 26, 26)]
        occupied[0].center = center(config.nest)
        dense = len(stocks) > 50
        for pos, quantity in stocks.items():
            x, y = center(pos)
            if dense or session.draft:
                tile = pg.Rect(0, 0, max(3, round(sx)), max(3, round(sy)))
                tile.center = x, y
                pg.draw.rect(target, FOOD if quantity else MUTED, tile, border_radius=1)
            elif quantity:
                marker(target, "food", (x, y), 10)
            else:
                pg.draw.circle(target, MUTED, (x, y), 7, 2)
            if not dense:
                occupied.append(pg.Rect(x-10, y-10, 21, 21))
        if not dense:
            self._labels(target, stocks, rect, center, occupied)
        if session.draft:
            tile = pg.Rect(0, 0, round(sx), round(sy))
            tile.center = center(config.nest)
            pg.draw.rect(target, NEST, tile)
        else:
            marker(target, "nest", center(config.nest), 12)
        if hover is not None:
            selection = pg.Rect(0, 0, max(4, round(sx)), max(4, round(sy)))
            selection.center = center(hover)
            pg.draw.rect(target, FOOD if session.draft else SEARCH, selection, 1)
        target.set_clip(None)
        pg.draw.rect(target, (50, 67, 85), rect, 1)

    def _labels(self, target, stocks, rect, center, occupied):
        for pos, quantity in stocks.items():
            x, y = center(pos)
            label = self.font.render(str(quantity), True, FOOD if quantity else MUTED)
            box = label.get_rect(midleft=(x + 17, y)).inflate(12, 5)
            if box.right >= rect.right or box.collidelist(occupied) >= 0:
                box.right = x - 12
            box.clamp_ip(rect)
            if box.collidelist(occupied) >= 0:
                continue
            occupied.append(box)
            pg.draw.rect(target, (20, 39, 39), box, border_radius=6)
            pg.draw.rect(target, (60, 92, 74), box, 1, border_radius=6)
            target.blit(label, label.get_rect(center=box.center))
