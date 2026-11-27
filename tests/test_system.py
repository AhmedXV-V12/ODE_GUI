"""The parts that make the shell the system's screen: Wi-Fi, the X
session, program windows without a window manager, the account apps run as."""
import os
import struct
import sys
import time

import pygame
import pytest

import ODE as M
from conftest import click, key
from ode_gui import apps, network, session, windows

IWCTL_NETWORKS = (
    "                               Available networks\n"
    "--------------------------------------------------------------------------------\n"
    "      Network name                      Security            Signal\n"
    "--------------------------------------------------------------------------------\n"
    "  \x1b[1;90m> \x1b[0m  Home Net                          psk                 \x1b[1;90m****\x1b[0m\n"
    "      Cafe  Free                        open                **\x1b[1;90m**\x1b[0m\n"
    "      office-5G                         8021x               *\n"
    "\n")

IWCTL_SHOW = (
    "                                 Station: wlan0\n"
    "--------------------------------------------------------------------------------\n"
    "  Settable  Property              Value\n"
    "--------------------------------------------------------------------------------\n"
    "            Scanning              no\n"
    "            State                 connected\n"
    "            Connected network     Home Net\n"
    "            IPv4 address          192.168.1.20\n")


# ---------------------------------------------------------------- Wi-Fi
def test_wifi_networks_are_read_from_iwctl():
    nets = network.parse_networks(IWCTL_NETWORKS)
    assert [n["name"] for n in nets] == ["Home Net", "Cafe  Free", "office-5G"]
    assert nets[0]["connected"] and not nets[1]["connected"]
    assert [n["security"] for n in nets] == ["psk", "open", "8021x"]
    assert [n["signal"] for n in nets] == [4, 4, 1]
    assert network.parse_networks("No networks available\n") == []


def test_wifi_station_state():
    assert network.parse_show(IWCTL_SHOW) == {"state": "connected", "network": "Home Net"}
    assert network.parse_show("") == {"state": None, "network": None}


def test_wifi_and_wired_devices(tmp_path):
    for name, sub in (("wlan0", "wireless"), ("eth0", "device"), ("lo", None), ("wlp2s0", "phy80211")):
        os.makedirs(tmp_path / name / (sub or ""), exist_ok=True)
    assert network.wifi_devices(str(tmp_path)) == ["wlan0", "wlp2s0"]
    assert network.wired_devices(str(tmp_path)) == ["eth0"]


def test_connect_passes_the_password_as_an_argument(monkeypatch):
    seen = []
    monkeypatch.setattr(network, "_run", lambda argv, timeout=20: (seen.append(argv), (0, ""))[1])
    monkeypatch.setattr(network, "renew", lambda dev: True)
    ok, msg = network.connect("wlan0", "My Net; rm -rf /", "pa ss'word")
    assert ok and seen == [["iwctl", "--passphrase", "pa ss'word", "station", "wlan0", "connect",
                            "My Net; rm -rf /"]]


def test_settings_without_wifi_says_so(rig, monkeypatch):
    monkeypatch.setattr(network, "iwctl", lambda: None)
    t = rig.shell.open_settings()
    assert t.window.content.controls["wifi"] is None
    texts = [w.text for w in t.window.content.walk() if isinstance(w, M.label)]
    assert any("Wi-Fi needs iwd" in s for s in texts)


def test_settings_lists_networks_and_joins_with_a_password(rig, monkeypatch):
    sh = rig.shell
    calls = []
    monkeypatch.setattr(network, "iwctl", lambda: "/usr/bin/iwctl")
    monkeypatch.setattr(network, "wifi_devices", lambda: ["wlan0"])
    monkeypatch.setattr(network, "scan", lambda dev: (0, ""))
    monkeypatch.setattr(network, "networks", lambda dev: network.parse_networks(IWCTL_NETWORKS))
    monkeypatch.setattr(network, "status", lambda dev: network.parse_show(IWCTL_SHOW))
    monkeypatch.setattr(network, "addresses", lambda: {"wlan0": ["192.168.1.20/24"]})
    monkeypatch.setattr(network, "connect", lambda dev, name, pw: (calls.append((dev, name, pw)), (True, "ok"))[1])
    monkeypatch.setattr("ode_gui.settings.time.sleep", lambda s: None)
    t = sh.open_settings()
    wifi = t.window.content.controls["wifi"]
    for _ in range(100):
        sh.update(0.01)
        if not wifi.busy:
            break
        time.sleep(0.01)
    assert wifi.state.text == "Connected to Home Net" and "192.168.1.20" in wifi.ip.text
    assert len(wifi.list.items) == 3
    wifi.choose(wifi.nets[2])                       # secured: asks for the password
    ov = M.ODE().overlays
    d = ov.modals[-1]
    d.field.value = "secret pw"
    rig.settle([key(pygame.K_RETURN)])
    for _ in range(100):
        sh.update(0.01)
        if calls and not wifi.busy:
            break
        time.sleep(0.01)
    assert calls == [("wlan0", "office-5G", "secret pw")]


# ---------------------------------------------------------------- X session
def test_xauthority_record():
    rec = session.xauth_entry(b"\x01" * 16, "0")
    family, = struct.unpack(">H", rec[:2])
    assert family == 0xFFFF
    assert rec[2:4] == b"\x00\x00"                          # any host
    assert rec[4:7] == b"\x00\x01" + b"0"                   # display 0
    assert b"MIT-MAGIC-COOKIE-1" in rec and rec.endswith(b"\x00\x10" + b"\x01" * 16)


