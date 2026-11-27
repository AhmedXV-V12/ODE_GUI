"""Renders the pictures in docs/screenshots (no screen needed).

    python tools/screenshots.py [--system-root DIR] [out_dir]

--system-root reads the installed apps (.desktop files, xv4 packages) of
another system tree, e.g. an IFelxOS root filesystem; without it, the
apps of the machine it runs on are used (none on Windows). It uses a
throw-away config folder, so your own settings are not shown or changed,
and uninstalling is switched off: the Uninstall question is shown, never
answered.
"""
import argparse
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
from ode_gui import packages  # noqa: E402
from ode_gui.apps import AppRegistry, system_apps  # noqa: E402
from ode_gui.config import Config  # noqa: E402
from ode_gui.shell import make_app  # noqa: E402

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
    def __init__(self, out, size, cfg_data):
        self.out = out
        cfg = Config(cfg_data, HOME)
        cfg.save()
        self.app, self.sh = make_app(cfg, size=size, fullscreen=False, power_runner=lambda cmd: None)
        self.step()

    def step(self, events=(), settle=0.4):
        self.app.frame(events=list(events), dt=0.016)
        time.sleep(settle)
        self.app.frame(events=[], dt=0.016)

    def save(self, name):
        pygame.image.save(ODE().screen(), os.path.join(self.out, name))
        print("saved", name)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--system-root", default="/")
    p.add_argument("out", nargs="?", default=os.path.join(ROOT, "docs", "screenshots"))
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    root = a.system_root
    AppRegistry.system_reader = staticmethod(lambda: system_apps(root))
    packages.uninstall = lambda *args, **kw: []
    installed = [e.id for e in system_apps(root)]
    print("installed apps:", installed)
    data = {"usage_widget": False, "pinned": installed[:3] + ["settings"]}
    s = Shots(a.out, (1280, 800), data)
    sh = s.sh
    sh.system_root = root
    s.step([move((640, 500))])
    s.save("home-dark.png")

    removable = [e for e in sh.registry.apps if packages.can_uninstall(e)]
    if removable:
        r = sh.home.item_rect(("app", removable[0].id))
        s.step([move(r.center), E(pygame.MOUSEBUTTONDOWN, pos=r.center, button=3)])
        s.step([move((r.centerx + 40, r.centery + 60))])
        s.save("desktop-menu.png")
        M_ov = ODE().overlays
        M_ov.close_popup()
        sh.ask_uninstall(removable[0])
        s.step(settle=0.5)
        s.save("uninstall-question.png")
        s.step([key(pygame.K_ESCAPE)])

    sh.cfg["folders"] = [{"name": "Web", "apps": installed[:2]}]
    sh.home.sync()
    s.step([move((640, 500))])
    s.save("home-folder.png")
    s.step(click(sh.home.item_rect(("folder", 0)).center))
    s.save("folder.png")
    s.step([key(pygame.K_ESCAPE)])
    sh.cfg["folders"] = []
    sh.home.sync()

    for i in range(5):
        sh.notes.add("Example %d" % (i + 1), "Posted with: ode-gui notify \"Example\" \"text\"", "notify",
                     when=time.time() - 60 * (i + 2))
    s.step([key(pygame.K_F4)])
    s.save("panel.png")
    s.step([key(pygame.K_DOWN)], settle=0.5)
    s.save("panel-full.png")
    s.step([key(pygame.K_UP)])
    _gear, power = sh.panel.header_buttons()
    s.step(click(power.center))
    s.step([move(dict(sh.power_sheet.button_rects())["reboot"].center)])
    s.save("power-sheet.png")
    s.step(click(dict(sh.power_sheet.button_rects())["poweroff"].center))
    s.step()
    s.save("power-confirm.png")
    s.step([key(pygame.K_ESCAPE)])
    s.step([key(pygame.K_ESCAPE)])

    sh.open_settings()
    s.step([move((20, 400))])
    s.save("settings.png")
    s.step([key(pygame.K_F3)], settle=0.5)
    s.save("recents.png")
    s.step([key(pygame.K_F3)])
    sh.tasks.close_all()

    sh.cfg["wallpaper"] = "ifelx-glow.png"
    s.step([move((640, 500))])
    s.save("home-glow.png")

    sh.cfg["theme"] = "light"
    sh.cfg["usage_widget"] = True
    sh.cfg["wallpaper"] = "ifelx-blue-dot.png"
    sh.apply_settings("theme")
    sh._t_usage = 99
    s.step()
    s.step([move((640, 500))], settle=1.1)
    s.step()
    s.save("home-light-usage.png")
    s.step([key(pygame.K_F4)])
    s.save("panel-light.png")
    s.step([key(pygame.K_ESCAPE)])

    sh.cfg["theme"] = "dark"
    sh.cfg["usage_widget"] = False
    sh.cfg["wallpaper"] = "background.png"
    sh.apply_settings("theme")
    ODE().configure(size=(540, 960), fullscreen=False)
    s.step()
    s.save("phone-home.png")
    sh.open_settings()
    s.step([move((10, 300))])
    s.save("phone-settings.png")
    sh.on_exit()


if __name__ == "__main__":
    try:
        main()
    finally:
        shutil.rmtree(HOME, ignore_errors=True)
