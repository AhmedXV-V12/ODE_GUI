"""Wi-Fi through iwd (iwctl), and what the network looks like.

iwd does the radio (scan, WPA2/WPA3); the system's own DHCP client gives
the address once a network is joined (IFelxmOS: ifelx-netd, which this
module wakes with SIGUSR1 after a connect). Every command is an argument
list, never a shell line, so a network name or password cannot run
anything.
"""
import os
import re
import shutil
import signal
import subprocess

SYS_NET = "/sys/class/net"
DHCP_PIDS = "/run/ifelx-net"
_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def _run(argv, timeout=20):
    try:
        p = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=timeout)
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e)
    return p.returncode, _ANSI.sub("", p.stdout.decode("utf-8", "replace"))


def iwctl():
    return shutil.which("iwctl")


def wifi_devices(sys_net=SYS_NET):
    try:
        names = sorted(os.listdir(sys_net))
    except OSError:
        return []
    return [n for n in names if os.path.isdir(os.path.join(sys_net, n, "wireless"))
            or os.path.exists(os.path.join(sys_net, n, "phy80211"))]


def wired_devices(sys_net=SYS_NET):
    out = []
    try:
        names = sorted(os.listdir(sys_net))
    except OSError:
        return out
    wifi = set(wifi_devices(sys_net))
    for n in names:
        if n != "lo" and n not in wifi and os.path.exists(os.path.join(sys_net, n, "device")):
            out.append(n)
    return out


def addresses():
    """{interface: [IPv4 address/prefix]} from `ip -4 -o addr`."""
    code, text = _run(["ip", "-4", "-o", "addr", "show"], timeout=5)
    out = {}
    if code != 0:
        return out
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 4 and parts[2] == "inet" and parts[1] != "lo":
            out.setdefault(parts[1], []).append(parts[3])
    return out


def parse_networks(text):
    """The table of `iwctl station DEV get-networks`:
    [{"name", "security", "signal", "connected"}], strongest first as
    iwctl lists them."""
    out = []
    header = False
    for line in _ANSI.sub("", text).splitlines():
        if not header:
            header = "Network name" in line
            continue
        if not line.strip() or line.strip().startswith("---"):
            continue
        connected = line.lstrip().startswith(">")
        body = line.strip().lstrip(">").strip()
        cols = re.split(r"\s{2,}", body)
        if len(cols) < 3:
            continue
        name = "  ".join(cols[:-2]).strip()
        if name:
            out.append({"name": name, "security": cols[-2].strip(), "signal": cols[-1].strip().count("*"),
                        "connected": connected})
    return out


def parse_show(text):
    """{"state", "network"} from `iwctl station DEV show`."""
    info = {"state": None, "network": None}
    for line in _ANSI.sub("", text).splitlines():
        m = re.match(r"\s*(State|Connected network)\s{2,}(.+?)\s*$", line)
        if m:
            info["state" if m.group(1) == "State" else "network"] = m.group(2)
    return info


def scan(dev):
    return _run(["iwctl", "station", dev, "scan"])


def networks(dev):
    code, text = _run(["iwctl", "station", dev, "get-networks"])
    return parse_networks(text) if code == 0 else []


def status(dev):
    code, text = _run(["iwctl", "station", dev, "show"])
    return parse_show(text) if code == 0 else {"state": None, "network": None}


def connect(dev, name, passphrase=None):
    """(ok, message). The passphrase goes to iwd as an argument."""
    argv = ["iwctl"]
    if passphrase:
        argv += ["--passphrase", passphrase]
    argv += ["station", dev, "connect", name]
    code, text = _run(argv, timeout=40)
    if code == 0:
        renew(dev)
        return True, "Connected to %s" % name
    msg = text.strip().splitlines()[-1] if text.strip() else "iwctl failed (%d)" % code
    return False, msg


def disconnect(dev):
    code, text = _run(["iwctl", "station", dev, "disconnect"])
    return code == 0, text.strip()


def renew(dev):
    """Wake the DHCP client of dev so it asks for an address now."""
    try:
        with open(os.path.join(DHCP_PIDS, dev + ".pid")) as f:
            os.kill(int(f.read().strip()), signal.SIGUSR1)
        return True
    except (OSError, ValueError):
        return False