def test_session_needs_root():
    if os.name == "posix" and os.geteuid() == 0:
        pytest.skip("runs as root here")
    assert session.run() == 2


# ---------------------------------------------------------------- program windows on X
class FakeX:
    """Stands in for x11.X11: one window per program, a record of calls."""

    def __init__(self):
        self.wins = {}          # pid -> window
        self.calls = []

    def windows_of(self, pids):
        return [w for p, w in self.wins.items() if p in pids]

    def place(self, win, rect):
        self.calls.append(("place", win, tuple(rect)))

    def front(self, win):
        self.calls.append(("front", win))

    def close(self, win):
        self.calls.append(("close", win))

    def last_front(self):
        return [c[1] for c in self.calls if c[0] == "front"][-1]


SHELL_WIN = 7


@pytest.fixture
def xrig(rig, monkeypatch):
    fx = FakeX()
    rig.shell.tasks.attach_x(fx, SHELL_WIN)
    monkeypatch.setattr(windows, "process_tree", lambda pid: {pid})
    return rig, fx


def _program(sh, fx, win=101):
    app = sh.registry.get("gamma")
    app.command = [sys.executable, "-c", "import time; time.sleep(30)"]
    t = sh.open_app(app)
    fx.wins[t.proc.pid] = win
    sh.update(0.3)
    return t


def test_a_program_window_is_put_in_the_work_area_and_in_front(xrig):
    rig, fx = xrig
    sh = rig.shell
    t = _program(sh, fx)
    a = sh.work_area()
    assert ("place", 101, (a.x, a.y, a.w, a.h)) in fx.calls       # status bar and nav bar stay visible
    assert fx.last_front() == 101 and sh.tasks.front is t and t.xwins == [101]


def test_home_back_and_recents_bring_the_shell_back(xrig):
    rig, fx = xrig
    sh = rig.shell
    t = _program(sh, fx)
    rig.settle(click(dict(sh.home.nav_buttons())["home"].center))
    assert fx.last_front() == SHELL_WIN and sh.tasks.front is None
    sh.show_task(t)
    assert fx.last_front() == 101
    sh.back()
    assert fx.last_front() == SHELL_WIN
    sh.show_task(t)
    rig.settle([key(pygame.K_F3)])                    # recents is drawn by the shell
    sh.update(0.3)
    assert sh.recents.is_open and fx.last_front() == SHELL_WIN
    rig.settle([key(pygame.K_ESCAPE)])                # nothing chosen: the program comes back
    sh.update(0.3)
    assert fx.last_front() == 101 and sh.tasks.front is t


def test_the_panel_covers_a_program_and_gives_it_back(xrig):
    rig, fx = xrig
    sh = rig.shell
    _program(sh, fx)
    rig.settle([key(pygame.K_F4)])
    sh.update(0.3)
    assert fx.last_front() == SHELL_WIN
    rig.settle([key(pygame.K_ESCAPE)])
    sh.update(0.3)
    assert fx.last_front() == 101


def test_a_built_in_app_opens_over_a_program(xrig):
    rig, fx = xrig
    sh = rig.shell
    _program(sh, fx)
    sh.open_settings()
    assert fx.last_front() == SHELL_WIN


def test_closing_a_program_asks_its_window_first_then_stops_it(xrig, monkeypatch):
    rig, fx = xrig
    sh = rig.shell
    t = _program(sh, fx)
    sh.tasks.close_task(t)
    assert ("close", 101) in fx.calls and t not in sh.tasks.tasks and t.proc.poll() is None
    monkeypatch.setattr(windows, "CLOSE_WAIT", 0.0)
    sh.tasks.poll()
    t.proc.wait(10)
    assert sh.tasks.closing == []


# ---------------------------------------------------------------- the account apps run as
@pytest.mark.skipif(os.name != "posix", reason="accounts are a Linux thing here")
def test_apps_run_as_the_first_ordinary_account(monkeypatch):
    import pwd
    P = pwd.struct_passwd
    users = [P(("root", "x", 0, 0, "", "/root", "/bin/bash")),
             P(("nobody", "x", 65534, 65534, "", "/", "/usr/sbin/nologin")),
             P(("svc", "x", 1001, 1001, "", "/srv", "/usr/sbin/nologin")),
             P(("ahmed", "x", 1000, 1000, "", "/users/ahmed", "/bin/bash"))]
    monkeypatch.setattr(pwd, "getpwall", lambda: users)
    monkeypatch.delenv("ODE_GUI_USER", raising=False)
    assert apps.session_user().pw_name == "ahmed"
    monkeypatch.setattr(pwd, "getpwall", lambda: users[:3])
    assert apps.session_user() is None


def test_a_root_shell_never_starts_apps_as_root(monkeypatch):
    monkeypatch.setattr(apps, "RUN_AS_SESSION_USER", True)
    monkeypatch.setattr(apps.os, "geteuid", lambda: 0, raising=False)
    monkeypatch.setattr(apps.sys, "platform", "linux")
    monkeypatch.setattr(apps, "session_user", lambda: None)
    e = apps.AppEntry("x", "X", command=["true"])
    with pytest.raises(OSError, match="never run as root"):
        apps.launch(e)
