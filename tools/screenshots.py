"""Renders the pictures in docs/screenshots (no screen needed).

    python tools/screenshots.py [out_dir]

It uses a throw-away config folder, so your own settings, notes and
folders are not shown or changed. The Files app is never pictured
(it would show the folders of the machine it runs on).
"""
import os
import shutil
import sys
import tempfile
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
HOME = tempfile.mkdtemp(prefix="ode_gui_shots_")
os.environ["ODE_GUI_HOME"] = HOME

import pygame  # noqa: E402

import ode_gui  # noqa: E402,F401
from ODE import ODE  # noqa: E402
from ode_gui.apps import AppRegistry  # noqa: E402
from ode_gui.config import Config  # noqa: E402
from ode_gui.shell import make_app  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "screenshots")
os.makedirs(OUT, exist_ok=True)
E = pygame.event.Event


def move(p):
    return E(pygame.MOUSEMOTION, pos=p, rel=(0, 0), buttons=(0, 0, 0))


def click(p):
    return [move(p), E(pygame.MOUSEBUTTONDOWN, pos=p, button=1), E(pygame.MOUSEBUTTONUP, pos=p, button=1)]


def key(k):
    return E(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0)


def typed(s):
    return E(pygame.TEXTINPUT, text=s)


class Shots:
    def __init__(self, size, cfg_data=None):
        ODE()._overlays = None
        ODE()._focus = None
        cfg = Config(cfg_data or {}, HOME)
        cfg.save()
        AppRegistry.system_reader = staticmethod(lambda: [])   # only the shell's own + shipped apps
        self.app, self.sh = make_app(cfg, size=size, fullscreen=False, power_runner=lambda cmd: None)
        self.step()

    def step(self, events=(), settle=0.4):
        self.app.frame(events=list(events), dt=0.016)
        time.sleep(settle)
        self.app.frame(events=[], dt=0.016)

    def save(self, name):
        pygame.image.save(ODE().screen(), os.path.join(OUT, name))
        print("saved", name)


def main():
    s = Shots((1280, 800), {"usage_widget": False})
    sh = s.sh
    sh.notes.add("Backup finished", "312 files copied to the USB disk", "Backup", when=time.time() - 600)
    sh.notes.add("Update ready", "ODE_GUI 0.1.0 is installed", "System", when=time.time() - 120)
    s.step([move((640, 500))])
    s.save("home-dark.png")

    # drawer, then a search
    s.step([key(pygame.K_F2)])
    s.save("drawer.png")
    s.step([typed("no")])
    s.save("drawer-search.png")
    s.step([key(pygame.K_ESCAPE), key(pygame.K_ESCAPE)])

    # folder
    s.step(click(sh.home.folder_icon_rect(0).center))
    s.save("folder.png")
    s.step([key(pygame.K_ESCAPE)])

    # top panel, compact then full
    for i in range(4):
        sh.notes.add("Message %d" % (i + 1), "A notification posted with `ode-gui notify`", "Chat",
                     when=time.time() - 60 * (i + 3))
    s.step([key(pygame.K_F4)])
    s.save("panel.png")
    s.step([key(pygame.K_DOWN)], settle=0.5)
    s.save("panel-full.png")
    s.step([key(pygame.K_UP)])
    sh.panel.ask_power("poweroff")
    s.step()
    s.save("power-confirm.png")
    s.step([key(pygame.K_ESCAPE)])
    s.step([key(pygame.K_ESCAPE)])

    # windows
    calc = sh.open_app_id("calculator")
    for ch in ("1", "2", "×", "7", "="):
        calc.window.content.calc.press(ch)
    sh.open_app_id("about")
    notes = sh.open_app_id("notes")
    notes.window.content.items[0].text = ("Shopping\n- bread\n- milk\n\nODE_GUI ideas\n- wallpapers\n"
                                         "- widgets on the home screen")
    s.step([move((20, 400))])
    s.save("windows.png")
    s.step([key(pygame.K_F3)], settle=0.5)
    s.save("recents.png")
    s.step([key(pygame.K_F3)])
    sh.tasks.close_all()

    # settings
    sh.open_settings()
    s.step([move((20, 400))])
    s.save("settings.png")
    sh.tasks.close_all()

    # light theme with the usage widget
    sh.cfg["theme"] = "light"
    sh.cfg["usage_widget"] = True
    sh.apply_settings("theme")
    sh._t_usage = 99
    s.step()
    s.step([move((640, 500))], settle=1.1)
    s.step()
    s.save("home-light-usage.png")
    s.step([key(pygame.K_F4)])
    s.save("panel-light.png")
    s.step([key(pygame.K_ESCAPE)])
    sh.tasks.close_all()

    # a phone-sized screen: apps open full screen
    sh.cfg["theme"] = "dark"
    sh.cfg["usage_widget"] = False
    sh.apply_settings("theme")
    ODE().configure(size=(540, 960), fullscreen=False)
    s.step()
    s.save("phone-home.png")
    sh.open_app_id("calculator")
    s.step([move((10, 300))])
    s.save("phone-app.png")
    sh.tasks.close_all()
    s.step([key(pygame.K_F2)])
    s.save("phone-drawer.png")
    sh.on_exit()


if __name__ == "__main__":
    try:
        main()
    finally:
        shutil.rmtree(HOME, ignore_errors=True)
