"""Responsive Pygame panels. Draw and hit-test controls using the same rectangles."""

from functools import lru_cache

import pygame as pg

from simulation.config import STRATEGIES
from visualization.board import (
    Board, CARRY, FOOD, MUTED, NEST, PALETTE, SEARCH, cell_at, grid_rect, marker,
)
from visualization.session import SETTINGS, SPEEDS, Session

BG = (9, 14, 22)
CARD = (19, 29, 42)
EDGE = (41, 55, 72)
CONTROL = (34, 47, 65)
WHITE = (238, 245, 251)
INK = (16, 34, 25)
DIM = (104, 123, 146)
MIN_SIZE = (916, 680)


@lru_cache(maxsize=48)
def font(size: int, weight: str = "normal") -> pg.font.Font:
    name = "consolas" if weight == "mono" else "segoeuisemibold"
    path = pg.font.match_font(name) or pg.font.match_font("dejavusans")
    if weight == "bold":
        path = pg.font.match_font("segoeui", bold=True) or path
    return pg.font.Font(path, size if path else size + 5)


@lru_cache(maxsize=512)
def glyph(text, color, size, weight):
    return font(size, weight).render(text, True, color)


def split(rect, count, index, gap=8):
    width = (rect.w - (count-1)*gap) / count
    return pg.Rect(rect.x + round(index*(width+gap)), rect.y, round(width), rect.h)


