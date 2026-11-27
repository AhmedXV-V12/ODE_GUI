import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

import json  # noqa: E402

import ode_gui  # noqa: E402,F401  (puts vendor/ on the path)
import pygame  # noqa: E402
import pytest  # noqa: E402

import ODE as M  # noqa: E402
from ode_gui import builtin_apps  # noqa: E402
from ode_gui.apps import AppRegistry  # noqa: E402
from ode_gui.config import Config  # noqa: E402
from ode_gui.shell import make_app  # noqa: E402


class Clock:
    """A fake time.monotonic so animations can be finished at once."""

    def __init__(self, monkeypatch):
        self.t = 1000.0
        monkeypatch.setattr(M.time, "monotonic", lambda: self.t)

    def advance(self, s=5.0):
        self.t += s


@pytest.fixture
def clock(monkeypatch):
    return Clock(monkeypatch)


@pytest.fixture
def home_dir(tmp_path, monkeypatch):
    d = tmp_path / "cfg"
    d.mkdir()
    monkeypatch.setenv("ODE_GUI_HOME", str(d))
    return d


@pytest.fixture(autouse=True)
def apps_run_as_me(monkeypatch):
    """Tests run test programs as whoever runs the tests (also as root in WSL)."""
    from ode_gui import apps
    monkeypatch.setattr(apps, "RUN_AS_SESSION_USER", False)


@pytest.fixture
def no_system_apps(monkeypatch):
    monkeypatch.setattr(AppRegistry, "system_reader", staticmethod(lambda: []))


class Rig:
    """The shell running in a 1280x800 window, with a fake power runner."""

    def __init__(self, cfg, size, clock):
        self.power_calls = []
        self.clock = clock
        self.app, self.shell = make_app(cfg, size=size, fullscreen=False,
                                        power_runner=self.power_calls.append)
        self.frame()

    def frame(self, events=(), dt=0.016):
        self.app.frame(events=list(events), dt=dt)

    def settle(self, events=()):
        self.frame(events)
        self.clock.advance()
        self.frame()


# Apps for the tests: two that open as windows (a small test-only page,
# so the window code is tested without any real app) and one program.
TEST_APPS = [
    {"id": "alpha", "name": "Alpha", "builtin": "demo"},
    {"id": "beta", "name": "Beta", "builtin": "demo"},
    {"id": "gamma", "name": "Gamma Viewer", "command": [sys.executable, "-c", "pass"]},
]


def demo_page(shell):
    return M.column([M.label("Demo page"), M.button("OK", kind="primary")], spacing=10)


@pytest.fixture
def rig_factory(home_dir, no_system_apps, clock, monkeypatch):
    made = []
    monkeypatch.setitem(builtin_apps.BUILTINS, "demo", demo_page)
    (home_dir / "apps.json").write_text(json.dumps({"apps": TEST_APPS}))

    def make(data=None, size=(1280, 800)):
        o = M.ODE()
        o._overlays = None
        o._focus = None
        cfg = Config(data or {}, str(home_dir))
        cfg.save()
        r = Rig(cfg, size, clock)
        made.append(r)
        return r

    yield make
    for r in made:
        r.shell.tasks.close_all()
    o = M.ODE()
    o._overlays = None
    o._focus = None


@pytest.fixture
def rig(rig_factory):
    return rig_factory()


def ev(kind, **kw):
    return pygame.event.Event(kind, **kw)


def move(pos, buttons=(0, 0, 0)):
    return ev(pygame.MOUSEMOTION, pos=tuple(pos), rel=(0, 0), buttons=buttons)


def click(pos, button=1):
    pos = tuple(pos)
    return [move(pos), ev(pygame.MOUSEBUTTONDOWN, pos=pos, button=button),
            ev(pygame.MOUSEBUTTONUP, pos=pos, button=button)]


def drag(start, end, steps=6):
    start, end = tuple(start), tuple(end)
    out = [move(start), ev(pygame.MOUSEBUTTONDOWN, pos=start, button=1)]
    for i in range(1, steps + 1):
        p = (int(start[0] + (end[0] - start[0]) * i / steps), int(start[1] + (end[1] - start[1]) * i / steps))
        out.append(move(p, buttons=(1, 0, 0)))
    out.append(ev(pygame.MOUSEBUTTONUP, pos=end, button=1))
    return out


def key(k, mod=0, text=""):
    return ev(pygame.KEYDOWN, key=k, mod=mod, unicode=text, scancode=0)


def typed(text):
    return ev(pygame.TEXTINPUT, text=text)


def wheel(y, x=0):
    return ev(pygame.MOUSEWHEEL, x=x, y=y, flipped=False, precise_x=float(x), precise_y=float(y))
