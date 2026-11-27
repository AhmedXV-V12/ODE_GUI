"""The shell: one ODE scene that holds the home screen (the desktop) and
the layers that slide over it (top panel, recents, folder, power), the
running apps, notifications and settings; and main(), the command line.

Keys (work everywhere unless a dialog is open):
  F2 or Super    desktop             F3   recents
  F4             top panel           F5   settings
  Ctrl+Escape    desktop             Escape  back
"""
import argparse
import os
import subprocess
import sys
import threading

import pygame

from ODE import ODE, app, confirm, scene, toast

from . import __version__, packages, ui
from .apps import AppRegistry
from .config import Config
from .home import FolderLayer, Home
from .notifications import NotificationCenter, post
from .panel import PanelLayer
from .power import PowerLayer
from .settings import apply_theme
from .sysinfo import SysInfo
from .windows import RecentsLayer, TaskManager
from .x11 import X11


def default_power_command(action):
    """The command for "poweroff" / "reboot", or None where the shell
    should not touch the machine (Windows is only used for review)."""
    if sys.platform.startswith("win") or action == "logout":
        return None
    return ["systemctl", action]


def run_command(argv):
    subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class Shell(scene):

    def __init__(self, cfg=None, registry=None, sysinfo=None, power_runner=None, system_root="/"):
        super().__init__()
        self.cfg = cfg if cfg is not None else Config.load()
        self.system_root = system_root
        self.registry = registry or AppRegistry(self.cfg.dir)
        self.registry.refresh()
        self.notes = NotificationCenter(self.cfg.sub("notifications"))
        self.sysinfo = sysinfo or SysInfo()
        self.power_runner = power_runner or run_command
        self.tasks = TaskManager(self)
        self.home = Home(self)
        self.panel = PanelLayer(self)
        self.recents = RecentsLayer(self)
        self.folder = FolderLayer(self)
        self.power_sheet = PowerLayer(self)
        self.rect = pygame.Rect(0, 0, 1280, 720)
        self.usage = None
        self.battery = None
        self._t_poll = 0.0
        self._t_apps = 0.0
        self._t_track = 0.0
        self._resume = None
        self._jobs_done = []
        self._t_usage = 99.0
        self._t_battery = 99.0
        self._size = None
        self.power_requests = []
        if not self.cfg.get("welcomed"):
            self.notes.add("Welcome to ODE_GUI",
                           "Your apps are on the desktop; right-click one for more. "
                           "Pull down from the top for this panel.", "ODE_GUI")
            self.cfg["welcomed"] = True
            try:
                self.cfg.save()
            except OSError:
                pass

    # -- geometry ----------------------------------------------------------------
    @property
    def status_h(self):
        return ui.px(34)

    @property
    def nav_h(self):
        return ui.px(48)

    def work_area(self):
        return pygame.Rect(0, self.status_h, self.rect.w, self.rect.h - self.status_h - self.nav_h)

    def apps_fullscreen(self):
        return bool(self.cfg.get("apps_fullscreen")) or self.rect.w < 900 or self.rect.h < 560

    def layers(self):
        """Top first."""
        return [self.power_sheet, self.folder, self.panel, self.recents]

    def top_layer(self):
        for l in self.layers():
            if l.is_open or getattr(l, "drag", None) is not None and l.drag.active:
                return l
        return None

    def layout(self, rect):
        self.rect = pygame.Rect(rect)
        self.home.layout(self.rect)
        for l in self.layers():
            l.layout(self.rect)
        if self._size != self.rect.size:
            changed = self._size is not None
            self._size = self.rect.size
            if changed:
                self.tasks.refit()

    # -- apps --------------------------------------------------------------------
    def refresh_apps(self):
        apps = self.registry.refresh()
        self.home.sync()
        if self.folder.is_open:
            self.folder.refresh()
        return apps

    def app_menu(self, app):
        """The right-click menu of an app (desktop, dock, folder)."""
        items = [("Open", lambda: self.open_app(app)),
                 ("Unpin from dock" if self.is_pinned(app.id) else "Pin to dock", lambda: self.toggle_pin(app.id))]
        folders = self.cfg.get("folders", [])
        if folders:
            items.append(None)
            for j, f in enumerate(folders):
                inside = app.id in f.get("apps", [])
                items.append((("Remove from " if inside else "Add to ") + f.get("name", "Folder"),
                              (lambda j=j: self.toggle_in_folder(app.id, j))))
        if packages.can_uninstall(app):
            items.append(None)
            items.append(("Uninstall…", lambda: self.ask_uninstall(app)))
        return items

    def ask_uninstall(self, app):
        return confirm("Uninstall %s?" % app.name,
                       "%s and its files are removed from the system. This cannot be undone." % app.name,
                       on_result=lambda ok: ok and self.uninstall(app.id),
                       yes="Uninstall", no="Cancel", danger=True)

    def uninstall(self, app_id):
        """Remove an app from the system (packages.py), and from the dock and
        the folders. True when it is gone."""
        app = self.registry.get(app_id)
        if app is None:
            return False
        task = self.tasks.find(app_id)
        if task is not None:
            self.tasks.close_task(task)
        try:
            packages.uninstall(app, self.system_root)
        except (packages.UninstallError, OSError) as e:
            toast("Could not uninstall %s" % app.name, "danger")
            self.notes.add("Could not uninstall %s" % app.name, str(e), "ODE_GUI")
            self.refresh_apps()
            return False
        pins = self.cfg.get("pinned", [])
        if app_id in pins:
            pins.remove(app_id)
        for f in self.cfg.get("folders", []):
            if app_id in f.get("apps", []):
                f["apps"].remove(app_id)
        self.cfg.save()
        self.refresh_apps()
        toast("%s was uninstalled" % app.name)
        return True

    def open_app(self, entry):
        self._resume = None
        self.close_layers()
        if entry.builtin:
            self.tasks.x_home()
        return self.tasks.open_app(entry)

    def open_app_id(self, app_id):
        e = self.registry.get(app_id)
        return self.open_app(e) if e is not None else None

    def open_settings(self):
        return self.open_app_id("settings")

    def show_task(self, task):
        self._resume = None
        self.close_layers()
        self.tasks.restore(task)

    def is_pinned(self, app_id):
        return app_id in self.cfg.get("pinned", [])

    def toggle_pin(self, app_id):
        pins = self.cfg.setdefault("pinned", [])
        if app_id in pins:
            pins.remove(app_id)
        else:
            pins.append(app_id)
        self.cfg.save()

    def unpin(self, app_id):
        if self.is_pinned(app_id):
            self.toggle_pin(app_id)

    def toggle_in_folder(self, app_id, j):
        folders = self.cfg.get("folders", [])
        if not 0 <= j < len(folders):
            return
        apps = folders[j].setdefault("apps", [])
        if app_id in apps:
            apps.remove(app_id)
        else:
            apps.append(app_id)
        self.cfg.save()
        if self.folder.index == j:
            self.folder.refresh()
        self.home.sync()

    # -- layers ------------------------------------------------------------------
    def layers_changed(self):
        if any(l.is_open for l in self.layers()):
            self.tasks.park()
        else:
            self.tasks.unpark()

    def close_layers(self):
        for l in self.layers():
            if getattr(l, "drag", None) is not None:
                l.drag.end()
            l.close()
        self.layers_changed()

    def go_home(self):
        self._resume = None
        self.close_layers()
        self.tasks.minimise_all()

    def back(self):
        top = self.top_layer()
        if top is not None:
            top.close()
            return "layer"
        if self.tasks.front is not None:
            self.tasks.x_home()
            return "program"
        w = self.tasks.top_window()
        if w is not None:
            w.close()
            return "window"
        return None

    def nav(self, name):
        if name == "back":
            self.back()
        elif name == "home":
            self.go_home()
        elif name == "recents":
            self.toggle(self.recents)

    def toggle(self, layer):
        if layer.is_open:
            layer.close()
        else:
            for l in self.layers():
                if l is not layer:
                    l.close()
            layer.open()

    # -- settings and power --------------------------------------------------------
    def apply_settings(self, key):
        """Called after a setting changed in cfg (from the panel)."""
        self.cfg.save()
        self.settings_changed(key)

    def settings_changed(self, key):
        if key in ("theme", "font_size"):
            apply_theme(self.cfg)
            for w in self.tasks.windows():
                w.layout()
            for l in self.layers():
                l.layout(self.rect)
        elif key == "apps_fullscreen" and self.cfg.get("apps_fullscreen"):
            for w in self.tasks.windows():
                w.maximise()

    def power(self, action):
        """Run a power action: "poweroff", "reboot", "suspend" or "logout"
        (the questions are asked before this, in power.ask)."""
        self.power_requests.append(action)
        cmd = (self.cfg.get("power") or {}).get(action) or default_power_command(action)
        if cmd:
            try:
                self.power_runner(cmd if isinstance(cmd, list) else cmd.split())
            except OSError as e:
                toast("Could not run %s: %s" % (action, e), "danger")
            return cmd
        if action in ("logout", "poweroff"):
            # Log out ends the shell, and with it the session. On Windows
            # (review only) Power off does the same and leaves the machine alone.
            self.tasks.close_all()
            if self.app is not None:
                self.app.quit()
        elif action == "reboot":
            self.tasks.close_all()
            self.close_layers()
            toast("Shell restarted (the computer is only restarted on Linux)")
        else:
            toast("Sleep is only done on Linux")
        return None

    # -- keys --------------------------------------------------------------------
    def hotkey(self, e):
        """Keys that work over everything. True when used."""
        if e.type != pygame.KEYDOWN:
            return False
        ov = ODE().overlays
        if ov.modals or ov.popup is not None:
            return False
        k = e.key
        if k in (pygame.K_F2, pygame.K_LGUI, pygame.K_RGUI):
            self.go_home()
        elif k == pygame.K_F3:
            self.toggle(self.recents)
        elif k == pygame.K_F4:
            self.toggle(self.panel)
        elif k == pygame.K_F5:
            self.open_settings()
        elif k == pygame.K_ESCAPE and e.mod & pygame.KMOD_CTRL:
            self.go_home()
        elif k == getattr(pygame, "K_AC_BACK", -1):
            self.back()
        else:
            return False
        return True

    # -- scene -------------------------------------------------------------------
    def on_enter(self, **data):
        self.root = None

    def on_exit(self):
        self.tasks.close_all()

    def sync_x(self):
        """On X11: a layer or dialog needs the shell's window in front; when
        it goes, the program that was in front comes back."""
        tm = self.tasks
        covered = self.top_layer() is not None or bool(ODE().overlays.modals)
        tm.track(front_new=not covered)
        if covered and tm.front is not None:
            self._resume = tm.front
            tm.x_home()
        elif not covered and self._resume is not None:
            t, self._resume = self._resume, None
            if t in tm.tasks and tm.front is None and t.xwins:
                tm.x_front(t)

    def nav_event(self, e, layer):
        """The Back / Home / Recents bar stays usable over recents and
        folders (the panel covers it, so not there). True when the event was
        for the bar."""
        if layer is self.panel or (getattr(layer, "drag", None) is not None and layer.drag.active):
            return False
        home = self.home
        if e.type == pygame.MOUSEMOTION:
            home.nav_hover = home.nav_at(e.pos)
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and home.nav_rect().collidepoint(e.pos):
            self._nav_down = home.nav_at(e.pos)
            return True
        if e.type == pygame.MOUSEBUTTONUP and e.button == 1 and getattr(self, "_nav_down", None) is not None:
            name, self._nav_down = self._nav_down, None
            if name and home.nav_at(e.pos) == name:
                self.nav(name)
            return True
        return False

    def handle_event(self, e):
        layer = self.top_layer()
        if layer is not None:
            if not self.nav_event(e, layer):
                layer.handle_event(e)
            return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            return True
        self.home.handle_event(e)
        return True

    def run_job(self, fn, done=None):
        """fn() in a thread; done(result, or the exception) later, in the
        shell's own loop (widgets are only touched there)."""
        def work():
            try:
                r = fn()
            except Exception as e:
                r = e
            self._jobs_done.append((done, r))
        th = threading.Thread(target=work, daemon=True)
        th.start()
        return th

    def update(self, dt):
        dt = max(0.0, float(dt or 0))
        while self._jobs_done:
            done, r = self._jobs_done.pop(0)
            if done is not None:
                done(r)
        self._t_poll += dt
        if self._t_poll >= 1.0:
            self._t_poll = 0.0
            for n in self.notes.poll():
                toast(n.title)
            self.tasks.poll()
        if self.tasks.x is not None:
            self._t_track += dt
            if self._t_track >= 0.25:
                self._t_track = 0.0
                self.sync_x()
        self._t_apps += dt
        if self._t_apps >= 2.0:
            self._t_apps = 0.0
            if self.registry.changed():
                self.refresh_apps()
        self._t_battery += dt
        if self._t_battery >= 15.0:
            self._t_battery = 0.0
            self.battery = self.sysinfo.battery()
        if self.cfg.get("usage_widget"):
            self._t_usage += dt
            if self._t_usage >= 1.0:
                self._t_usage = 0.0
                self.usage = self.sysinfo.sample()
                self.battery = self.usage.get("battery")
        for l in self.layers():
            l.update(dt)

    def draw(self, surface):
        surface.blit(ui.wallpaper(surface.get_size(), self.cfg.get("wallpaper")), (0, 0))
        self.home.draw(surface)
        if self.tasks.parked and not self.recents.shown:
            for w in self.tasks.parked:
                w.draw(surface)
        self.recents.draw(surface)
        self.folder.draw(surface)
        self.home.draw_status(surface)
        self.home.draw_nav(surface)
        self.panel.draw(surface)
        self.power_sheet.draw(surface)


