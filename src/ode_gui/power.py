"""The power sheet: Power off, Restart, Sleep and Log out, as big round
buttons over a dimmed screen. Power off, Restart and Log out ask first;
Sleep loses nothing, so it runs at once."""
import pygame

from ODE import confirm

from . import ui

# action, label, symbol, question (None = no question)
ACTIONS = [
    ("poweroff", "Power off", "power",
     ("Power off?", "The computer turns off. Unsaved work in open apps is lost.")),
    ("reboot", "Restart", "restart",
     ("Restart?", "The computer restarts. Unsaved work in open apps is lost.")),
    ("suspend", "Sleep", "sleep", None),
    ("logout", "Log out", "logout",
     ("Log out?", "Every open app is closed and the session ends.")),
]


def ask(shell, action):
    """Ask before an action that loses work, then run it."""
    for key, label, _sym, question in ACTIONS:
        if key == action:
            if question is None:
                return shell.power(action)
            title, text = question
            return confirm(title, text, on_result=lambda ok: ok and shell.power(action),
                           yes=label, no="Cancel", danger=True)
    raise ValueError(action)


class PowerLayer(ui.Layer):

    DURATION = 0.18

    def __init__(self, shell):
        super().__init__(shell)
        self.hover = None
        self._down = None

    def card_rect(self):
        area = self.shell.work_area()
        cols = 4 if area.w >= ui.px(520) else 2
        w = min(area.w - 32, cols * ui.px(118) + ui.px(48))
        rows = (len(ACTIONS) + cols - 1) // cols
        h = ui.px(76) + rows * ui.px(132) + ui.px(72)
        r = pygame.Rect(0, 0, w, h)
        r.center = area.center
        return r

    def button_rects(self):
        c = self.card_rect()
        cols = 4 if c.w >= 4 * ui.px(118) else 2
        cell = (c.w - ui.px(48)) // cols
        d = ui.px(76)
        out = []
        for i, a in enumerate(ACTIONS):
            cx = c.x + ui.px(24) + (i % cols) * cell + cell // 2
            y = c.y + ui.px(72) + (i // cols) * ui.px(132)
            out.append((a[0], pygame.Rect(cx - d // 2, y, d, d)))
        return out

    def cancel_rect(self):
        c = self.card_rect()
        w, h = ui.px(140), ui.px(44)
        return pygame.Rect(c.centerx - w // 2, c.bottom - h - ui.px(18), w, h)

    def hit(self, pos):
        for key, r in self.button_rects():
            if r.inflate(ui.px(20), ui.px(40)).move(0, ui.px(16)).collidepoint(pos):
                return key
        if self.cancel_rect().collidepoint(pos):
            return "cancel"
        return None

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.close()
        elif e.type == pygame.MOUSEMOTION:
            self.hover = self.hit(e.pos)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if not self.card_rect().collidepoint(e.pos):
                self.close()
                return True
            self._down = self.hit(e.pos)
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            k, self._down = self._down, None
            if k is not None and self.hit(e.pos) == k:
                self.choose(k)
        return True

    def choose(self, key):
        self.close()
        if key != "cancel":
            ask(self.shell, key)

    def draw(self, surface):
        kk = self.k.value
        if kk <= 0.002:
            return
        t = ui.th()
        ui.dim(surface, kk)
        c = self.card_rect()
        s = 0.94 + 0.06 * kk
        shown = pygame.Rect(0, 0, int(c.w * s), int(c.h * s))
        shown.center = c.center
        if sum(t["bg"]) < 380:
            ui.shadow(surface, shown, ui.px(28), size=18)
        ui.box(surface, t["surface"], shown, ui.px(28))
        if kk < 0.97:
            return
        ui.text(surface, "Power", t["font_size"] + 4, t["text"], (c.centerx, c.y + ui.px(22)), "midtop", bold=True)
        for (key, label, sym, _q), (_k, r) in zip(ACTIONS, self.button_rects()):
            hov = self.hover == key
            if key == "poweroff":
                bg = t["danger"] if hov else ui.mix(t["surface_alt"], t["danger"], 0.35)
                fg = (255, 255, 255)
            else:
                bg = t["accent"] if hov else t["surface_alt"]
                fg = t["accent_text"] if hov else t["text"]
            pygame.draw.circle(surface, bg, r.center, r.w // 2)
            ui.symbol(surface, sym, r.inflate(-ui.px(40), -ui.px(40)), fg, width=2.2)
            ui.text(surface, label, t["small_font_size"], t["text"], (r.centerx, r.bottom + ui.px(10)), "midtop")
        cr = self.cancel_rect()
        hov = self.hover == "cancel"
        ui.box(surface, t["surface_hover"] if hov else t["surface_alt"], cr, cr.h // 2)
        ui.text(surface, "Cancel", t["small_font_size"], t["text"], cr.center, "center")
