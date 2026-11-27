"""The windows of programs on X11, when the shell is the only thing on the
screen (no window manager).

Without a window manager nobody moves, raises or closes windows, so the
shell does it: a program's window is put in the work area (between the
status bar and the navigation bar, which stay visible and usable), raised
when the program is chosen, and asked to close the polite way
(WM_DELETE_WINDOW). The shell's own window is raised to show the home
screen. Windows are matched to programs by _NET_WM_PID.

Only libX11 through ctypes; X11.open() is None where there is no X display
(Windows, tests, the dummy driver).
"""
import ctypes
import ctypes.util
import os

Window = ctypes.c_ulong
Atom = ctypes.c_ulong


class XWindowAttributes(ctypes.Structure):
    _fields_ = [("x", ctypes.c_int), ("y", ctypes.c_int), ("width", ctypes.c_int), ("height", ctypes.c_int),
                ("border_width", ctypes.c_int), ("depth", ctypes.c_int), ("visual", ctypes.c_void_p),
                ("root", Window), ("class_", ctypes.c_int), ("bit_gravity", ctypes.c_int),
                ("win_gravity", ctypes.c_int), ("backing_store", ctypes.c_int),
                ("backing_planes", ctypes.c_ulong), ("backing_pixel", ctypes.c_ulong),
                ("save_under", ctypes.c_int), ("colormap", ctypes.c_ulong), ("map_installed", ctypes.c_int),
                ("map_state", ctypes.c_int), ("all_event_masks", ctypes.c_long),
                ("your_event_mask", ctypes.c_long), ("do_not_propagate_mask", ctypes.c_long),
                ("override_redirect", ctypes.c_int), ("screen", ctypes.c_void_p)]


class XClientMessageEvent(ctypes.Structure):
    _fields_ = [("type", ctypes.c_int), ("serial", ctypes.c_ulong), ("send_event", ctypes.c_int),
                ("display", ctypes.c_void_p), ("window", Window), ("message_type", Atom),
                ("format", ctypes.c_int), ("l", ctypes.c_long * 5)]


class XEvent(ctypes.Union):
    _fields_ = [("xclient", XClientMessageEvent), ("pad", ctypes.c_long * 24)]


IS_VIEWABLE = 2
CLIENT_MESSAGE = 33
REVERT_TO_PARENT = 2
XA_CARDINAL = 6
XC_LEFT_PTR = 68          # in X's built-in cursor font


def process_tree(pid):
    """pid and every process started under it (Linux /proc)."""
    children = {}
    try:
        names = os.listdir("/proc")
    except OSError:
        return {pid}
    for n in names:
        if not n.isdigit():
            continue
        try:
            with open("/proc/%s/stat" % n, "rb") as f:
                stat = f.read()
            ppid = int(stat[stat.rindex(b")") + 2:].split()[1])
        except (OSError, ValueError, IndexError):
            continue
        children.setdefault(ppid, []).append(int(n))
    out, todo = set(), [pid]
    while todo:
        p = todo.pop()
        if p not in out:
            out.add(p)
            todo.extend(children.get(p, ()))
    return out


