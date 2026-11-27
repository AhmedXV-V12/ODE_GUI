"""The top panel. Pull down from the status bar (or press F4) for the
quick settings and the latest notifications; pull down again for the
full list. Power off and Restart always ask first."""
import time

import pygame

from ODE import ODE, confirm, icons

from . import ui
from .home import clock_text, date_text


def ago(when, now=None):
    s = max(0, int((now or time.time()) - when))
    if s < 60:
        return "now"
    if s < 3600:
        return "%d min" % (s // 60)
    if s < 86400:
        return "%d h" % (s // 3600)
    return time.strftime("%d %b", time.localtime(when))


class PanelLayer(ui.Layer):
    """k: 0 closed, 1 quick settings + a few notifications, 2 everything."""

    DURATION = 0.26
    COMPACT_CARDS = 2

    def __init__(self, shell):
        super().__init__(shell)
        self.drag = ui.Drag()
        self._p0 = 0.0
        self.scroll = 0
        self.hover = None

    @property
    def stage(self):
        return int(round(self.k.target))

    def open(self, stage=1):
        self.k.to(max(1, min(2, stage)))
        if stage < 2:
            self.scroll = 0
        self.shell.layers_changed()

    def start_pull(self, pos):
        self.drag.begin(pos)
        self._p0 = self.p_for_height(pos[1])
        self.k.set(max(0.001, self._p0))
        self.shell.layers_changed()

    # -- geometry ------------------------------------------------------------
    def pw(self):
        return min(self.rect.w, ui.px(780))

    def px0(self):
        return (self.rect.w - self.pw()) // 2

    def pad(self):
        return ui.px(20)

    def tiles(self):
        cfg = self.shell.cfg
        return [("settings", "Settings", "settings", False),
                ("theme", "Dark theme", "dot", cfg.get("theme") != "light"),
                ("usage", "Usage widget", "info", bool(cfg.get("usage_widget"))),
                ("fullscreen", "Full screen", "up", bool(cfg.get("fullscreen")))]

    def tile_cols(self):
        return max(1, min(4, (self.pw() - 2 * self.pad()) // ui.px(160)))

    def tile_rects(self):
        cols = self.tile_cols()
        gap = ui.px(10)
        w = (self.pw() - 2 * self.pad() - gap * (cols - 1)) // cols
        h = ui.px(56)
        y0 = ui.px(104)
        out = []
        for i, tl in enumerate(self.tiles()):
            out.append((tl, pygame.Rect(self.px0() + self.pad() + (i % cols) * (w + gap),
                                        y0 + (i // cols) * (h + gap), w, h)))
        return out

    def header_buttons(self):
        s = ui.px(46)
        right = self.px0() + self.pw() - self.pad()
        power = pygame.Rect(right - s, ui.px(20), s, s)
        gear = pygame.Rect(power.x - s - ui.px(10), ui.px(20), s, s)
        return gear, power

    def notif_head_y(self):
        rows = (len(self.tiles()) + self.tile_cols() - 1) // self.tile_cols()
        return ui.px(104) + rows * (ui.px(56) + ui.px(10)) + ui.px(12)

    def clear_rect(self):
        w, h = ui.px(110), ui.px(36)
        return pygame.Rect(self.px0() + self.pw() - self.pad() - w, self.notif_head_y(), w, h)

    def card_h(self):
        return ui.px(86)

    def cards_top(self):
        return self.notif_head_y() + ui.px(48)

    def compact_h(self):
        n = min(self.COMPACT_CARDS, len(self.shell.notes))
        body = n * (self.card_h() + ui.px(8)) if n else ui.px(56)
        return self.cards_top() + body + ui.px(40)

    def full_h(self):
        return max(self.compact_h(), self.rect.h)

    def height(self, p):
        if p <= 1:
            return int(p * self.compact_h())
        return int(self.compact_h() + (p - 1) * (self.full_h() - self.compact_h()))

    def p_for_height(self, h):
        c = self.compact_h()
        if h <= c:
            return max(0.0, h / float(max(1, c)))
        return min(2.0, 1 + (h - c) / float(max(1, self.full_h() - c)))

    def panel_rect(self, shown=False):
        p = self.k.value if shown else self.k.target
        return pygame.Rect(self.px0(), 0, self.pw(), self.height(p))

    def cards_area(self, p=None):
        p = self.k.target if p is None else p
        bottom = self.height(p) - ui.px(40)
        return pygame.Rect(self.px0() + self.pad(), self.cards_top(), self.pw() - 2 * self.pad(),
                           max(0, bottom - self.cards_top()))

    def visible_cards(self):
        items = self.shell.notes.items
        if self.stage < 2:
            return items[:self.COMPACT_CARDS]
        return items

    def card_rect(self, i):
        a = self.cards_area()
        return pygame.Rect(a.x, a.y + i * (self.card_h() + ui.px(8)) - self.scroll, a.w, self.card_h())

    def card_close_rect(self, i):
        r = self.card_rect(i)
        s = ui.px(30)
        return pygame.Rect(r.right - s - ui.px(10), r.y + ui.px(10), s, s)

    def max_scroll(self):
        n = len(self.visible_cards())
        total = n * (self.card_h() + ui.px(8))
        return max(0, total - self.cards_area().h)

    def handle_rect(self):
        r = self.panel_rect()
        return pygame.Rect(r.x, r.bottom - ui.px(36), r.w, ui.px(36))

    # -- actions -------------------------------------------------------------
    def tile_action(self, key):
        sh = self.shell
        cfg = sh.cfg
        if key == "settings":
            sh.open_settings()
        elif key == "theme":
            cfg["theme"] = "light" if cfg.get("theme") != "light" else "dark"
            sh.apply_settings("theme")
        elif key == "usage":
            cfg["usage_widget"] = not cfg.get("usage_widget")
            sh.apply_settings("usage_widget")
        elif key == "fullscreen":
            cfg["fullscreen"] = not cfg.get("fullscreen")
            sh.apply_settings("fullscreen")

    def power_menu(self, pos):
        ODE().overlays.context_menu([("Restart", lambda: self.ask_power("reboot")),
                                     ("Power off", lambda: self.ask_power("poweroff"))], pos)

    def ask_power(self, action):
        if action == "poweroff":
            title, text, yes = "Power off?", "The computer turns off. Unsaved work in open apps is lost.", "Power off"
        else:
            title, text, yes = "Restart?", "The computer restarts. Unsaved work in open apps is lost.", "Restart"
        return confirm(title, text, on_result=lambda ok: ok and self.shell.power(action),
                       yes=yes, no="Cancel", danger=True)

    # -- events --------------------------------------------------------------
    def handle_event(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.close()
            elif e.key == pygame.K_DOWN:
                self.open(2)
            elif e.key == pygame.K_UP:
                if self.stage >= 2:
                    self.open(1)
                else:
                    self.close()
            return True
        if e.type == pygame.MOUSEWHEEL:
            if self.stage >= 2:
                self.scroll = max(0, min(self.max_scroll(), self.scroll - e.y * ui.px(70)))
            elif e.y < 0:
                self.open(2)
            elif e.y > 0:
                self.close()
            return True
        if e.type == pygame.MOUSEMOTION:
            self.hover = self._hit(e.pos)
            if self.drag.active:
                self.drag.move(e.pos)
                if self.drag.moved:
                    h = self.height(self._p0) + self.drag.dy
                    self.k.set(max(0.001, self.p_for_height(h)))
            return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if not self.panel_rect().collidepoint(e.pos):
                self.close()
                return True
            hit = self._hit(e.pos)
            if hit is not None:
                self._press = hit
                return True
            self.drag.begin(e.pos)
            self._p0 = self.k.target
            return True
        if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            press, self._press = getattr(self, "_press", None), None
            if press is not None:
                if self._hit(e.pos) == press:
                    self._do(press, e.pos)
                return True
            if self.drag.active:
                self._release()
            return True
        return True

    def _release(self):
        dy, moved = self.drag.dy, self.drag.moved
        s0 = int(round(self._p0))
        self.drag.end()
        p = self.p_for_height(self.height(self._p0) + dy)
        if not moved:
            if s0 == 0:
                self.open(1)            # a click on the status bar
            else:
                self.k.to(s0)
                self.shell.layers_changed()
            return
        if s0 == 0:
            new = 2 if p > 1.35 else (1 if dy > ui.px(40) else 0)
        elif dy > ui.px(50):
            new = min(2, s0 + 1) if p > s0 else s0
        elif dy < -ui.px(50):
            new = 0 if p < 0.5 else s0 - 1
        else:
            new = s0
        if new:
            self.open(new)
        else:
            self.k.to(0)
            self.shell.layers_changed()

    def _hit(self, pos):
        gear, power = self.header_buttons()
        if power.collidepoint(pos):
            return ("power",)
        if gear.collidepoint(pos):
            return ("gear",)
        for (key, _l, _i, _on), r in self.tile_rects():
            if r.collidepoint(pos):
                return ("tile", key)
        if len(self.shell.notes) and self.clear_rect().collidepoint(pos):
            return ("clear",)
        area = self.cards_area()
        if area.collidepoint(pos):
            for i, n in enumerate(self.visible_cards()):
                if self.card_close_rect(i).collidepoint(pos):
                    return ("dismiss", n.id)
        return None

    def _do(self, hit, pos):
        sh = self.shell
        if hit[0] == "power":
            gear, power = self.header_buttons()
            self.power_menu((power.right - ui.px(170), power.bottom + 6))
        elif hit[0] == "gear":
            sh.open_settings()
        elif hit[0] == "tile":
            self.tile_action(hit[1])
        elif hit[0] == "clear":
            sh.notes.clear()
            self.scroll = 0
        elif hit[0] == "dismiss":
            sh.notes.remove(hit[1])
            self.scroll = min(self.scroll, self.max_scroll())

    # -- drawing -------------------------------------------------------------
    def draw(self, surface):
        kk = self.k.value
        if kk <= 0.002:
            return
        t = ui.th()
        ui.dim(surface, min(1.0, kk) * 0.9)
        pr = self.panel_rect(shown=True)
        if pr.h <= 0:
            return
        if sum(t["bg"]) < 380:
            ui.shadow(surface, pr, ui.px(30), size=18)
        surf_col = t["surface"] if sum(t["bg"]) > 380 else ui.mix(t["bg"], t["surface"], 0.65)
        pygame.draw.rect(surface, surf_col, pr, border_bottom_left_radius=ui.px(30),
                         border_bottom_right_radius=ui.px(30))
        old = surface.get_clip()
        surface.set_clip(pr.clip(old) if old else pr)
        self._draw_body(surface, t, surf_col)
        surface.set_clip(old)

    def _draw_body(self, surface, t, surf_col):
        cfg = self.shell.cfg
        x = self.px0() + self.pad()
        ui.text(surface, clock_text(cfg.get("clock_24h", True)), t["font_size"] + 12, t["text"],
                (x, ui.px(16)), bold=True)
        ui.text(surface, date_text(), t["small_font_size"], t["text_muted"], (x, ui.px(16) + t["font_size"] + 18))
        gear, power = self.header_buttons()
        for name, r in (("gear", gear), ("power", power)):
            hov = self.hover == (name,)
            ui.box(surface, t["surface_hover"] if hov else t["surface_alt"], r, r.h // 2)
            if name == "gear":
                icons.draw(surface, "settings", r.inflate(-ui.px(22), -ui.px(22)), t["text"])
            else:
                _power_icon(surface, r.inflate(-ui.px(22), -ui.px(22)), t["danger"] if hov else t["text"])
        for (key, label, ic, on), r in self.tile_rects():
            hov = self.hover == ("tile", key)
            bg = t["accent"] if on else (t["surface_hover"] if hov else t["surface_alt"])
            fg = t["accent_text"] if on else t["text"]
            ui.box(surface, bg, r, r.h // 2)
            if on and hov:
                ui.box(surface, (255, 255, 255), r, r.h // 2, alpha=24)
            ir = pygame.Rect(r.x + ui.px(16), r.centery - ui.px(11), ui.px(22), ui.px(22))
            icons.draw(surface, ic, ir, fg)
            ui.text(surface, ui.ellipsize(label, t["small_font_size"], r.w - ui.px(58)), t["small_font_size"], fg,
                    (ir.right + ui.px(10), r.centery), "midleft")
        # notifications
        n = len(self.shell.notes)
        hy = self.notif_head_y()
        ui.text(surface, "Notifications" + (" · %d" % n if n else ""), t["font_size"], t["text"],
                (x, hy + ui.px(6)), bold=True)
        if n:
            cr = self.clear_rect()
            hov = self.hover == ("clear",)
            ui.box(surface, t["surface_hover"] if hov else t["surface_alt"], cr, cr.h // 2)
            ui.text(surface, "Clear all", t["small_font_size"], t["text"], cr.center, "center")
        area = self.cards_area(p=self.k.value)
        old = surface.get_clip()
        surface.set_clip(area.clip(old) if old else area)
        if not n:
            ui.text(surface, "No notifications", t["font_size"] - 2, t["text_muted"],
                    (area.centerx, area.y + ui.px(14)), "midtop")
        now = time.time()
        for i, item in enumerate(self.visible_cards()):
            r = self.card_rect(i)
            if r.bottom < area.y or r.y > area.bottom:
                continue
            ui.box(surface, t["bg"] if sum(t["bg"]) < 380 else t["surface_alt"], r, ui.px(18), alpha=200)
            fs = t["small_font_size"]
            ui.text(surface, item.app + " · " + ago(item.time, now), fs - 2, t["text_muted"],
                    (r.x + ui.px(16), r.y + ui.px(12)))
            ui.text(surface, ui.ellipsize(item.title, fs + 2, r.w - ui.px(70), bold=True), fs + 2, t["text"],
                    (r.x + ui.px(16), r.y + ui.px(33)), bold=True)
            if item.text:
                ui.text(surface, ui.ellipsize(item.text, fs - 1, r.w - ui.px(70)), fs - 1, t["text_muted"],
                        (r.x + ui.px(16), r.y + ui.px(59)))
            c = self.card_close_rect(i)
            hov = self.hover == ("dismiss", item.id)
            if hov:
                ui.box(surface, t["surface_hover"], c, c.h // 2)
            icons.draw(surface, "close", c.inflate(-ui.px(12), -ui.px(12)), t["text_muted"] if not hov else t["text"])
        surface.set_clip(old)
        # handle and "more" hint
        pr = self.panel_rect(shown=True)
        hb = pygame.Rect(0, 0, ui.px(46), 5)
        hb.midbottom = (pr.centerx, pr.bottom - ui.px(12))
        ui.box(surface, t["text_muted"], hb, 3, alpha=170)
        more = n - self.COMPACT_CARDS
        if self.stage < 2 and more > 0:
            ui.text(surface, "%d more – pull down" % more, t["small_font_size"] - 2, t["text_muted"],
                    (pr.centerx, hb.y - ui.px(8)), "midbottom")


def _power_icon(surface, rect, color):
    import math
    r = pygame.Rect(rect)
    pygame.draw.arc(surface, color, r.inflate(-2, -2), math.radians(125), math.radians(415), 2)
    pygame.draw.line(surface, color, (r.centerx, r.y - 1), (r.centerx, r.centery - 1), 2)