class ShellApp(app):
    """ODE's app loop, with the shell's global keys looked at first."""

    def frame(self, events=None, dt=None):
        if events is None:
            events = pygame.event.get()
        sh = self.current
        if isinstance(sh, Shell):
            events = [e for e in events if not sh.hotkey(e)]
        return super().frame(events=events, dt=dt)


def make_app(cfg=None, size=None, fullscreen=None, **shell_kw):
    """Build the app and the shell (tests use this too)."""
    cfg = cfg if cfg is not None else Config.load()
    apply_theme(cfg)
    # the shell is the system's screen on Linux; a window for review on Windows
    fs = (not sys.platform.startswith("win")) if fullscreen is None else fullscreen
    size = tuple(size or cfg.get("window_size") or (1280, 800))
    a = ShellApp("ODE_GUI", size=size, fullscreen=bool(fs), resizable=True, icon=ui.LOGO)
    sh = Shell(cfg, **shell_kw)
    a.add("shell", sh)
    a.switch("shell")
    if os.environ.get("SDL_VIDEODRIVER") == "x11" and not os.environ.get("ODE_GUI_NO_X11"):
        x = X11.open()
        if x is not None:
            sh.tasks.attach_x(x, None)      # its own window is looked up by process id when needed
            if os.environ.get("ODE_GUI_SESSION"):
                x.arrow_on_root()
    return a, sh