class X11:
    def __init__(self, lib, dpy):
        self.x = lib
        self.dpy = dpy
        self.root = lib.XDefaultRootWindow(dpy)
        self._atoms = {}

    @classmethod
    def open(cls):
        if not os.environ.get("DISPLAY") or os.name != "posix":
            return None
        name = ctypes.util.find_library("X11") or "libX11.so.6"
        try:
            lib = ctypes.CDLL(name)
        except OSError:
            return None
        lib.XOpenDisplay.restype = ctypes.c_void_p
        lib.XOpenDisplay.argtypes = [ctypes.c_char_p]
        lib.XDefaultRootWindow.restype = Window
        lib.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        lib.XInternAtom.restype = Atom
        lib.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
        lib.XQueryTree.argtypes = [ctypes.c_void_p, Window, ctypes.POINTER(Window), ctypes.POINTER(Window),
                                   ctypes.POINTER(ctypes.POINTER(Window)), ctypes.POINTER(ctypes.c_uint)]
        lib.XGetWindowAttributes.argtypes = [ctypes.c_void_p, Window, ctypes.POINTER(XWindowAttributes)]
        lib.XGetWindowProperty.argtypes = [ctypes.c_void_p, Window, Atom, ctypes.c_long, ctypes.c_long,
                                           ctypes.c_int, Atom, ctypes.POINTER(Atom), ctypes.POINTER(ctypes.c_int),
                                           ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong),
                                           ctypes.POINTER(ctypes.c_void_p)]
        lib.XFree.argtypes = [ctypes.c_void_p]
        for fn in ("XMoveResizeWindow",):
            getattr(lib, fn).argtypes = [ctypes.c_void_p, Window, ctypes.c_int, ctypes.c_int,
                                         ctypes.c_uint, ctypes.c_uint]
        for fn in ("XMapRaised", "XRaiseWindow", "XLowerWindow"):
            getattr(lib, fn).argtypes = [ctypes.c_void_p, Window]
        lib.XSetInputFocus.argtypes = [ctypes.c_void_p, Window, ctypes.c_int, ctypes.c_ulong]
        lib.XSendEvent.argtypes = [ctypes.c_void_p, Window, ctypes.c_int, ctypes.c_long, ctypes.POINTER(XEvent)]
        lib.XFlush.argtypes = [ctypes.c_void_p]
        lib.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
        # a vanished window must not end the shell
        handler = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)(lambda d, e: 0)
        lib.XSetErrorHandler(handler)
        dpy = lib.XOpenDisplay(None)
        if not dpy:
            return None
        x = cls(lib, dpy)
        x._handler = handler            # kept alive while the display is
        return x

    def atom(self, name):
        if name not in self._atoms:
            self._atoms[name] = self.x.XInternAtom(self.dpy, name.encode(), 0)
        return self._atoms[name]

    def toplevels(self):
        """The windows directly on the root window, bottom first."""
        r, p = Window(), Window()
        kids = ctypes.POINTER(Window)()
        n = ctypes.c_uint()
        if not self.x.XQueryTree(self.dpy, self.root, ctypes.byref(r), ctypes.byref(p), ctypes.byref(kids),
                                 ctypes.byref(n)):
            return []
        out = [kids[i] for i in range(n.value)]
        if kids:
            self.x.XFree(kids)
        return out

    def pid_of(self, win):
        t, fmt = Atom(), ctypes.c_int()
        n, after = ctypes.c_ulong(), ctypes.c_ulong()
        data = ctypes.c_void_p()
        ok = self.x.XGetWindowProperty(self.dpy, win, self.atom("_NET_WM_PID"), 0, 1, 0, XA_CARDINAL,
                                       ctypes.byref(t), ctypes.byref(fmt), ctypes.byref(n), ctypes.byref(after),
                                       ctypes.byref(data))
        pid = None
        if ok == 0 and data.value and n.value >= 1 and fmt.value == 32:
            pid = ctypes.cast(data, ctypes.POINTER(ctypes.c_ulong))[0]
        if data.value:
            self.x.XFree(data)
        return pid

    def shown(self, win):
        a = XWindowAttributes()
        if not self.x.XGetWindowAttributes(self.dpy, win, ctypes.byref(a)):
            return False
        return a.map_state == IS_VIEWABLE and not a.override_redirect and a.width > 1 and a.height > 1

    def arrow_on_root(self):
        """The normal arrow pointer for every window that sets none of its
        own (the shell's too); X's own default is an "X"."""
        self.x.XCreateFontCursor.restype = ctypes.c_ulong
        self.x.XCreateFontCursor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        self.x.XDefineCursor.argtypes = [ctypes.c_void_p, Window, ctypes.c_ulong]
        cursor = self.x.XCreateFontCursor(self.dpy, XC_LEFT_PTR)
        if cursor:
            self.x.XDefineCursor(self.dpy, self.root, cursor)
            self.x.XFlush(self.dpy)
        return cursor

    def own_window(self):
        """This process's own top-level window (SDL sets _NET_WM_PID), or None."""
        me = os.getpid()
        for w in reversed(self.toplevels()):
            if self.pid_of(w) == me:
                return w
        return None

    def windows_of(self, pids):
        """The visible top-level windows of these processes."""
        return [w for w in self.toplevels() if self.pid_of(w) in pids and self.shown(w)]

    def place(self, win, rect):
        x, y, w, h = rect
        self.x.XMoveResizeWindow(self.dpy, win, int(x), int(y), max(1, int(w)), max(1, int(h)))
        self.x.XFlush(self.dpy)

    def front(self, win):
        """Raise a window and give it the keyboard."""
        self.x.XMapRaised(self.dpy, win)
        self.x.XSetInputFocus(self.dpy, win, REVERT_TO_PARENT, 0)
        self.x.XFlush(self.dpy)

    def close(self, win):
        """Ask a window to close (WM_DELETE_WINDOW)."""
        ev = XEvent()
        ev.xclient.type = CLIENT_MESSAGE
        ev.xclient.window = win
        ev.xclient.message_type = self.atom("WM_PROTOCOLS")
        ev.xclient.format = 32
        ev.xclient.l[0] = self.atom("WM_DELETE_WINDOW")
        self.x.XSendEvent(self.dpy, win, 0, 0, ctypes.byref(ev))
        self.x.XFlush(self.dpy)
