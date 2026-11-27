"""`ode-gui session`: the shell as the system's screen (IFelxmOS).

Run as root by the system (ode-gui.service). It starts the X server on its
own console with a new access cookie (only root and the person's own
programs, which get a copy, can use the display), runs the shell on it
full screen, and stops the server when the shell ends; the service starts
both again.

There is no window manager: the shell places and switches the windows of
the programs it starts (x11.py), and programs run as the person's account
(apps.launch).
"""
import faulthandler
import os
import secrets
import socket
import struct
import subprocess
import sys
import time

RUN = "/run/ode-gui"
XAUTH = RUN + "/xauth"
XORG = ("/usr/lib/xorg/Xorg", "/usr/bin/Xorg")


def xauth_entry(cookie, display="0"):
    """One .Xauthority record for any host (FamilyWild) and this display."""
    def field(b):
        return struct.pack(">H", len(b)) + b
    return struct.pack(">H", 0xFFFF) + field(b"") + field(display.encode()) + \
        field(b"MIT-MAGIC-COOKIE-1") + field(cookie)


def write_private(path, data):
    fd = os.open(path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    os.replace(path + ".new", path)


def find_xorg():
    for p in XORG:
        if os.access(p, os.X_OK):
            return p
    return None


def wait_for_display(proc, display="0", timeout=20.0):
    """True once the X server takes connections."""
    path = "/tmp/.X11-unix/X" + display
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if proc.poll() is not None:
            return False
        if os.path.exists(path):
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            try:
                s.connect(path)
                return True
            except OSError:
                pass
            finally:
                s.close()
        time.sleep(0.1)
    return False


def run(argv=()):
    """Start X, run the shell on it, stop X. Returns an exit code."""
    faulthandler.enable()           # a crash leaves its trace in the journal
    if os.name != "posix" or os.geteuid() != 0:
        print("ode-gui session: run by the system as root (ode-gui.service)", file=sys.stderr)
        return 2
    xorg = find_xorg()
    if xorg is None:
        print("ode-gui session: no X server (Xorg) on this system", file=sys.stderr)
        return 3
    vt = os.environ.get("ODE_GUI_VT", "2")
    os.makedirs(RUN, mode=0o700, exist_ok=True)
    os.chmod(RUN, 0o700)
    write_private(XAUTH, xauth_entry(secrets.token_bytes(16)))
    x = subprocess.Popen([xorg, ":0", "vt" + vt, "-nolisten", "tcp", "-noreset", "-auth", XAUTH,
                          "-background", "none"], stdin=subprocess.DEVNULL)
    try:
        if not wait_for_display(x):
            print("ode-gui session: the X server did not start (see /var/log/Xorg.0.log)", file=sys.stderr)
            return 4
        os.environ.update(DISPLAY=":0", XAUTHORITY=XAUTH, SDL_VIDEODRIVER="x11", SDL_AUDIODRIVER="dummy",
                          ODE_GUI_SESSION="1",
                          SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS="0")
        from .shell import main
        return main(["--fullscreen"] + list(argv))
    finally:
        if x.poll() is None:
            x.terminate()
            try:
                x.wait(8)
            except subprocess.TimeoutExpired:
                x.kill()
