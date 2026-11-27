"""App windows, the list of running apps (tasks) and the recents overview.

Built-in apps open as ODE windows over the home screen, with minimise,
maximise and close in the title bar. External apps run as their own
process; they are listed in recents too, and closing their card closes
the program. On X11 without a window manager (the shell is the system's
screen) their windows are placed, raised and closed through x11.py.
"""
import time

import pygame

from ODE import ODE, anim, icons, toast, window

from . import ui
from .apps import launch
from .builtin_apps import BUILTINS
from .x11 import process_tree

CLOSE_WAIT = 4.0        # seconds a program gets to close its windows before it is stopped


class AppWindow(window):
    """An ODE window that knows its task and can be minimised/maximised."""

    def __init__(self, shell, task, title, content, rect):
        super().__init__(title, content, rect=rect, on_close=self._on_closed)
        self.shell = shell
        self.task = task
        self.minimised = False
        self.maximised = False
        self._normal = pygame.Rect(rect)
        self._btn_down = None
        self._btn_hover = None

    # -- title bar buttons ---------------------------------------------------
    def _min_rect(self):
        return pygame.Rect(self.rect.right - 108, self.rect.y + 6, 28, 28)

    def _max_rect(self):
        return pygame.Rect(self.rect.right - 72, self.rect.y + 6, 28, 28)

    def _button_at(self, pos):
        if self._min_rect().collidepoint(pos):
            return "min"
        if self._max_rect().collidepoint(pos):
            return "max"
        return None

    def on_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self._btn_hover = self._button_at(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            b = self._button_at(event.pos)
            if b:
                self._btn_down = b
                return "press"
            bar = pygame.Rect(self.rect.x, self.rect.y, self.rect.w, self.TITLE_H)
            if self.maximised and bar.collidepoint(event.pos) and not self._close_rect().collidepoint(event.pos):
                return "press"      # a maximised window does not move
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self._btn_down:
            b, self._btn_down = self._btn_down, None
            if self._button_at(event.pos) == b:
                if b == "min":
                    self.minimise()
                else:
                    self.toggle_maximise()
                return "click"
            return None
        r = super().on_event(event)
        self.keep_inside()
        return r

    def keep_inside(self):
        area = self.shell.work_area()
        if self.rect.y < area.y:
            self.rect.y = area.y
        if self.rect.y > area.bottom - self.TITLE_H:
            self.rect.y = area.bottom - self.TITLE_H
        self.layout()

    # -- states ----------------------------------------------------------------
    def minimise(self):
        if not self.is_open:
            return
        ov = self.ode.overlays
        if self in ov.windows:
            ov.windows.remove(self)
        if self.ode.focus.inside(self):
            self.ode.focus.set(None)
        self.unhover()
        self.is_open = False
        self.minimised = True

    def restore(self):
        self.minimised = False
        self.open()

    def maximise(self):
        if not self.maximised:
            self._normal = pygame.Rect(self.rect)
            self.maximised = True
        self.rect = pygame.Rect(self.shell.work_area())
        self.layout()

    def toggle_maximise(self):
        if self.maximised:
            self.maximised = False
            self.rect = pygame.Rect(self._normal)
            self.keep_inside()
        else:
            self.maximise()

    def close(self, result=None):
        if self.minimised:
            # put it back in the list for a moment so window.close() works
            self.minimised = False
            self.is_open = True
            self.ode.overlays.windows.append(self)
        window.close(self, result)

    def _on_closed(self, _result):
        self.shell.tasks.window_closed(self.task)

    def paint(self, surface):
        super().paint(surface)
        if self._appear.value < 1:
            return
        t = self.theme
        # cover the end of a long title, then draw the two extra buttons
        pygame.draw.rect(surface, t["surface_alt"], (self.rect.right - 114, self.rect.y + 2, 72, self.TITLE_H - 4))
        for name, r in (("min", self._min_rect()), ("max", self._max_rect())):
            if self._btn_hover == name:
                pygame.draw.rect(surface, t["surface_hover"], r, border_radius=t["small_radius"])
            if name == "min":
                icons.draw(surface, "minus", r.inflate(-8, -8), t["text"])
            else:
                q = r.inflate(-14, -14)
                if self.maximised:
                    pygame.draw.rect(surface, t["text"], q.move(2, -2), 2, border_radius=2)
                    pygame.draw.rect(surface, t["surface_alt"], q.move(-1, 1))
                    pygame.draw.rect(surface, t["text"], q.move(-1, 1), 2, border_radius=2)
                else:
                    pygame.draw.rect(surface, t["text"], q, 2, border_radius=2)


class Task:
    """One running app: a window (built-in apps) or a process."""

    def __init__(self, app, window=None, proc=None):
        self.app = app
        self.window = window
        self.proc = proc
        self.cleanup = None
        self.snapshot = None
        self.started = time.time()
        self.xwins = []         # its windows on X11

    @property
    def title(self):
        return self.app.name

    def __repr__(self):
        return "Task(%r)" % self.app.id


class TaskManager:
    def __init__(self, shell):
        self.shell = shell
        self.tasks = []
        self.parked = None          # windows hidden while a layer is open
        self._opened = 0
        self.x = None               # x11.X11 when the shell is the X screen
        self.shell_win = None       # the shell's own X window
        self.front = None           # the program whose windows are in front of the shell
        self.closing = []           # (task, since): programs asked to close

    @property
    def ov(self):
        return ODE().overlays

    def find(self, app_id):
        for t in self.tasks:
            if t.app.id == app_id:
                return t
        return None

    def windows(self):
        return [t.window for t in self.tasks if t.window is not None]

    # -- opening -----------------------------------------------------------------
    def initial_rect(self):
        area = self.shell.work_area()
        w, h = min(780, area.w - 40), min(560, area.h - 40)
        r = pygame.Rect(0, 0, max(200, w), max(160, h))
        r.center = area.center
        step = (self._opened % 6) - 2
        r.move_ip(step * 28, step * 24)
        return r.clamp(area)

    def open_app(self, app):
        if app.builtin:
            task = self.find(app.id)
            if task is not None:
                self.restore(task)
                return task
            factory = BUILTINS.get(app.builtin)
            if factory is None:
                toast("Unknown app: %s" % app.name, "danger")
                return None
            made = factory(self.shell)
            content, cleanup = made if isinstance(made, tuple) else (made, None)
            task = Task(app)
            task.cleanup = cleanup
            task.window = AppWindow(self.shell, task, app.name, content, self.initial_rect())
            self.tasks.append(task)
            self._opened += 1
            if self.shell.apps_fullscreen():
                task.window.maximise()
            task.window.open()
            return task
        try:
            proc = launch(app)
        except OSError as e:
            toast("Could not start %s" % app.name, "danger")
            self.shell.notes.add("Could not start %s" % app.name, str(e), "ODE_GUI")
            return None
        task = Task(app, proc=proc)
        self.tasks.append(task)
        toast("Starting %s" % app.name)
        return task

    # -- closing -----------------------------------------------------------------
    def window_closed(self, task):
        if task in self.tasks:
            self.tasks.remove(task)
        if self.parked is not None and task.window in self.parked:
            self.parked.remove(task.window)
        if task.cleanup is not None:
            try:
                task.cleanup()
            except Exception:
                pass

    def close_task(self, task):
        if self.front is task:
            self.x_home()
        if task.window is None and task.xwins and self.x is not None and task.proc is not None \
                and task.proc.poll() is None:
            for w in task.xwins:
                self.x.close(w)
            self.closing.append((task, time.time()))
            if task in self.tasks:
                self.tasks.remove(task)
            return
        if task.window is not None:
            if self.parked is not None and task.window in self.parked:
                self.parked.remove(task.window)
                # not in the overlay list now, close() still calls on_close
            task.window.close()
            if task in self.tasks:          # e.g. it was never opened
                self.window_closed(task)
        else:
            if task.proc is not None and task.proc.poll() is None:
                try:
                    task.proc.terminate()
                except OSError:
                    pass
            if task in self.tasks:
                self.tasks.remove(task)

    def close_all(self):
        for t in list(self.tasks):
            self.close_task(t)

    # -- showing -----------------------------------------------------------------
    def restore(self, task):
        if task in self.tasks:
            self.tasks.remove(task)
            self.tasks.append(task)     # most recent last
        w = task.window
        if w is None:
            if task.xwins and self.x is not None:
                self.x_front(task)
            return
        self.x_home()
        if w.minimised:
            w.restore()
        elif w.is_open:
            self.ov.raise_window(w)
        else:
            w.open()

    def minimise_all(self):
        self.x_home()
        for w in self.windows():
            if not w.minimised:
                w.minimise()

    # -- programs' windows on X11 --------------------------------------------------
    def attach_x(self, x, shell_win):
        self.x = x
        self.shell_win = shell_win

    def track(self, front_new=True):
        """Find the windows of running programs. A new window is put in the
        work area and, unless front_new is False, brought to the front."""
        if self.x is None:
            return
        area = self.shell.work_area()
        for t in list(self.tasks):
            if t.proc is None or t.proc.poll() is not None:
                continue
            wins = self.x.windows_of(process_tree(t.proc.pid))
            new = [w for w in wins if w not in t.xwins]
            t.xwins = wins
            for w in new:
                self.x.place(w, (area.x, area.y, area.w, area.h))
            if new and front_new:
                self.tasks.remove(t)
                self.tasks.append(t)
                self.x_front(t)
            if self.front is t and not wins:
                self.x_home()

    def x_front(self, task):
        for w in task.xwins:
            self.x.front(w)
        self.front = task

    def x_home(self):
        """The shell's own window in front: home screen, panel, recents."""
        if self.x is not None and self.front is not None:
            self.front = None
            if not self.shell_win:
                self.shell_win = self.x.own_window()
            if self.shell_win:
                self.x.front(self.shell_win)

    def top_window(self):
        wins = [w for w in self.ov.windows if isinstance(w, AppWindow)]
        return wins[-1] if wins else None

    def park(self):
        """Hide the windows while the panel, recents or a folder is open."""
        if self.parked is None:
            self.parked = list(self.ov.windows)
            self.ov.windows.clear()
            if any(ODE().focus.inside(w) for w in self.parked):
                ODE().focus.set(None)
            for w in self.parked:
                w.unhover()

    def unpark(self):
        if self.parked is not None:
            back = [w for w in self.parked if w.is_open]
            self.ov.windows[:0] = [w for w in back if w not in self.ov.windows]
            self.parked = None

    def refit(self):
        """After a resize: keep maximised windows filling the work area."""
        for w in self.windows():
            if w.maximised:
                w.maximise()
            else:
                w.keep_inside()

    def poll(self):
        for t in list(self.tasks):
            if t.proc is not None and t.proc.poll() is not None:
                self.tasks.remove(t)
                if self.front is t:
                    self.x_home()
        now = time.time()
        for item in list(self.closing):
            t, since = item
            if t.proc.poll() is not None:
                self.closing.remove(item)
            elif now - since >= CLOSE_WAIT:
                try:
                    t.proc.terminate()
                except OSError:
                    pass
                self.closing.remove(item)

    # -- pictures for recents ----------------------------------------------------
    def take_snapshot(self, task, size):
        w = task.window
        if w is None:
            task.snapshot = None
            return None
        scr = ODE().screen()
        tmp = pygame.Surface(scr.get_size())
        tmp.fill(ODE().theme["bg"])
        w._appear.set(1)
        w.layout()
        w.draw(tmp)
        r = w.rect.clip(tmp.get_rect())
        if r.w <= 0 or r.h <= 0:
            task.snapshot = None
            return None
        shot = tmp.subsurface(r).copy()
        cw, ch = size
        kk = min(cw / r.w, ch / r.h)          # the whole window fits in the card
        shot = pygame.transform.smoothscale(shot, (max(1, int(r.w * kk)), max(1, int(r.h * kk))))
        card = pygame.Surface((cw, ch), pygame.SRCALPHA)
        card.fill((*ODE().theme["surface_alt"][:3], 255))
        card.blit(shot, shot.get_rect(center=(cw // 2, ch // 2)))
        mask = pygame.Surface((cw, ch), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=ui.px(22))
        card.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        task.snapshot = card
        return card


class RecentsLayer(ui.Layer):
    """Open apps as cards in a row. Click a card to go back to it, drag a
    card up to close it, scroll or drag sideways to move along."""

    def __init__(self, shell):
        super().__init__(shell)
        self.scroll = 0.0
        self._smooth = anim(0.0, duration=0.2)
        self.drag = ui.Drag()
        self._drag_scroll = 0.0
        self.swipe_i = -1
        self.swipe_dy = 0

    def order(self):
        return list(reversed(self.shell.tasks.tasks))

    def open(self):
        size = self.card_size()
        for t in self.shell.tasks.tasks:
            self.shell.tasks.take_snapshot(t, size)
        self.scroll = 0.0
        self._smooth.set(0)
        self.swipe_i = -1
        super().open()

    # -- geometry ------------------------------------------------------------
    def card_size(self):
        area = self.shell.work_area()
        ch = int(area.h * 0.58)
        cw = min(int(area.w * 0.42), int(ch * 1.45))
        cw = max(cw, min(area.w - 40, int(ch * 0.62)))
        return cw, ch

    def gap(self):
        return ui.px(30)

    def card_rect(self, i, shown=False):
        area = self.shell.work_area()
        cw, ch = self.card_size()
        off = self._smooth.value if shown else self.scroll
        x = area.centerx - cw // 2 + i * (cw + self.gap()) - int(off)
        y = area.y + (area.h - ch) // 2 - ui.px(6)
        r = pygame.Rect(x, y, cw, ch)
        if i == self.swipe_i:
            r.y += min(0, self.swipe_dy)
        return r

    def header_rect(self, i, shown=False):
        r = self.card_rect(i, shown)
        return pygame.Rect(r.x, r.y - ui.px(48), r.w, ui.px(40))

    def close_rect(self, i, shown=False):
        h = self.header_rect(i, shown)
        s = ui.px(34)
        return pygame.Rect(h.right - s, h.centery - s // 2, s, s)

    def clear_rect(self):
        area = self.shell.work_area()
        w, h = ui.px(150), ui.px(44)
        return pygame.Rect(area.centerx - w // 2, area.bottom - h - ui.px(18), w, h)

    def max_scroll(self):
        n = len(self.order())
        return max(0, (n - 1) * (self.card_size()[0] + self.gap()))

    def scroll_to(self, x, smooth=True):
        self.scroll = max(0.0, min(float(self.max_scroll()), float(x)))
        if smooth:
            self._smooth.to(self.scroll)
        else:
            self._smooth.set(self.scroll)

    def index_at(self, pos):
        for i in range(len(self.order())):
            if self.card_rect(i).collidepoint(pos) or self.header_rect(i).collidepoint(pos):
                return i
        return -1

    # -- events --------------------------------------------------------------
    def handle_event(self, e):
        tasks = self.order()
        if e.type == pygame.KEYDOWN:
            step = self.card_size()[0] + self.gap()
            if e.key == pygame.K_ESCAPE:
                self.close()
            elif e.key == pygame.K_LEFT:
                self.scroll_to(round(self.scroll / step - 1) * step)
            elif e.key == pygame.K_RIGHT:
                self.scroll_to(round(self.scroll / step + 1) * step)
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and tasks:
                i = max(0, min(len(tasks) - 1, int(round(self.scroll / step))))
                self.shell.show_task(tasks[i])
            elif e.key == pygame.K_DELETE and tasks:
                i = max(0, min(len(tasks) - 1, int(round(self.scroll / step))))
                self.shell.tasks.close_task(tasks[i])
                self.scroll_to(self.scroll)
            return True
        if e.type == pygame.MOUSEWHEEL:
            d = e.x if e.x else -e.y
            self.scroll_to(self.scroll + d * ui.px(90))
            return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if tasks and self.clear_rect().collidepoint(e.pos):
                self.shell.tasks.close_all()
                self.close()
                return True
            for i in range(len(tasks)):
                if self.close_rect(i).collidepoint(e.pos):
                    self.shell.tasks.close_task(tasks[i])
                    self.scroll_to(self.scroll)
                    if not self.shell.tasks.tasks:
                        self.close()
                    return True
            self.drag.begin(e.pos, self.index_at(e.pos))
            self._drag_scroll = self.scroll
            return True
        if e.type == pygame.MOUSEMOTION and self.drag.active:
            self.drag.move(e.pos)
            if self.drag.moved:
                if self.swipe_i < 0 and self.drag.data is not None and self.drag.data >= 0 \
                        and self.drag.dy < 0 and abs(self.drag.dy) > abs(self.drag.dx):
                    self.swipe_i = self.drag.data
                if self.swipe_i >= 0:
                    self.swipe_dy = self.drag.dy
                else:
                    self.scroll_to(self._drag_scroll - self.drag.dx, smooth=False)
            return True
        if e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.drag.active:
            i = self.drag.data
            moved = self.drag.moved
            self.drag.end()
            if self.swipe_i >= 0:
                idx, dy = self.swipe_i, self.swipe_dy
                self.swipe_i, self.swipe_dy = -1, 0
                if dy < -ui.px(120) and idx < len(tasks):
                    self.shell.tasks.close_task(tasks[idx])
                    self.scroll_to(self.scroll)
                    if not self.shell.tasks.tasks:
                        self.close()
                return True
            if moved:
                step = self.card_size()[0] + self.gap()
                self.scroll_to(round(self.scroll / step) * step)
            elif i is not None and 0 <= i < len(tasks):
                self.shell.show_task(tasks[i])
            else:
                self.close()        # a click on the empty space goes home
            return True
        return True

    # -- drawing -------------------------------------------------------------
    def draw(self, surface):
        kk = self.k.value
        if kk <= 0.002:
            return
        t = ui.th()
        ui.box(surface, t["bg"], surface.get_rect(), 0, alpha=int(235 * min(1, kk)))
        tasks = self.order()
        area = self.shell.work_area()
        lift = int((1 - kk) * ui.px(80))
        if not tasks:
            ui.text(surface, "No recent apps", t["font_size"] + 2, t["text_muted"],
                    (area.centerx, area.centery + lift), "center")
            return
        fs = t["font_size"] - 2
        for i, task in enumerate(tasks):
            r = self.card_rect(i, shown=True).move(0, lift)
            if r.right < 0 or r.x > surface.get_width():
                continue
            hr = self.header_rect(i, shown=True).move(0, lift)
            ic = pygame.Rect(hr.x, hr.centery - ui.px(15), ui.px(30), ui.px(30))
            ui.draw_app_icon(surface, task.app, ic)
            name = ui.ellipsize(task.title, fs, hr.w - ui.px(90))
            ui.text(surface, name, fs, t["text"], (ic.right + ui.px(10), hr.centery), "midleft", bold=True)
            cr = self.close_rect(i, shown=True).move(0, lift)
            ui.box(surface, t["surface_alt"], cr, cr.w // 2)
            icons.draw(surface, "close", cr.inflate(-ui.px(14), -ui.px(14)), t["text"])
            ui.shadow(surface, r, ui.px(22), size=16)
            fade = 1.0
            if i == self.swipe_i:
                fade = max(0.25, 1 + self.swipe_dy / float(ui.px(320)))
            if task.snapshot is not None:
                shot = task.snapshot
                if fade < 1:
                    shot = shot.copy()
                    shot.set_alpha(int(255 * fade))
                surface.blit(shot, r.topleft)
            else:
                pygame.draw.rect(surface, t["surface"], r, border_radius=ui.px(22))
                big = pygame.Rect(0, 0, ui.px(88), ui.px(88))
                big.center = (r.centerx, r.centery - ui.px(20))
                ui.draw_app_icon(surface, task.app, big)
                ui.text(surface, "Running" if not task.xwins else "Click to show", t["small_font_size"],
                        t["text_muted"], (r.centerx, big.bottom + ui.px(18)), "midtop")
            pygame.draw.rect(surface, t["border"], r, 1, border_radius=ui.px(22))
        cl = self.clear_rect().move(0, lift)
        ui.box(surface, t["surface"], cl, cl.h // 2)
        pygame.draw.rect(surface, t["border"], cl, 1, border_radius=cl.h // 2)
        ui.text(surface, "Clear all", t["font_size"] - 2, t["text"], cl.center, "center")
