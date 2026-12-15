"""Pygame event loop, display scaling and input routing."""

from time import perf_counter

import pygame as pg

from visualization.board import cell_at
from visualization.session import Session
from visualization.view import BG, MIN_SIZE, View

PLAY_KEYS = {
    pg.K_SPACE: "pause", pg.K_n: "step", pg.K_r: "reset", pg.K_e: "setup",
    pg.K_h: "heat", pg.K_a: "ants", pg.K_MINUS: "slower", pg.K_EQUALS: "faster",
    pg.K_PLUS: "faster", pg.K_KP_PLUS: "faster", pg.K_KP_MINUS: "slower",
}
SETUP_KEYS = {
    pg.K_1: "random", pg.K_2: "greedy", pg.K_3: "probabilistic",
    pg.K_o: "wall", pg.K_f: "food", pg.K_x: "erase", pg.K_ESCAPE: "cancel",
    pg.K_RETURN: "apply", pg.K_KP_ENTER: "apply",
}


class App:
    def __init__(self, screen: pg.Surface, session: Session):
        self.screen = screen
        self.session = session
        self.view = View()
        self.running = True
        self._drag = None
        self._canvas = None
        self._viewport = screen.get_rect()
        self.draw()

    def logical(self, position):
        rect = self._viewport
        width, height = self._logical_size
        return ((position[0]-rect.x)*width//rect.w, (position[1]-rect.y)*height//rect.h)

    def draw(self, fps=0.0, rate=0.0):
        bounds = self.screen.get_rect()
        if bounds.w < MIN_SIZE[0] or bounds.h < MIN_SIZE[1]:
            if self._canvas is None:
                self._canvas = pg.Surface(MIN_SIZE)
            canvas = self._canvas
            self._viewport = canvas.get_rect().fit(bounds)
            self._viewport.size = max(1, self._viewport.w), max(1, self._viewport.h)
        else:
            canvas = self.screen
            self._viewport = bounds
        self._logical_size = canvas.get_size()
        self.view.draw(canvas, self.session, self.logical(pg.mouse.get_pos()), fps, rate)
        if canvas is not self.screen:
            self.screen.fill(BG)
            self.screen.blit(pg.transform.smoothscale(canvas, self._viewport.size), self._viewport)

    def activate(self, action, fine=False):
        self._drag = None
        if self.session.draft is None:
            self.session.playback(action)
        else:
            self.session.configure(action, fine)
        # A mode transition changes the hit targets even before the next frame.
        if action in ("setup", "apply", "cancel"):
            self.draw()

    def handle(self, event: pg.event.Event):
        if event.type == pg.QUIT:
            self.running = False
        elif event.type == pg.KEYDOWN:
            keys = SETUP_KEYS if self.session.draft else PLAY_KEYS
            if event.key in keys:
                self.activate(keys[event.key])
        elif event.type == pg.VIDEORESIZE:
            self._drag = None
            self.draw()
        elif event.type in (pg.MOUSEBUTTONUP, pg.WINDOWFOCUSLOST):
            self._drag = None
        elif event.type == pg.MOUSEWHEEL and self.session.draft is not None:
            pos = self.logical(pg.mouse.get_pos())
            for name, row in self.view.adjusters.items():
                if row.collidepoint(pos):
                    fine = bool(pg.key.get_mods() & pg.KMOD_SHIFT)
                    for _ in range(abs(event.y)):
                        self.activate(name + ("+" if event.y > 0 else "-"), fine)
                    break
        elif event.type == pg.MOUSEBUTTONDOWN and event.button in (1, 3):
            pos = self.logical(event.pos)
            if event.button == 1:
                for action, rect in self.view.buttons.items():
                    if rect.collidepoint(pos):
                        self.activate(action, bool(pg.key.get_mods() & pg.KMOD_SHIFT))
                        return
            if self.session.draft is not None:
                self.paint(pos, event.button == 3)
        elif event.type == pg.MOUSEMOTION and self._drag is not None:
            if self.session.tool != "food" or self._drag[1]:
                self.paint(self.logical(event.pos), self._drag[1])

    def paint(self, pos, erase):
        cfg = self.session.config
        cell = cell_at(self.view.grid, pos, cfg.width, cfg.height)
        if cell is None:
            self._drag = None
            return
        if self._drag is None:
            self.session.edit(cell, erase)
        else:
            # Fill gaps between mouse events during rapid strokes.
            (x, y), _ = self._drag
            dx, dy = cell[0]-x, cell[1]-y
            length = max(abs(dx), abs(dy))
            for i in range(1, length+1):
                self.session.edit((x+round(dx*i/length), y+round(dy*i/length)), erase)
        self._drag = cell, erase

    def run(self, frames: int | None = None):
        clock = pg.time.Clock()
        start = sample = perf_counter()
        rate = fps = 0.0
        count = sample_frames = updates = sample_updates = 0
        while self.running and (frames is None or count < frames):
            elapsed_ms = clock.tick(60)
            before = self.session.sim.metrics.steps_completed
            self.session.advance(elapsed_ms, budget=0.010)
            updates += self.session.sim.metrics.steps_completed - before
            for event in pg.event.get():
                self.handle(event)
            self.draw(fps, rate)
            pg.display.flip()
            count += 1
            now = perf_counter()
            if now-sample >= 0.5:
                rate = (updates-sample_updates)/(now-sample)
                fps = (count-sample_frames)/(now-sample)
                sample, sample_frames, sample_updates = now, count, updates
        if frames is not None:
            elapsed = perf_counter()-start
            print(f"{pg.display.get_driver()} {self.screen.get_size()} | "
                  f"{count} frames in {elapsed:.3f} s | {count/elapsed:.2f} FPS | "
                  f"{updates} steps | {updates/elapsed:.2f} steps/s")