def _size(s):
    w, h = s.lower().split("x")
    return int(w), int(h)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "session":
        from .session import run
        return run(argv[1:])
    if argv and argv[0] == "notify":
        p = argparse.ArgumentParser(prog="ode-gui notify", description="Post a notification to a running shell.")
        p.add_argument("title")
        p.add_argument("text", nargs="?", default="")
        p.add_argument("--app", default="App")
        p.add_argument("--config", help="config folder (default: the usual one)")
        a = p.parse_args(argv[1:])
        cfg = Config.load(a.config)
        print(post(cfg.sub("notifications"), a.title, a.text, a.app))
        return 0
    p = argparse.ArgumentParser(prog="ode-gui", description="ODE_GUI %s: a light Android-style shell." % __version__)
    p.add_argument("--window", type=_size, metavar="WxH", help="open as a window of this size")
    p.add_argument("--fullscreen", action="store_true", help="open on the whole screen")
    p.add_argument("--config", help="config folder (default: %s)" % Config().dir)
    p.add_argument("--frames", type=int, default=0, help="run this many frames and exit (build check)")
    p.add_argument("--screenshot", help="with --frames: save the last frame to this PNG")
    p.add_argument("--version", action="version", version="ODE_GUI " + __version__)
    a = p.parse_args(argv)
    cfg = Config.load(a.config)
    fullscreen = True if a.fullscreen else (False if a.window else None)
    application, sh = make_app(cfg, size=a.window, fullscreen=fullscreen)
    if a.frames:
        for _ in range(a.frames):
            if not application.frame():
                break
        if a.screenshot:
            pygame.image.save(ODE().screen(), a.screenshot)
        print("ODE_GUI %s: ran %d frames at %dx%d" % ((__version__, application.frames) + ODE().size()))
        sh.on_exit()
        return 0
    application.run()
    sh.on_exit()
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
