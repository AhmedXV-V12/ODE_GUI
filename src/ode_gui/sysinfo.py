"""CPU, memory and battery readings for the usage widget and the status
bar, with no extra packages: /proc and /sys on Linux, the Win32 API on
Windows. Every value can be None when the system does not say."""
import ctypes
import glob
import os
import sys

WINDOWS = sys.platform.startswith("win")


class SysInfo:
    def __init__(self):
        self._last_cpu = None

    # -- CPU ---------------------------------------------------------------
    def _cpu_times(self):
        """(idle, total) since boot, or None."""
        if WINDOWS:
            class FT(ctypes.Structure):
                _fields_ = [("lo", ctypes.c_uint32), ("hi", ctypes.c_uint32)]
            idle, kernel, user = FT(), FT(), FT()
            try:
                if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel),
                                                             ctypes.byref(user)):
                    return None
            except Exception:
                return None
            v = lambda f: (f.hi << 32) | f.lo
            # kernel time includes idle time
            return v(idle), v(kernel) + v(user)
        try:
            with open("/proc/stat") as f:
                parts = f.readline().split()[1:]
            nums = [int(x) for x in parts]
            idle = nums[3] + (nums[4] if len(nums) > 4 else 0)
            return idle, sum(nums[:8])
        except (OSError, ValueError, IndexError):
            return None

    def cpu_percent(self):
        now = self._cpu_times()
        if now is None:
            return None
        last, self._last_cpu = self._last_cpu, now
        if last is None:
            return 0.0
        d_idle, d_total = now[0] - last[0], now[1] - last[1]
        if d_total <= 0:
            return 0.0
        return max(0.0, min(100.0, 100.0 * (1 - d_idle / d_total)))

    # -- memory ------------------------------------------------------------
    def memory(self):
        """(used_bytes, total_bytes) or None."""
        if WINDOWS:
            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_uint32), ("dwMemoryLoad", ctypes.c_uint32),
                            ("ullTotalPhys", ctypes.c_uint64), ("ullAvailPhys", ctypes.c_uint64),
                            ("ullTotalPageFile", ctypes.c_uint64), ("ullAvailPageFile", ctypes.c_uint64),
                            ("ullTotalVirtual", ctypes.c_uint64), ("ullAvailVirtual", ctypes.c_uint64),
                            ("ullAvailExtendedVirtual", ctypes.c_uint64)]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            try:
                if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                    return None
            except Exception:
                return None
            return m.ullTotalPhys - m.ullAvailPhys, m.ullTotalPhys
        try:
            info = {}
            with open("/proc/meminfo") as f:
                for line in f:
                    k, v = line.split(":", 1)
                    info[k] = int(v.split()[0]) * 1024
            total = info["MemTotal"]
            avail = info.get("MemAvailable", info.get("MemFree", 0))
            return total - avail, total
        except (OSError, ValueError, KeyError):
            return None

    # -- battery -----------------------------------------------------------
    def battery(self):
        """(percent, charging) or None when there is no battery."""
        if WINDOWS:
            class PS(ctypes.Structure):
                _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                            ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                            ("BatteryLifeTime", ctypes.c_uint32), ("BatteryFullLifeTime", ctypes.c_uint32)]
            p = PS()
            try:
                if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(p)):
                    return None
            except Exception:
                return None
            if p.BatteryFlag == 128 or p.BatteryLifePercent == 255:
                return None
            return int(p.BatteryLifePercent), p.ACLineStatus == 1
        for d in sorted(glob.glob("/sys/class/power_supply/BAT*")):
            try:
                with open(os.path.join(d, "capacity")) as f:
                    pct = int(f.read().strip())
                status = ""
                try:
                    with open(os.path.join(d, "status")) as f:
                        status = f.read().strip().lower()
                except OSError:
                    pass
                return pct, status in ("charging", "full")
            except (OSError, ValueError):
                continue
        return None

    def sample(self):
        mem = self.memory()
        return {
            "cpu": self.cpu_percent(),
            "mem": (100.0 * mem[0] / mem[1]) if mem and mem[1] else None,
            "mem_used": mem[0] if mem else None,
            "mem_total": mem[1] if mem else None,
            "battery": self.battery(),
        }