class View:
    def __init__(self):
        self.board = Board(font(13, "bold"))
        self.buttons: dict[str, pg.Rect] = {}
        self.adjusters: dict[str, pg.Rect] = {}
        self.ramp = pg.surfarray.make_surface(PALETTE[:, None, :])

    def text(self, text, x, y, color=WHITE, size=15, align="left", weight="normal"):
        image = glyph(str(text), color, size, weight)
        dest = image.get_rect(centery=round(y))
        setattr(dest, align, round(x))
        self.surface.blit(image, dest)

    def panel(self, rect):
        pg.draw.rect(self.surface, CARD, rect, border_radius=13)
        pg.draw.rect(self.surface, EDGE, rect, 1, border_radius=13)

    def button(self, box, action, text, key="", primary=False, enabled=True, selected=False):
        if enabled:
            self.buttons[action] = box
        bg = FOOD if primary else (40, 65, 59) if selected else CONTROL
        fg = INK if primary else FOOD if selected else WHITE
        if not enabled:
            bg, fg = (26, 37, 52), DIM
        elif box.collidepoint(self.mouse):
            bg = tuple(min(255, v + 14) for v in bg)
        pg.draw.rect(self.surface, bg, box, border_radius=7)
        if selected:
            pg.draw.rect(self.surface, (94, 146, 91), box, 1, border_radius=7)
        if key:
            key_width = max(18, font(12, "mono").size(key)[0]+8)
            badge = pg.Rect(0, 0, key_width, 19)
            badge.midright = (box.right-7, box.centery)
            pg.draw.rect(self.surface, (142, 201, 92) if primary and enabled else CARD,
                         badge, border_radius=4)
            self.text(key, badge.centerx, box.centery, INK if primary and enabled else MUTED,
                      12, "centerx", "mono")
            self.text(text, (box.left+badge.left)//2, box.centery, fg, 14, "centerx")
        else:
            self.text(text, box.centerx, box.centery, fg, 14, "centerx")

    def draw(self, surface, session: Session, mouse, fps=0.0, steps_per_second=0.0):
        self.surface, self.mouse = surface, mouse
        self.buttons.clear()
        self.adjusters.clear()
        w, h = surface.get_size()
        surface.fill(BG)
        self.large = h >= 775
        sidebar = min(424, max(376, w // 3))
        height = min(1050, h-92, max(588, w-sidebar+12))
        span = min(w-36, height-48+sidebar)
        start = (w-span)//2
        top = (h-height+56)//2
        side = pg.Rect(start+span-sidebar, top, sidebar, height)
        field = pg.Rect(start, top, span-sidebar-18, height-66)
        config = session.config
        self.grid = grid_rect(field, config.width, config.height)
        hover = cell_at(self.grid, mouse, config.width, config.height)
        self.header(session, start, top-39, side.right, fps, steps_per_second)
        self.board.draw(surface, self.grid, session, hover)
        self.legend(session, field, hover)
        if session.draft is not None:
            self.setup(session, side)
        else:
            summary = pg.Rect(side.x, top, sidebar, round(height*0.44))
            controls = pg.Rect(side.x, summary.bottom+12, sidebar, round(height*0.275))
            settings = pg.Rect(side.x, controls.bottom+12, sidebar, side.bottom-controls.bottom-12)
            self.statistics(session, summary)
            self.controls(session, controls)
            self.configuration(session, settings)

    def header(self, s, left, y, right, fps, rate):
        # Three linked nodes in the shape of an ant's head and antennae.
        for sign in (-1, 1):
            x = left + 16 + sign*12
            pg.draw.line(self.surface, FOOD, (left+16, y+2), (x, y-11), 2)
            pg.draw.circle(self.surface, FOOD, (x, y-11), 4)
        pg.draw.circle(self.surface, FOOD, (left+16, y+6), 10)
        pg.draw.circle(self.surface, BG, (left+16, y+6), 4)
        self.text("SwarmLab", left+44, y-1, WHITE, 25, weight="bold")
        pg.draw.line(self.surface, EDGE, (left+185, y-11), (left+185, y+12))
        self.text("Foraging simulator", left+202, y+1, MUTED, 15)
        status = "Setup" if s.draft else "Complete" if s.finished else "Paused" if s.paused else "Running"
        color = CARRY if s.paused else FOOD
        box = pg.Rect(right-316, y-14, 110, 29)
        pg.draw.rect(self.surface, (44, 39, 31) if s.paused else (28, 46, 38), box, border_radius=14)
        pg.draw.circle(self.surface, color, (box.x+16, y), 4)
        self.text(status, box.x+29, y, color, 14)
        self.text(f"{0 if s.paused else rate:.0f} steps/s", right-93, y, WHITE, 15, "right", "mono")
        self.text(f"{fps:.0f} FPS", right, y, MUTED, 15, "right", "mono")

    def legend(self, s, field, hover):
        x, y = field.x, field.bottom+20
        for index, (kind, label) in enumerate((
            ("search", "Searching"), ("carry", "Returning"), ("nest", "Nest"),
            ("food", "Food"), ("wall", "Obstacle"),
        )):
            px = x+8+round(index*(field.w-94)/4)
            marker(self.surface, kind, (px, y), 7)
            self.text(label, px+13, y, MUTED, 13)
        y += 32
        self.text("Pheromone", x, y, MUTED, 13)
        self.text("0", x+84, y, MUTED, 13, weight="mono")
        self.surface.blit(pg.transform.scale(self.ramp, (94, 9)), (x+99, y-4))
        self.text("5+", x+202, y, MUTED, 13, weight="mono")
        info = f"{s.config.width} x {s.config.height} grid"
        if hover is not None:
            u, v = hover
            info = f"({u}, {v})"
            if s.draft:
                stock = s.draft.food_sources.get(hover)
                info += f"  Food {stock}" if stock is not None else "  " + s.tool.title()
            else:
                field_data = s.sim.pheromones
                value = field_data.values[v, u] if field_data else 0
                count = sum(ant.position == hover for ant in s.sim.ants)
                stock = s.sim.environment.food.get(hover)
                info += f"  Food {stock}" if stock is not None else f"  Ants {count}"
                info += f"  P {value:.3g}"
        self.text(info, field.right, y, MUTED, 13, "right", "mono")

    def statistics(self, s, rect):
        self.panel(rect)
        x, right, w = rect.left+19, rect.right-19, rect.width-38
        def row(fraction):
            return rect.y + round(rect.h*fraction)
        m = s.sim.metrics
        carried = sum(ant.carrying_food for ant in s.sim.ants)
        searching = len(s.sim.ants)-carried
        self.text("Colony", x, row(.095), WHITE, 19, weight="bold")
        self.text(s.config.strategy.title(), right, row(.095), FOOD, 16, "right")
        self.text(f"Step  {m.steps_completed:,} / {s.config.steps:,}", x, row(.211), WHITE, 15)
        self.text(f"Seed {s.config.seed}", right, row(.211), MUTED, 14, "right", "mono")
        pg.draw.rect(self.surface, EDGE, (x, row(.28), w, 4), border_radius=2)
        fraction = m.steps_completed / max(1, s.config.steps)
        pg.draw.rect(self.surface, FOOD, (x, row(.28), round(w*fraction), 4), border_radius=2)
        food_stats = (("Delivered", m.food_delivered, FOOD), ("In transit", carried, CARRY),
                      ("Remaining", sum(s.sim.environment.food.values()), WHITE))
        for i, (title, value, color) in enumerate(food_stats):
            px = x+round(i*(w+18)/3)
            self.text(title, px, row(.365), MUTED, 14)
            self.text(f"{value:,}", px, row(.465), color, 27 if self.large else 23, weight="bold")
        for index, (title, count, color) in enumerate((
            ("Searching", searching, SEARCH), ("Returning", carried, CARRY),
        )):
            px = x+index*(w//2+9)
            pg.draw.circle(self.surface, color, (px+4, row(.60)), 4)
            self.text(title, px+15, row(.60), MUTED, 14)
            self.text(count, px+w//2-9, row(.60), color, 15, "right", "mono")
        pg.draw.line(self.surface, EDGE, (x, row(.67)), (right, row(.67)))
        avg = m.average_round_trip_length
        for i, (label, value) in enumerate((
            ("Avg. round trip", "N/A" if avg is None else f"{avg:,.1f} moves"),
            ("Pheromone total", f"{m.total_pheromone:.4g}"),
            ("Pheromone peak", f"{m.max_pheromone:.4g}"),
        )):
            py = row(.74+i*.096)
            self.text(label, x, py, MUTED, 14)
            self.text(value, right, py, WHITE, 15, "right", "mono")

    def controls(self, s, rect):
        self.panel(rect)
        x, y, w, h = rect.x+18, rect.y, rect.w-36, rect.h
        self.text("Playback", x, y+round(h*.145), WHITE, 17, weight="bold")
        self.text("Live controls", x+w, y+round(h*.145), MUTED, 13, "right")
        line = pg.Rect(x, y+round(.27*h), w, round(h*.19))
        self.button(pg.Rect(x, line.y, w-212, line.h), "pause",
                    "Resume" if s.paused else "Pause", "Space", primary=True, enabled=not s.finished)
        self.button(pg.Rect(x+w-204, line.y, 98, line.h), "step", "Step", "N", enabled=not s.finished)
        self.button(pg.Rect(x+w-98, line.y, 98, line.h), "reset", "Reset", "R")
        mid = y+round(.62*h)
        self.text("Target speed", x, mid, MUTED, 14)
        self.button(pg.Rect(x+w-175, mid-13, 30, 26), "slower", "-", enabled=s.speed > SPEEDS[0])
        self.text(f"{s.speed} steps/s", x+w-87, mid, WHITE, 15, "centerx", "mono")
        self.button(pg.Rect(x+w-30, mid-13, 30, 26), "faster", "+", enabled=s.speed < SPEEDS[-1])
        for i, (name, label, key, state) in enumerate((
            ("heat", "Heatmap", "H", s.show_heat), ("ants", "Ants", "A", s.show_ants)
        )):
            box = split(pg.Rect(x, y+round(.77*h), w, round(.16*h)), 2, i, 20)
            enabled = name != "heat" or s.sim.pheromones is not None
            if enabled:
                self.buttons[name] = box
            else:
                label, key, state = "No trail field", "", False
            self.text(label, box.x, box.centery, WHITE if enabled else DIM, 14)
            self.text(key, box.x+72, box.centery, MUTED, 13, weight="mono")
            switch = pg.Rect(box.right-34, box.centery-9, 34, 18)
            pg.draw.rect(self.surface, FOOD if state else EDGE, switch, border_radius=9)
            pg.draw.circle(self.surface, INK if state else MUTED,
                           (switch.x+(25 if state else 9), box.centery), 6)

    def configuration(self, s, rect):
        self.panel(rect)
        x, y, w, h = rect.x+18, rect.y, rect.w-36, rect.h
        self.text("Configuration", x, y+round(h*.19), WHITE, 17, weight="bold")
        self.button(pg.Rect(x+w-104, y+round(h*.19)-15, 104, 30), "setup", "Setup", "E")
        self.text("Map and parameter edits require a reset.", x, y+round(h*.39), MUTED, 13)
        cfg = s.config
        pairs = (("Ants", cfg.num_ants), ("Alpha", cfg.alpha), ("Deposit", cfg.pheromone_deposit),
                 ("Evaporation", cfg.evaporation_rate), ("Diffusion", cfg.diffusion_coefficient))
        for i, (name, value) in enumerate(pairs):
            px = x+round(i*(w+14)/5)
            self.text(name, px, y+round(h*.64), MUTED, 12)
            self.text(f"{value:g}", px, y+round(h*.81), WHITE, 15, weight="mono")

    def setup(self, s, side):
        cfg = s.draft
        x, w = side.x+18, side.w-36
        top = pg.Rect(side.x, side.y, side.w, round(side.h*.54))
        self.panel(top)
        self.text("Run setup", x, top.y+26, WHITE, 19, weight="bold")
        self.text("Reset required", x+w, top.y+26, CARRY, 14, "right")
        self.text("Search strategy", x, top.y+58, MUTED, 14)
        line = pg.Rect(x, top.y+75, w, 34)
        for i, name in enumerate(STRATEGIES):
            box = (pg.Rect(x, line.y, 96, 34), pg.Rect(x+103, line.y, 96, 34),
                   pg.Rect(x+206, line.y, w-206, 34))[i]
            self.button(box, name, name.title(), str(i+1), selected=name == cfg.strategy)
        for i, name in enumerate(SETTINGS):
            if name == "stock":
                continue
            self.adjuster(s, name, x, line.bottom+round((i+0.5)*(top.height-145)/5), w)
        self.text("Scroll or click to adjust. Hold Shift for fine changes.",
                  x, top.bottom-21, MUTED, 12)
        bottom = pg.Rect(side.x, top.bottom+12, side.w, side.bottom-top.bottom-12)
        self.panel(bottom)
        self.text("Map editor", x, bottom.y+26, WHITE, 18, weight="bold")
        self.text("Initial stock", x+w, bottom.y+26, MUTED, 13, "right")
        line = pg.Rect(x, bottom.y+51, w, 32)
        for i, (tool, key) in enumerate((("wall", "O"), ("food", "F"), ("erase", "X"))):
            self.button(split(line, 3, i), tool, tool.title(), key, selected=tool == s.tool)
        self.adjuster(s, "stock", x, bottom.y+round(bottom.height*.45), w)
        self.text("Paint walls or click to set food. Right-click erases.",
                  x, bottom.y+round(bottom.height*.60), MUTED, 13)
        self.text(s.message or "Apply replaces the run and pauses at step 0.",
                  x, bottom.y+round(bottom.height*.71), CARRY if s.message else MUTED, 13)
        self.button(pg.Rect(x, bottom.bottom-54, 116, 36), "cancel", "Cancel", "Esc")
        self.button(pg.Rect(x+125, bottom.bottom-54, w-125, 36),
                    "apply", "Apply & reset", "Enter", primary=True)

    def adjuster(self, s, name, x, y, w):
        enabled = s.enabled(name)
        if enabled:
            self.adjusters[name] = pg.Rect(x, y-15, w, 30)
        item = SETTINGS[name]
        value = s.stock if name == "stock" else getattr(s.draft, name)
        self.text(item.label, x, y, WHITE if enabled else DIM, 14)
        self.button(pg.Rect(x+w-161, y-14, 31, 28), name+"-", "-", enabled=enabled and value > item.minimum)
        self.text(f"{value:g}", x+w-80, y, WHITE if enabled else DIM, 15, "centerx", "mono")
        self.button(pg.Rect(x+w-31, y-14, 31, 28), name+"+", "+", enabled=enabled and value < item.maximum)
