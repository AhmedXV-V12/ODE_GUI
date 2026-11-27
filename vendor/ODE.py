# ODE - a ready-made UI layer for pygame programs.
# Copyright (C) 2025-2026 AhmedXV-V12
#
# This program is free software: you can redistribute it and/or modify it
# under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or (at your
# option) any later version.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY
# or FITNESS FOR A PARTICULAR PURPOSE. See the GNU Affero General Public
# License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""ODE - a ready-made UI layer that sits on top of pygame.

One file, one dependency (pygame). The 1.0 API (ODE, shapes, text_field,
apps_mODE, mouse, Tools) is kept as it was; 2.0 adds widgets, layouts,
windows, dialogs, themes, animation, Arabic text, focus navigation,
scenes and a file picker. See README.md and docs/ for the full guide.
"""
import os

# A fullscreen SDL window minimises itself when another window takes the
# focus. On window managers without a taskbar (openbox, kiosk sessions)
# nothing can bring it back and the screen stays black, so this is turned
# off before pygame is loaded. Set the variable yourself to override it.
os.environ.setdefault("SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS", "0")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import json
import string
import time
import pygame
from pygame import font  # noqa: F401  (kept from 1.0)
from datetime import datetime

__version__ = "2.0.0"
__all__ = [
    "ODE", "shapes", "text_field", "apps_mODE", "mouse", "Tools",
    "theme", "anim", "mix", "rtl", "is_rtl", "clipboard_get", "clipboard_put",
    "widget", "label", "button", "checkbox", "toggle", "slider", "progress_bar",
    "radio_group", "dropdown", "text_area", "image", "icon", "icons",
    "container", "column", "row", "grid", "spacer", "panel", "center",
    "scroll_panel", "scroll_list", "tabs", "menu_bar", "window", "dialog",
    "message_box", "confirm", "toast", "file_picker", "focus_manager",
    "scene", "app",
]

_HERE = os.path.dirname(os.path.abspath(__file__))
_WIN_FONTS = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")


def _first_existing(paths):
    for p in paths:
        if p and os.path.exists(p):
            return p
    return None


def _font_candidates(kind):
    """Font search order: the fonts/ folder next to ODE.py first, then the
    usual Linux, Windows and macOS places. None means pygame's own font."""
    here = os.path.join(_HERE, "fonts")
    lin = "/usr/share/fonts/truetype"
    table = {
        "regular": [
            os.path.join(here, "LiberationSans-Regular.ttf"),
            lin + "/liberation/LiberationSans-Regular.ttf",
            lin + "/liberation2/LiberationSans-Regular.ttf",
            lin + "/dejavu/DejaVuSans.ttf",
            os.path.join(_WIN_FONTS, "arial.ttf"),
            os.path.join(_WIN_FONTS, "segoeui.ttf"),
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/Library/Fonts/Arial.ttf",
        ],
        "bold": [
            os.path.join(here, "LiberationSans-Bold.ttf"),
            lin + "/liberation/LiberationSans-Bold.ttf",
            lin + "/liberation2/LiberationSans-Bold.ttf",
            lin + "/dejavu/DejaVuSans-Bold.ttf",
            os.path.join(_WIN_FONTS, "arialbd.ttf"),
            os.path.join(_WIN_FONTS, "segoeuib.ttf"),
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        ],
        "mono": [
            os.path.join(here, "LiberationMono-Regular.ttf"),
            lin + "/liberation/LiberationMono-Regular.ttf",
            lin + "/dejavu/DejaVuSansMono.ttf",
            os.path.join(_WIN_FONTS, "consola.ttf"),
            os.path.join(_WIN_FONTS, "cour.ttf"),
            "/System/Library/Fonts/Menlo.ttc",
        ],
        "arabic": [
            os.path.join(here, "DejaVuSans.ttf"),
            lin + "/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
            os.path.join(_WIN_FONTS, "arial.ttf"),
            os.path.join(_WIN_FONTS, "tahoma.ttf"),
            "/System/Library/Fonts/Supplemental/Arial.ttf",
        ],
        "arabic_bold": [
            os.path.join(here, "DejaVuSans-Bold.ttf"),
            lin + "/dejavu/DejaVuSans-Bold.ttf",
            os.path.join(_WIN_FONTS, "arialbd.ttf"),
            os.path.join(_WIN_FONTS, "tahomabd.ttf"),
        ],
    }
    return table[kind]


# ----------------------------------------------------------------------
# Arabic text: letter shaping + right-to-left ordering, no extra packages
# ----------------------------------------------------------------------
# letter -> (isolated, final, initial, medial); two entries = joins only
# to the letter before it.
_AR_FORMS = {}


def _dual(ch, base):
    _AR_FORMS[ch] = (chr(base), chr(base + 1), chr(base + 2), chr(base + 3))


def _right(ch, base):
    _AR_FORMS[ch] = (chr(base), chr(base + 1))


_AR_FORMS["\u0621"] = ("\uFE80",)
for _c, _b in (("\u0622", 0xFE81), ("\u0623", 0xFE83), ("\u0624", 0xFE85),
               ("\u0625", 0xFE87), ("\u0627", 0xFE8D), ("\u0629", 0xFE93),
               ("\u062F", 0xFEA9), ("\u0630", 0xFEAB), ("\u0631", 0xFEAD),
               ("\u0632", 0xFEAF), ("\u0648", 0xFEED), ("\u0649", 0xFEEF),
               ("\u0698", 0xFB8A)):
    _right(_c, _b)
for _c, _b in (("\u0626", 0xFE89), ("\u0628", 0xFE8F), ("\u062A", 0xFE95),
               ("\u062B", 0xFE99), ("\u062C", 0xFE9D), ("\u062D", 0xFEA1),
               ("\u062E", 0xFEA5), ("\u0633", 0xFEB1), ("\u0634", 0xFEB5),
               ("\u0635", 0xFEB9), ("\u0636", 0xFEBD), ("\u0637", 0xFEC1),
               ("\u0638", 0xFEC5), ("\u0639", 0xFEC9), ("\u063A", 0xFECD),
               ("\u0641", 0xFED1), ("\u0642", 0xFED5), ("\u0643", 0xFED9),
               ("\u0644", 0xFEDD), ("\u0645", 0xFEE1), ("\u0646", 0xFEE5),
               ("\u0647", 0xFEE9), ("\u064A", 0xFEF1), ("\u067E", 0xFB56),
               ("\u0686", 0xFB7A), ("\u06A9", 0xFB8E), ("\u06AF", 0xFB92),
               ("\u06CC", 0xFBFC)):
    _dual(_c, _b)
_TATWEEL = "\u0640"
# lam + alef -> (isolated, final)
_LAM_ALEF = {"\u0622": ("\uFEF5", "\uFEF6"), "\u0623": ("\uFEF7", "\uFEF8"),
             "\u0625": ("\uFEF9", "\uFEFA"), "\u0627": ("\uFEFB", "\uFEFC")}
_MIRROR = {"(": ")", ")": "(", "[": "]", "]": "[", "{": "}", "}": "{",
           "<": ">", ">": "<", "\u00AB": "\u00BB", "\u00BB": "\u00AB"}


def _is_mark(ch):
    o = ord(ch)
    return 0x064B <= o <= 0x065F or o == 0x0670 or 0x06D6 <= o <= 0x06ED


def _is_rtl_char(ch):
    o = ord(ch)
    return (0x0590 <= o <= 0x08FF or 0xFB1D <= o <= 0xFDFF
            or 0xFE70 <= o <= 0xFEFF)


def is_rtl(text):
    """True when the text has Arabic (or Hebrew) letters in it."""
    return any(_is_rtl_char(c) for c in str(text))


def _joins_next(ch):
    return ch == _TATWEEL or len(_AR_FORMS.get(ch, ())) == 4


def _shape(text):
    """Replace Arabic letters by their joined (presentation) forms."""
    out = []
    n = len(text)
    i = 0
    while i < n:
        ch = text[i]
        if ch not in _AR_FORMS:
            out.append(ch)
            i += 1
            continue
        # neighbours, skipping harakat
        p = i - 1
        while p >= 0 and _is_mark(text[p]):
            p -= 1
        prev = text[p] if p >= 0 else ""
        q = i + 1
        while q < n and _is_mark(text[q]):
            q += 1
        nxt = text[q] if q < n else ""
        joined_before = bool(prev) and _joins_next(prev)
        if ch == "\u0644" and nxt in _LAM_ALEF:
            out.append(_LAM_ALEF[nxt][1 if joined_before else 0])
            out.extend(text[i + 1:q])   # harakat that sat on the lam
            i = q + 1
            continue
        forms = _AR_FORMS[ch]
        joined_after = len(forms) == 4 and (nxt in _AR_FORMS or nxt == _TATWEEL)
        if len(forms) == 1:
            out.append(forms[0])
        elif joined_before and joined_after:
            out.append(forms[3])
        elif joined_after:
            out.append(forms[2])
        elif joined_before:
            out.append(forms[1])
        else:
            out.append(forms[0])
        i += 1
    return "".join(out)


def _bidi_line(text):
    """Visual order for one line whose base direction is right-to-left."""
    kinds = []
    for c in text:
        if _is_rtl_char(c) or _is_mark(c):
            kinds.append("R")
        elif c.isalnum():
            kinds.append("L")
        else:
            kinds.append("N")
    # neutral characters take the direction around them, else the base (R)
    n = len(kinds)
    for i in range(n):
        if kinds[i] != "N":
            continue
        a = next((kinds[j] for j in range(i - 1, -1, -1) if kinds[j] != "N"), "R")
        b = next((kinds[j] for j in range(i + 1, n) if kinds[j] != "N"), "R")
        kinds[i] = a if a == b else "R"
    runs = []
    for c, k in zip(text, kinds):
        if runs and runs[-1][0] == k:
            runs[-1][1].append(c)
        else:
            runs.append([k, [c]])
    out = []
    for k, chars in reversed(runs):
        if k == "L":
            out.append("".join(chars))
            continue
        # reverse whole clusters so harakat stay after their letter
        clusters = []
        for c in chars:
            if _is_mark(c) and clusters:
                clusters[-1] += c
            else:
                clusters.append(_MIRROR.get(c, c))
        out.append("".join(reversed(clusters)))
    return "".join(out)


def rtl(text):
    """Return Arabic text ready to be drawn: joined letters, right-to-left
    order. Text without Arabic comes back unchanged."""
    text = str(text)
    if not is_rtl(text):
        return text
    return "\n".join(_bidi_line(_shape(line)) for line in text.split("\n"))


# ----------------------------------------------------------------------
# Clipboard (SDL clipboard when it works, a private one otherwise)
# ----------------------------------------------------------------------
_CLIPBOARD = [""]


def clipboard_put(text):
    _CLIPBOARD[0] = str(text)
    try:
        if hasattr(pygame.scrap, "put_text"):
            pygame.scrap.put_text(_CLIPBOARD[0])
    except Exception:
        pass


def clipboard_get():
    try:
        if hasattr(pygame.scrap, "get_text"):
            t = pygame.scrap.get_text()
            if t:
                return t.replace("\r\n", "\n").replace("\x00", "")
    except Exception:
        pass
    return _CLIPBOARD[0]


# ----------------------------------------------------------------------
# Colours, themes and animation
# ----------------------------------------------------------------------
def mix(a, b, t):
    """Blend two colours; t=0 gives a, t=1 gives b."""
    t = max(0.0, min(1.0, float(t)))
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


_THEMES = {
    # The ODE look: black screen, dark grey boxes, white text and focus.
    "dark": {
        "name": "dark",
        "bg": (0, 0, 0), "surface": (30, 30, 30), "surface_hover": (45, 45, 48),
        "surface_pressed": (62, 62, 66), "surface_alt": (50, 50, 55),
        "border": (169, 169, 169), "border_focus": (255, 255, 255),
        "text": (255, 255, 255), "text_muted": (200, 200, 200),
        "text_disabled": (110, 110, 110),
        "accent": (255, 255, 255), "accent_hover": (215, 215, 215),
        "accent_text": (0, 0, 0), "selection": (80, 80, 92),
        "success": (0, 190, 110), "warning": (255, 165, 0),
        "danger": (225, 60, 60), "info": (90, 160, 255),
        "shadow": (0, 0, 0), "dim": (0, 0, 0, 150),
        "tooltip_bg": (230, 230, 230), "tooltip_text": (0, 0, 0),
        "radius": 10, "small_radius": 6, "font_size": 22, "small_font_size": 18,
        "padding": 12, "spacing": 10, "anim_speed": 0.14,
    },
    "light": {
        "name": "light",
        "bg": (244, 244, 246), "surface": (255, 255, 255),
        "surface_hover": (234, 234, 239), "surface_pressed": (218, 218, 226),
        "surface_alt": (226, 226, 232), "border": (176, 176, 184),
        "border_focus": (0, 0, 0), "text": (20, 20, 22),
        "text_muted": (90, 90, 96), "text_disabled": (170, 170, 175),
        "accent": (0, 0, 0), "accent_hover": (55, 55, 60),
        "accent_text": (255, 255, 255), "selection": (200, 210, 232),
        "shadow": (120, 120, 130), "dim": (0, 0, 0, 110),
        "tooltip_bg": (30, 30, 30), "tooltip_text": (255, 255, 255),
    },
}


class theme(dict):
    """Colours and sizes every widget reads when it draws.

    theme("dark"), theme("light"), theme("my_theme.json") or theme({...}).
    Keys missing from a light/JSON theme come from "dark". Change the live
    one with ODE().set_theme(...).
    """

    def __init__(self, source="dark", **overrides):
        data = dict(_THEMES["dark"])
        if isinstance(source, dict):
            data.update(source)
        elif source in _THEMES:
            data.update(_THEMES[source])
        elif isinstance(source, str) and os.path.exists(source):
            data.update(theme._read(source))
        else:
            raise ValueError("unknown theme: %r" % (source,))
        data.update(overrides)
        for k, v in list(data.items()):
            if isinstance(v, list):
                data[k] = tuple(v)
        super().__init__(data)

    @staticmethod
    def _read(path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        base = data.pop("extends", None)
        if base:
            if base in _THEMES:
                merged = dict(_THEMES[base])
            else:
                merged = theme._read(os.path.join(os.path.dirname(path), base))
            merged.update(data)
            data = merged
        return data

    @classmethod
    def load(cls, path):
        return cls(path)

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump({k: list(v) if isinstance(v, tuple) else v
                       for k, v in self.items()}, f, indent=2)

    def __getattr__(self, key):
        try:
            return self[key]
        except KeyError:
            raise AttributeError(key)


def _ease_out(t):
    return 1 - (1 - t) ** 3


class anim:
    """A number that slides to a new target over time.

    Time based, so it needs no update call: a = anim(0); a.to(1);
    a.value moves from 0 to 1 in `duration` seconds (theme anim_speed by
    default) with an ease-out curve.
    """

    def __init__(self, value=0.0, duration=None, ease=_ease_out):
        self.target = float(value)
        self._from = float(value)
        self._t0 = 0.0
        self.duration = duration
        self.ease = ease

    def to(self, target, duration=None):
        target = float(target)
        if target != self.target:
            self._from = self.value
            self.target = target
            self._t0 = time.monotonic()
            if duration is not None:
                self.duration = duration

    def set(self, value):
        self.target = self._from = float(value)

    @property
    def value(self):
        dur = self.duration
        if dur is None:
            dur = ODE().theme.get("anim_speed", 0.14)
        if dur <= 0:
            return self.target
        p = (time.monotonic() - self._t0) / dur
        if p >= 1:
            return self.target
        return self._from + (self.target - self._from) * self.ease(max(0.0, p))

    @property
    def done(self):
        return self.value == self.target


# ----------------------------------------------------------------------
# ODE core (1.0 API kept)
# ----------------------------------------------------------------------
class ODE:

    _instance = None
    _resource_manager = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        # colours
        self.WHITE = (255, 255, 255)
        self.BLACK = (0, 0, 0)
        self.RED = (255, 0, 0)
        self.GREEN = (0, 255, 0)
        self.BLUE = (0, 0, 255)
        self.GRAY = (200, 200, 200)
        self.YELLOW = (255, 255, 0)
        self.ORANGE = (255, 165, 0)
        self.PURPLE = (128, 0, 128)
        self.CYAN = (0, 255, 255)
        self.PINK = (255, 192, 203)
        self.BROWN = (165, 42, 42)
        self.DARK_GREEN = (0, 100, 0)
        self.DARK_BLUE = (0, 0, 139)
        self.LIGHT_GRAY = (211, 211, 211)
        self.DARK_GRAY = (169, 169, 169)

        # design size (the real size comes from size() once the screen is open)
        self.SCREEN_WIDTH = 1920
        self.SCREEN_HEIGHT = 1080

        # paths
        self.DIR = os.path.dirname(os.path.abspath(__file__))
        # Liberation Sans (SIL Open Font License) has Arial's metrics; it is
        # shipped in fonts/. DejaVu Sans is used for Arabic text.
        self.FONT_PATH = _first_existing(_font_candidates("regular"))
        self.BOLD_FONT_PATH = _first_existing(_font_candidates("bold")) or self.FONT_PATH
        self.MONO_FONT_PATH = _first_existing(_font_candidates("mono")) or self.FONT_PATH
        self.ARABIC_FONT_PATH = _first_existing(_font_candidates("arabic")) or self.FONT_PATH
        self.ARABIC_BOLD_FONT_PATH = (_first_existing(_font_candidates("arabic_bold"))
                                      or self.ARABIC_FONT_PATH)

        # short names used across ODE
        self.dexpy = pygame
        self.ifelx = os

        # state
        self._initialized = True
        self._pygame_initialized = False
        self._screen = None
        self._clock = None
        self._font_cache = {}
        self._image_cache = {}
        self._config = {"size": None, "fullscreen": True, "title": "ODE",
                        "resizable": False, "icon": None}
        self.theme = theme("dark")
        self._overlays = None
        self._focus = None
        self.app = None

        if ODE._resource_manager is None:
            ODE._resource_manager = _ResourceManager(self)

    def get_resource_manager(self):
        """The shared font/image cache."""
        if ODE._resource_manager is None:
            ODE._resource_manager = _ResourceManager(self)
        return ODE._resource_manager

    def start(self):
        """Initialise pygame once."""
        if not self._pygame_initialized:
            self.dexpy.init()
            self.dexpy.font.init()
            self._pygame_initialized = True

    def configure(self, size=None, fullscreen=None, title=None, resizable=None, icon=None):
        """Choose how screen() opens the display.

        By default ODE opens a fullscreen window at the desktop size (as 1.0
        did). configure(size=(1280, 720), fullscreen=False) gives a normal
        window; resizable=True lets the user resize it. Calling it while the
        screen is open applies the change at once.
        """
        if size is not None:
            self._config["size"] = tuple(size)
            if fullscreen is None:
                fullscreen = False
        if fullscreen is not None:
            self._config["fullscreen"] = bool(fullscreen)
        if title is not None:
            self._config["title"] = str(title)
        if resizable is not None:
            self._config["resizable"] = bool(resizable)
        if icon is not None:
            self._config["icon"] = icon
        if self._screen is not None:
            self._screen = None
            self.screen()
        return self

    def screen(self):
        """The display surface (opened once)."""
        if self._screen is None:
            self.start()
            if not self.dexpy.display.get_init():
                self.dexpy.display.init()
            cfg = self._config
            if cfg["fullscreen"]:
                info = self.dexpy.display.Info()
                size = (info.current_w, info.current_h)
                flags = self.dexpy.FULLSCREEN
            else:
                size = cfg["size"] or (1280, 720)
                flags = self.dexpy.RESIZABLE if cfg["resizable"] else 0
            self._screen = self.dexpy.display.set_mode(size, flags)
            self.dexpy.display.set_caption(cfg["title"])
            if cfg["icon"]:
                try:
                    self.dexpy.display.set_icon(self.dexpy.image.load(cfg["icon"]))
                except Exception:
                    pass
            self.dexpy.key.set_repeat(400, 40)
            try:
                pygame.scrap.init()
            except Exception:
                pass
        return self._screen

    def size(self):
        """Current width and height of the screen."""
        surf = self.dexpy.display.get_surface() if self._screen is not None else None
        if surf is not None:
            self._screen = surf
            return surf.get_size()
        return (self.SCREEN_WIDTH, self.SCREEN_HEIGHT)

    def release_screen(self):
        """Close the window and hand the display to another program (for
        example a GTK tool started from your app)."""
        if self._screen is not None:
            self.dexpy.display.quit()
            self._screen = None
            # converted images belong to the old window, reload them later
            self.get_resource_manager().clear_images()

    def restore_screen(self):
        """Reopen the window after the other program is done."""
        screen = self.screen()
        self.dexpy.event.clear()
        return screen

    def get_font(self, arabic=True):
        """Path of the main font (kept from 1.0; see font_path())."""
        return self.FONT_PATH

    def font_path(self, bold=False, mono=False, arabic=False):
        if arabic:
            return self.ARABIC_BOLD_FONT_PATH if bold else self.ARABIC_FONT_PATH
        if mono:
            return self.MONO_FONT_PATH
        return self.BOLD_FONT_PATH if bold else self.FONT_PATH

    def clock(self):
        """The shared pygame clock."""
        if self._clock is None:
            self._clock = self.dexpy.time.Clock()
        return self._clock

    # -- text -----------------------------------------------------------
    def font_for(self, text, size, bold=False, mono=False):
        """(font, text to draw) for a string: Arabic text gets the Arabic
        font and is shaped and put in right-to-left order."""
        self.start()
        text = str(text)
        arabic = is_rtl(text)
        shown = rtl(text) if arabic else text
        path = self.font_path(bold=bold, mono=mono and not arabic, arabic=arabic)
        return self.get_resource_manager().get_font(int(size), path), shown

    def render_text(self, text, size, color, bold=False, mono=False):
        f, shown = self.font_for(text, size, bold, mono)
        return f.render(shown, True, color)

    def text_size(self, text, size, bold=False, mono=False):
        f, shown = self.font_for(text, size, bold, mono)
        return f.size(shown)

    def set_theme(self, source="dark", **overrides):
        """Switch the theme for every widget: a name, a JSON path, a dict
        or a theme object."""
        self.theme = source if isinstance(source, theme) and not overrides \
            else theme(source, **overrides)
        return self.theme

    @property
    def overlays(self):
        """Popups, windows, dialogs, tooltips and toasts drawn on top."""
        if self._overlays is None:
            self._overlays = _Overlays()
        return self._overlays

    @property
    def focus(self):
        """Keyboard focus (Tab / Shift+Tab) for every widget."""
        if self._focus is None:
            self._focus = focus_manager()
        return self._focus

    def handle_event(self, event):
        """For your own loop: let focus and overlays see the event first.
        Returns True when it was used and your widgets should skip it."""
        if self.focus.handle_event(event):
            return True
        return self.overlays.handle_event(event)

    def draw_overlays(self, surface):
        """For your own loop: draw windows, popups, tooltips and toasts."""
        self.overlays.draw(surface)


class _ResourceManager:
    """Font and image cache."""

    def __init__(self, ode):
        self.ode = ode
        self._font_cache = {}
        self._image_cache = {}

    def get_font(self, font_size, font_path=None):
        """A cached pygame Font."""
        if font_path is None:
            font_path = self.ode.get_font()

        cache_key = (font_path, font_size)

        if cache_key not in self._font_cache:
            self._font_cache[cache_key] = self.ode.dexpy.font.Font(font_path, font_size)

        return self._font_cache[cache_key]

    def get_image(self, image_path, scale_to=None):
        """A cached image, optionally scaled."""
        cache_key = (image_path, scale_to)

        if cache_key not in self._image_cache:
            image = self.ode.dexpy.image.load(image_path)
            if self.ode.dexpy.display.get_surface() is not None:
                image = image.convert_alpha()
            if scale_to:
                image = self.ode.dexpy.transform.smoothscale(image, scale_to)
            self._image_cache[cache_key] = image

        return self._image_cache[cache_key]

    def clear_cache(self):
        """Forget all fonts and images."""
        self._font_cache.clear()
        self._image_cache.clear()

    def clear_images(self):
        """Forget the images only (fonts stay valid when the window closes)."""
        self._image_cache.clear()


class shapes:
    def __init__(self):
        self.ode = ODE()
        self.ode.start()
        self.resource_manager = self.ode.get_resource_manager()

#______________________________________________________________________
#|______________shapes______________________________2025/2026_________|
    def text(self, surface, text, font_size, color, x, y, align=0):
        """Draw text at (x, y). align: 0 = x is the left edge, 1 = x is the
        centre, 2 = x is the right edge. Arabic text is shaped for you."""
        text_surf = self.ode.render_text(text, font_size, color)
        if align == 1:
            x -= text_surf.get_width() // 2
        elif align == 2:
            x -= text_surf.get_width()
        surface.blit(text_surf, (x, y))
        return text_surf

    def block_with_border_radius(self, surface, color, rect, border_radius=0):
        return self.ode.dexpy.draw.rect(surface, color, rect, border_radius=border_radius)

    def block(self, surface, color, rect, width=0):
        return self.ode.dexpy.draw.rect(surface, color, rect, width)

    def circle(self, surface, color, center, radius):
        return self.ode.dexpy.draw.circle(surface, color, center, radius)

    def rectangle(self, surface, color, rect):
        return self.ode.dexpy.draw.rect(surface, color, rect)

    def button(self, surface, x, y, width, height, color, text="", font_size=24, text_color=(0,0,0), border_radius=8):

        rect = pygame.Rect(x, y, width, height)
        self.block_with_border_radius(surface, color, rect, border_radius)

        if text:
            text_surf = self.ode.render_text(text, font_size, text_color)
            text_rect = text_surf.get_rect(center=rect.center)
            surface.blit(text_surf, text_rect)

        return rect

    def is_button_clicked(self, rect, event):

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if rect.collidepoint(event.pos):
                return True
        return False

    def wrap(self, text, font_size, width):
        """Split text into lines that fit in `width` pixels."""
        lines = []
        for paragraph in str(text).split("\n"):
            line = ""
            for word in paragraph.split(" "):
                candidate = word if not line else line + " " + word
                if self.ode.text_size(candidate, font_size)[0] <= width or not line:
                    line = candidate
                else:
                    lines.append(line)
                    line = word
            lines.append(line)
        return lines

    def text_wrapped(self, surface, text, font_size, color, x, y, width, line_gap=6, align="auto"):
        """Draw text wrapped inside `width`; returns the height used.
        align: "left", "center", "right", or "auto" (Arabic lines go right)."""
        font_obj = self.resource_manager.get_font(font_size)
        line_h = font_obj.get_linesize() + line_gap
        lines = self.wrap(text, font_size, width)
        for i, line in enumerate(lines):
            surf = self.ode.render_text(line, font_size, color)
            a = align if align != "auto" else ("right" if is_rtl(line) else "left")
            lx = x
            if a == "center":
                lx = x + (width - surf.get_width()) // 2
            elif a == "right":
                lx = x + width - surf.get_width()
            surface.blit(surf, (lx, y + i * line_h))
        return len(lines) * line_h

    def text_fit(self, surface, text, font_size, color, x, y, width):
        """Draw one line, cut with "..." when it is wider than `width`."""
        text = str(text)
        if self.ode.text_size(text, font_size)[0] > width:
            while text and self.ode.text_size(text + "...", font_size)[0] > width:
                text = text[:-1]
            text += "..."
        surface.blit(self.ode.render_text(text, font_size, color), (x, y))

    # -- added in 2.0 ---------------------------------------------------
    def border(self, surface, color, rect, width=1, border_radius=0):
        """Outline only."""
        return pygame.draw.rect(surface, color, rect, width, border_radius=border_radius)

    def line(self, surface, color, start, end, width=1):
        return pygame.draw.line(surface, color, start, end, width)

    def shadow(self, surface, rect, border_radius=10, size=12, color=(0, 0, 0), strength=110):
        """Soft shadow under a box."""
        rect = pygame.Rect(rect)
        glow = pygame.Surface((rect.w + size * 2, rect.h + size * 2), pygame.SRCALPHA)
        steps = max(1, size // 2)
        for i in range(steps):
            a = int(strength * (1 - i / steps) ** 2 / steps * 2)
            r = pygame.Rect(i * 2, i * 2, glow.get_width() - i * 4, glow.get_height() - i * 4)
            pygame.draw.rect(glow, (*color[:3], max(0, min(255, a))), r,
                             border_radius=border_radius + size - i * 2)
        surface.blit(glow, (rect.x - size, rect.y - size + size // 3))

    def gradient(self, surface, rect, top, bottom):
        """Vertical colour gradient."""
        rect = pygame.Rect(rect)
        for i in range(rect.h):
            pygame.draw.line(surface, mix(top, bottom, i / max(1, rect.h - 1)),
                             (rect.x, rect.y + i), (rect.right - 1, rect.y + i))

    def icon(self, surface, name, rect, color=None, width=2):
        """Draw one of the built-in icons (see icons.NAMES)."""
        icons.draw(surface, name, rect, color or self.ode.theme["text"], width)

    def alpha_rect(self, surface, color, rect, border_radius=0):
        """A box with transparency, color = (r, g, b, a)."""
        rect = pygame.Rect(rect)
        s = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(s, color, s.get_rect(), border_radius=border_radius)
        surface.blit(s, rect.topleft)


class text_field:
    """One-line text input (names, user names, passwords...)."""

    focusable = True

    def __init__(self, label, value="", masked=False, max_len=63, allowed=None, lower=False):
        self.ode = ODE()
        self.resource_manager = self.ode.get_resource_manager()
        self.label = label
        self.value = value
        self.masked = masked
        self.max_len = max_len
        self.allowed = allowed          # allowed characters, or None for all printable ones
        self.lower = lower              # turn capitals into small letters while typing
        self.focused = False
        self.rect = None
        # 2.0: so it fits in layouts and focus navigation
        self.enabled = True
        self.visible = True
        self.tooltip = None
        self.parent = None
        self.weight = 0
        self._fixed = False
        self._slot = None

    def render(self, surface, x, y, width, height=52, font_size=22):
        t = self.ode.theme
        surface.blit(self.ode.render_text(self.label, 18, t["text_muted"]), (x, y))
        self.rect = pygame.Rect(x, y + 26, width, height)
        border = t["border_focus"] if self.focused else t["border"]
        pygame.draw.rect(surface, t["surface"], self.rect, border_radius=10)
        pygame.draw.rect(surface, border, self.rect, 2, border_radius=10)
        shown = "*" * len(self.value) if self.masked else self.value
        font_obj, shown = self.ode.font_for(shown, font_size)
        # show the end of the text when it is longer than the box
        while shown and font_obj.size(shown)[0] > width - 36:
            shown = shown[1:]
        text_surf = font_obj.render(shown, True, t["text"])
        ty = self.rect.y + (height - text_surf.get_height()) // 2
        surface.blit(text_surf, (x + 14, ty))
        if self.focused and int(time.time() * 2) % 2 == 0:
            cx = x + 16 + text_surf.get_width()
            pygame.draw.line(surface, t["text"], (cx, ty + 2), (cx, ty + text_surf.get_height() - 2), 2)
        return self.rect.bottom

    def handle_event(self, event):
        """Returns 'focus' when clicked, 'next' on Tab, 'submit' on Enter."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect and self.rect.collidepoint(event.pos):
                return "focus"
            return None
        if not self.focused:
            return None
        if event.type == pygame.TEXTINPUT:
            self._insert(event.text)
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE:
                self.value = self.value[:-1]
            elif event.key == pygame.K_TAB:
                return "next"
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return "submit"
            elif event.key == pygame.K_v and event.mod & pygame.KMOD_CTRL:
                self._insert(clipboard_get().split("\n")[0])
        return None

    def _insert(self, text):
        for ch in text:
            if len(self.value) >= self.max_len:
                break
            if self.lower:
                ch = ch.lower()
            if not ch.isprintable():
                continue
            if self.allowed is not None and ch not in self.allowed:
                continue
            self.value += ch

    # -- layout support (2.0) -------------------------------------------
    def pref_size(self):
        return (320, 26 + 52)

    def layout(self, rect):
        self._slot = pygame.Rect(rect)
        self.rect = pygame.Rect(self._slot.x, self._slot.y + 26, self._slot.w, 52)

    def walk(self):
        yield self

    def update(self, dt):
        pass

    def unhover(self):
        pass

    def draw(self, surface):
        if self._slot is not None:
            self.render(surface, self._slot.x, self._slot.y, self._slot.w)


class apps_mODE:
    def __init__(self):
        self.ode = ODE()
        self.ode.start()

    def files_home(self):
        return self.ode.ifelx.listdir(self.ode.ifelx.path.expanduser("~"))

    def list_dir(self, path=None, show_hidden=False, extensions=None):
        """(folders, files) in a folder, sorted, names only."""
        path = path or os.path.expanduser("~")
        folders, files = [], []
        try:
            names = os.listdir(path)
        except OSError:
            return [], []
        for name in names:
            if not show_hidden and name.startswith("."):
                continue
            full = os.path.join(path, name)
            if os.path.isdir(full):
                folders.append(name)
            elif extensions is None or os.path.splitext(name)[1].lower() in extensions:
                files.append(name)
        key = str.lower
        return sorted(folders, key=key), sorted(files, key=key)


def _arrow_cursor():
    """Arrow cursor drawn in code, used when mouse/m.png is missing."""
    s = pygame.Surface((22, 30), pygame.SRCALPHA)
    pts = [(1, 1), (1, 23), (7, 18), (11, 28), (15, 26), (11, 17), (19, 17)]
    pygame.draw.polygon(s, (255, 255, 255), pts)
    pygame.draw.polygon(s, (0, 0, 0), pts, 2)
    return s


class mouse:
    def __init__(self):
        self.ode = ODE()
        self.resource_manager = self.ode.get_resource_manager()
        self._mouse_image_cached = None

    def mouse_obj(self, screen):

        mouse_path = self.ode.ifelx.path.join(self.ode.DIR, "mouse", "m.png")
        backup_path = self.ode.ifelx.path.join(self.ode.DIR, "mouse", "m.bk.png")

        correct_path = mouse_path if self.ode.ifelx.path.exists(mouse_path) else backup_path

        if self.ode.ifelx.path.exists(correct_path):
            image = self.resource_manager.get_image(correct_path)
        else:
            image = _arrow_cursor()

        rect = image.get_rect()
        rect.topleft = self.ode.dexpy.mouse.get_pos()

        # hide the system pointer
        self.ode.dexpy.mouse.set_visible(False)

        def handle_event(event):
            if event.type == self.ode.dexpy.MOUSEMOTION:
                rect.topleft = event.pos

        def get_pos():
            return rect.topleft

        def update(surface):
            surface.blit(image, rect)

        return {
            "handle_event": handle_event,
            "get_pos": get_pos,
            "rect": rect,
            "image": image,
            "update": update
        }


class Tools:
    def __init__(self):
        self.ode = ODE()
        self.shapes = shapes()
        import time
        self.time = time

    def get_current_time(self):
        """Current time as HH:MM:SS."""
        return self.time.strftime("%H:%M:%S")

    def terminal(self, screen):
        # draws the terminal placeholder box
        terminal_rect = self.shapes.button(screen, 100, 100, 400, 300, self.ode.GRAY, "Terminal", 24, self.ode.BLACK)
        return terminal_rect

    def get_current_date(self):
        """Current date as YYYY-MM-DD."""
        return datetime.now().strftime("%Y-%m-%d")


# ======================================================================
# 2.0 widgets
# ======================================================================
def _call(cb, *args):
    if cb is not None:
        return cb(*args)
    return None


def _is_mouse(event):
    return event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION)


def _shift():
    return bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)


class widget:
    """Base of every 2.0 widget.

    rect: (x, y, w, h) to place it yourself; leave it out inside a layout.
    tooltip: text shown when the mouse rests on it.
    weight: in a row/column, share of the free space (0 = natural size).
    context_menu: [("Copy", callback), None, ("Paste", callback)] opened
    with a right click.

    Use it in your own loop like this:
        result = w.handle_event(event)   # for every event
        w.draw(screen)                   # every frame
    """

    focusable = False
    wants_tab = False

    def __init__(self, rect=None, tooltip=None, enabled=True, visible=True,
                 weight=0, min_size=None, context_menu=None):
        self.ode = ODE()
        self.ode.start()
        self.rect = pygame.Rect(rect) if rect is not None else pygame.Rect(0, 0, 0, 0)
        self._fixed = rect is not None
        self.tooltip = tooltip
        self.enabled = enabled
        self.visible = visible
        self.weight = weight
        self.min_size = min_size
        self.context_menu = context_menu
        self.parent = None
        self.focused = False
        self.hovered = False
        self.pressed = False
        self._hover = anim(0.0)
        self._press = anim(0.0, duration=0.08)

    # -- sizes ----------------------------------------------------------
    @property
    def theme(self):
        return self.ode.theme

    def default_size(self):
        return (160, 44)

    def pref_size(self):
        if self.min_size:
            return tuple(self.min_size)
        if self._fixed:
            return self.rect.size
        return self.default_size()

    def layout(self, rect):
        self.rect = pygame.Rect(rect)

    # -- tree -----------------------------------------------------------
    def children(self):
        return ()

    def walk(self):
        yield self
        for c in self.children():
            if getattr(c, "visible", True):
                yield from c.walk()

    def visible_rect(self):
        """The part of the widget not hidden by a scroll area."""
        r = pygame.Rect(self.rect)
        p = self.parent
        while p is not None:
            vp = getattr(p, "viewport", None)
            if vp is not None:
                r = r.clip(vp)
            p = getattr(p, "parent", None)
        return r

    def unhover(self):
        if self.hovered:
            self.hovered = False
            self._hover.to(0)
        for c in self.children():
            c.unhover()

    # -- events ---------------------------------------------------------
    def handle_event(self, event):
        if not self.visible:
            return None
        if event.type == pygame.MOUSEMOTION:
            inside = self.visible_rect().collidepoint(event.pos)
            if inside != self.hovered:
                self.hovered = inside
                self._hover.to(1 if inside else 0)
            if inside and self.tooltip:
                self.ode.overlays.hint(self)
        if not self.enabled:
            return None
        if (event.type == pygame.MOUSEBUTTONDOWN and event.button == 3
                and self.context_menu and self.visible_rect().collidepoint(event.pos)):
            self.ode.overlays.context_menu(self.context_menu, event.pos)
            return "menu"
        return self.on_event(event)

    def on_event(self, event):
        """Override: react to an event, return a result or None."""
        r = None
        for c in self.children():
            x = c.handle_event(event)
            if r is None and x is not None:
                r = x
        return r

    def update(self, dt):
        for c in self.children():
            c.update(dt)

    # -- drawing --------------------------------------------------------
    def draw(self, surface):
        if self.visible:
            self.paint(surface)

    def paint(self, surface):
        for c in self.children():
            c.draw(surface)

    def show_focus(self):
        return self.focused and self.ode.focus.keyboard

    def _ring(self, surface, rect=None, radius=None):
        if self.show_focus():
            r = pygame.Rect(rect or self.rect).inflate(6, 6)
            pygame.draw.rect(surface, self.theme["border_focus"], r, 2,
                             border_radius=(radius if radius is not None else self.theme["radius"]) + 3)

    def _text(self, surface, text, size, color, pos, anchor="topleft", bold=False, mono=False):
        surf = self.ode.render_text(text, size, color, bold=bold, mono=mono)
        r = surf.get_rect(**{anchor: pos})
        surface.blit(surf, r)
        return r


class label(widget):
    """Text. wrap=True wraps it in the width it gets; align "left",
    "center", "right" or "auto" (Arabic goes right)."""

    def __init__(self, text="", size=None, color=None, bold=False, align="auto",
                 wrap=False, mono=False, **kw):
        super().__init__(**kw)
        self.text = str(text)
        self.size = size
        self.color = color
        self.bold = bold
        self.align = align
        self.wrap = wrap
        self.mono = mono
        self._wrap_w = None

    def _size(self):
        return self.size or self.theme["font_size"]

    def _lines(self, width=None):
        if not self.wrap or not width:
            return self.text.split("\n")
        return shapes().wrap(self.text, self._size(), width)

    def default_size(self):
        size = self._size()
        lh = self.ode.get_resource_manager().get_font(size, self.ode.font_path(self.bold)).get_linesize()
        width = self._wrap_w or (self.rect.w if self.wrap and self.rect.w else None)
        lines = self._lines(width)
        w = max([self.ode.text_size(l, size, self.bold, self.mono)[0] for l in lines] + [0])
        if self.wrap and width:
            w = width
        return (w, lh * max(1, len(lines)))

    def layout(self, rect):
        super().layout(rect)
        if self.wrap:
            self._wrap_w = self.rect.w

    def paint(self, surface):
        size = self._size()
        color = self.color or (self.theme["text"] if self.enabled else self.theme["text_disabled"])
        lh = self.ode.get_resource_manager().get_font(size, self.ode.font_path(self.bold)).get_linesize()
        for i, line in enumerate(self._lines(self.rect.w)):
            surf = self.ode.render_text(line, size, color, self.bold, self.mono)
            a = self.align if self.align != "auto" else ("right" if is_rtl(line) else "left")
            x = self.rect.x
            if a == "center":
                x = self.rect.centerx - surf.get_width() // 2
            elif a == "right":
                x = self.rect.right - surf.get_width()
            surface.blit(surf, (x, self.rect.y + i * lh))


class button(widget):
    """A push button with hover, press and focus states.

    kind: "normal", "primary" (filled), "danger" or "flat".
    on_click() is called on click, Enter or Space; handle_event returns "click".
    """

    focusable = True

    def __init__(self, text="", on_click=None, kind="normal", icon=None,
                 font_size=None, radius=None, **kw):
        super().__init__(**kw)
        self.text = text
        self.on_click = on_click
        self.kind = kind
        self.icon = icon
        self.font_size = font_size
        self.radius = radius

    def default_size(self):
        fs = self.font_size or self.theme["font_size"]
        w = self.ode.text_size(self.text, fs)[0] if self.text else 0
        if self.icon:
            w += 24 + (8 if self.text else 0)
        return (max(44, w + self.theme["padding"] * 2 + 8), 44)

    def click(self):
        _call(self.on_click)
        return "click"

    def on_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.visible_rect().collidepoint(event.pos):
                self.pressed = True
                self._press.to(1)
                return "press"
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            was = self.pressed
            self.pressed = False
            self._press.to(0)
            if was and self.visible_rect().collidepoint(event.pos):
                return self.click()
        elif event.type == pygame.KEYDOWN and self.focused:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._press.set(1)
                self._press.to(0)
                return self.click()
        return None

    def _colors(self):
        t = self.theme
        if self.kind == "primary":
            base, hover, fg = t["accent"], t["accent_hover"], t["accent_text"]
        elif self.kind == "danger":
            base, hover, fg = t["danger"], mix(t["danger"], t["text"], 0.18), (255, 255, 255)
        elif self.kind == "flat":
            base, hover, fg = t["bg"], t["surface_hover"], t["text"]
        else:
            base, hover, fg = t["surface"], t["surface_hover"], t["text"]
        if not self.enabled:
            return mix(base, t["bg"], 0.5), t["text_disabled"]
        c = mix(base, hover, self._hover.value)
        c = mix(c, t["surface_pressed"] if self.kind in ("normal", "flat") else mix(base, (0, 0, 0), 0.25),
                self._press.value)
        return c, fg

    def paint(self, surface):
        t = self.theme
        radius = self.radius if self.radius is not None else t["radius"]
        bg, fg = self._colors()
        r = pygame.Rect(self.rect)
        p = self._press.value
        if p > 0:
            r = r.inflate(-int(4 * p), -int(4 * p))
        pygame.draw.rect(surface, bg, r, border_radius=radius)
        if self.kind == "normal":
            pygame.draw.rect(surface, mix(t["border"], t["border_focus"], self._hover.value * 0.6),
                             r, 1, border_radius=radius)
        fs = self.font_size or t["font_size"]
        tw = self.ode.text_size(self.text, fs)[0] if self.text else 0
        total = tw + ((24 + (8 if self.text else 0)) if self.icon else 0)
        x = r.centerx - total // 2
        if self.icon:
            icons.draw(surface, self.icon, pygame.Rect(x, r.centery - 12, 24, 24), fg)
            x += 32 if self.text else 24
        if self.text:
            self._text(surface, self.text, fs, fg, (x, r.centery), "midleft")
        self._ring(surface, self.rect, radius)


class checkbox(widget):
    """A box with a tick and a label. on_change(checked)."""

    focusable = True

    def __init__(self, text="", checked=False, on_change=None, **kw):
        super().__init__(**kw)
        self.text = text
        self.checked = bool(checked)
        self.on_change = on_change
        self._tick = anim(1.0 if checked else 0.0)

    def default_size(self):
        return (30 + self.ode.text_size(self.text, self.theme["font_size"])[0] + 8, 36)

    def set(self, checked, notify=True):
        checked = bool(checked)
        if checked != self.checked:
            self.checked = checked
            self._tick.to(1 if checked else 0)
            if notify:
                _call(self.on_change, checked)
        return "changed"

    def on_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.visible_rect().collidepoint(event.pos):
                self.pressed = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            was, self.pressed = self.pressed, False
            if was and self.visible_rect().collidepoint(event.pos):
                return self.set(not self.checked)
        elif event.type == pygame.KEYDOWN and self.focused and event.key in (pygame.K_SPACE, pygame.K_RETURN):
            return self.set(not self.checked)
        return None

    def _box(self):
        return pygame.Rect(self.rect.x, self.rect.centery - 12, 24, 24)

    def paint(self, surface):
        t = self.theme
        box = self._box()
        k = self._tick.value
        fill = mix(mix(t["surface"], t["surface_hover"], self._hover.value), t["accent"], k)
        pygame.draw.rect(surface, fill, box, border_radius=t["small_radius"])
        pygame.draw.rect(surface, mix(t["border"], t["border_focus"], max(k, self._hover.value)),
                         box, 2, border_radius=t["small_radius"])
        if k > 0.05:
            pts = [(box.x + 5, box.centery), (box.x + 10, box.bottom - 6), (box.right - 5, box.y + 6)]
            # draw the tick growing with the animation
            seg = [pts[0]]
            if k < 0.5:
                f = k / 0.5
                seg.append((pts[0][0] + (pts[1][0] - pts[0][0]) * f, pts[0][1] + (pts[1][1] - pts[0][1]) * f))
            else:
                f = (k - 0.5) / 0.5
                seg += [pts[1], (pts[1][0] + (pts[2][0] - pts[1][0]) * f, pts[1][1] + (pts[2][1] - pts[1][1]) * f)]
            pygame.draw.lines(surface, t["accent_text"], False, seg, 3)
        color = t["text"] if self.enabled else t["text_disabled"]
        self._text(surface, self.text, t["font_size"], color, (box.right + 10, self.rect.centery), "midleft")
        self._ring(surface, box.inflate(2, 2), t["small_radius"])


class toggle(checkbox):
    """An on/off switch with a sliding knob. on_change(on). `.on` = state."""

    @property
    def on(self):
        return self.checked

    def default_size(self):
        return (60 + self.ode.text_size(self.text, self.theme["font_size"])[0] + 8, 36)

    def _box(self):
        return pygame.Rect(self.rect.x, self.rect.centery - 14, 52, 28)

    def paint(self, surface):
        t = self.theme
        box = self._box()
        k = self._tick.value
        track = mix(mix(t["surface_alt"], t["surface_hover"], self._hover.value * 0.5), t["accent"], k)
        pygame.draw.rect(surface, track, box, border_radius=14)
        pygame.draw.rect(surface, t["border"], box, 1, border_radius=14)
        kx = box.x + 14 + (box.w - 28) * k
        knob = mix(t["text"], t["accent_text"], k)
        pygame.draw.circle(surface, knob, (int(kx), box.centery), 10)
        color = t["text"] if self.enabled else t["text_disabled"]
        self._text(surface, self.text, t["font_size"], color, (box.right + 12, self.rect.centery), "midleft")
        self._ring(surface, box, 14)


class slider(widget):
    """Pick a number by dragging. on_change(value). Arrow keys, Home/End and
    the mouse wheel work too. step=None means any value."""

    focusable = True

    def __init__(self, min_value=0.0, max_value=1.0, value=None, step=None,
                 on_change=None, show_value=True, fmt=None, **kw):
        super().__init__(**kw)
        self.min = float(min_value)
        self.max = float(max_value)
        self.step = step
        self.on_change = on_change
        self.show_value = show_value
        self.fmt = fmt
        self.value = self._clean(self.min if value is None else value)
        self.dragging = False
        self._knob = anim(0.0, duration=0.1)

    def default_size(self):
        return (260, 36)

    def _clean(self, v):
        v = max(self.min, min(self.max, float(v)))
        if self.step:
            v = self.min + round((v - self.min) / self.step) * self.step
            v = max(self.min, min(self.max, v))
            if float(self.step).is_integer() and float(self.min).is_integer():
                v = int(round(v))
        return v

    def set(self, v, notify=True):
        v = self._clean(v)
        if v != self.value:
            self.value = v
            if notify:
                _call(self.on_change, v)
            return "changed"
        return None

    def _track(self):
        vw = 64 if self.show_value else 0
        return pygame.Rect(self.rect.x + 10, self.rect.centery - 3, max(10, self.rect.w - 20 - vw), 6)

    def _from_x(self, x):
        tr = self._track()
        f = (x - tr.x) / max(1, tr.w)
        return self.min + (self.max - self.min) * max(0.0, min(1.0, f))

    def fraction(self):
        return 0.0 if self.max == self.min else (self.value - self.min) / (self.max - self.min)

    def on_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.visible_rect().collidepoint(event.pos):
                self.dragging = True
                self._knob.to(1)
                return self.set(self._from_x(event.pos[0])) or "press"
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            return self.set(self._from_x(event.pos[0]))
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.dragging:
            self.dragging = False
            self._knob.to(0)
            return "release"
        elif event.type == pygame.MOUSEWHEEL and self.hovered:
            return self.set(self.value + self._nudge() * event.y)
        elif event.type == pygame.KEYDOWN and self.focused:
            if event.key in (pygame.K_LEFT, pygame.K_DOWN):
                return self.set(self.value - self._nudge())
            if event.key in (pygame.K_RIGHT, pygame.K_UP):
                return self.set(self.value + self._nudge())
            if event.key == pygame.K_HOME:
                return self.set(self.min)
            if event.key == pygame.K_END:
                return self.set(self.max)
        return None

    def _nudge(self):
        return self.step or (self.max - self.min) / 20.0

    def _label(self):
        if self.fmt:
            return self.fmt(self.value) if callable(self.fmt) else self.fmt % self.value
        if isinstance(self.value, int):
            return str(self.value)
        return "%.2f" % self.value

    def paint(self, surface):
        t = self.theme
        tr = self._track()
        pygame.draw.rect(surface, t["surface_alt"], tr, border_radius=3)
        f = self.fraction()
        filled = pygame.Rect(tr.x, tr.y, int(tr.w * f), tr.h)
        pygame.draw.rect(surface, t["accent"] if self.enabled else t["text_disabled"], filled, border_radius=3)
        kx = tr.x + int(tr.w * f)
        rad = 9 + int(3 * max(self._knob.value, self._hover.value * 0.5))
        pygame.draw.circle(surface, t["accent"], (kx, tr.centery), rad)
        pygame.draw.circle(surface, t["bg"], (kx, tr.centery), rad, 2)
        if self.show_value:
            self._text(surface, self._label(), t["small_font_size"], t["text_muted"],
                       (self.rect.right - 4, self.rect.centery), "midright")
        if self.show_focus():
            pygame.draw.circle(surface, t["border_focus"], (kx, tr.centery), rad + 4, 2)


class progress_bar(widget):
    """Shows progress 0..1 (`value`). The bar slides smoothly to new values.
    indeterminate=True shows a moving stripe when the end is unknown."""

    def __init__(self, value=0.0, text=None, indeterminate=False, show_percent=False,
                 color=None, height=None, **kw):
        super().__init__(**kw)
        self._shown = anim(float(value), duration=0.35)
        self._value = float(value)
        self.text = text
        self.indeterminate = indeterminate
        self.show_percent = show_percent
        self.color = color
        self.height = height

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, v):
        self._value = max(0.0, min(1.0, float(v)))
        self._shown.to(self._value)

    def default_size(self):
        return (320, self.height or 28)

    def paint(self, surface):
        t = self.theme
        r = pygame.Rect(self.rect)
        if self.height:
            r = pygame.Rect(r.x, r.centery - self.height // 2, r.w, self.height)
        rad = r.h // 2
        pygame.draw.rect(surface, t["surface_alt"], r, border_radius=rad)
        color = self.color or t["accent"]
        if self.indeterminate:
            w = max(rad * 2, r.w // 4)
            phase = (time.monotonic() * 0.8) % 1.0
            x = r.x - w + int((r.w + w) * phase)
            bar = pygame.Rect(x, r.y, w, r.h).clip(r)
            if bar.w > 0:
                pygame.draw.rect(surface, color, bar, border_radius=rad)
        else:
            f = self._shown.value
            if f > 0:
                pygame.draw.rect(surface, color, (r.x, r.y, max(r.h, int(r.w * f)), r.h), border_radius=rad)
        caption = self.text
        if self.show_percent and not self.indeterminate:
            pct = "%d%%" % round(self._value * 100)
            caption = (caption + "  " + pct) if caption else pct
        if caption and r.h >= 18:
            size = max(12, min(t["small_font_size"], r.h - 8))
            surf = self.ode.render_text(caption, size, t["text"])
            pos = surf.get_rect(center=r.center)
            # a 1px outline keeps it readable on the filled and the empty part
            back = self.ode.render_text(caption, size, t["bg"])
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                surface.blit(back, pos.move(dx, dy))
            surface.blit(surf, pos)


class radio_group(widget):
    """Choose one of several options. on_change(index, option).
    `selected` is the index, `value` the option text."""

    focusable = True

    def __init__(self, options, selected=0, on_change=None, horizontal=False, row_height=36, **kw):
        super().__init__(**kw)
        self.options = list(options)
        self.selected = selected
        self.on_change = on_change
        self.horizontal = horizontal
        self.row_height = row_height
        self._dot = [anim(1.0 if i == selected else 0.0) for i in range(len(self.options))]
        self._hover_i = -1

    @property
    def value(self):
        return self.options[self.selected] if 0 <= self.selected < len(self.options) else None

    def _item_w(self, i):
        return 34 + self.ode.text_size(self.options[i], self.theme["font_size"])[0] + 20

    def default_size(self):
        if self.horizontal:
            return (sum(self._item_w(i) for i in range(len(self.options))), self.row_height)
        w = max([self._item_w(i) for i in range(len(self.options))] + [60])
        return (w, self.row_height * len(self.options))

    def _rects(self):
        out = []
        x, y = self.rect.x, self.rect.y
        for i in range(len(self.options)):
            if self.horizontal:
                w = self._item_w(i)
                out.append(pygame.Rect(x, y, w, self.row_height))
                x += w
            else:
                out.append(pygame.Rect(x, y + i * self.row_height, self.rect.w, self.row_height))
        return out

    def select(self, i, notify=True):
        if 0 <= i < len(self.options) and i != self.selected:
            if 0 <= self.selected < len(self._dot):
                self._dot[self.selected].to(0)
            self.selected = i
            self._dot[i].to(1)
            if notify:
                _call(self.on_change, i, self.options[i])
            return "changed"
        return None

    def on_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self._hover_i = next((i for i, r in enumerate(self._rects()) if r.collidepoint(event.pos)), -1)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, r in enumerate(self._rects()):
                if r.collidepoint(event.pos) and self.visible_rect().collidepoint(event.pos):
                    return self.select(i) or "press"
        elif event.type == pygame.KEYDOWN and self.focused:
            if event.key in (pygame.K_DOWN, pygame.K_RIGHT):
                return self.select(min(len(self.options) - 1, self.selected + 1))
            if event.key in (pygame.K_UP, pygame.K_LEFT):
                return self.select(max(0, self.selected - 1))
        return None

    def paint(self, surface):
        t = self.theme
        for i, r in enumerate(self._rects()):
            c = (r.x + 12, r.centery)
            hov = self.hovered and i == self._hover_i
            pygame.draw.circle(surface, mix(t["surface"], t["surface_hover"], 1 if hov else 0), c, 11)
            k = self._dot[i].value
            pygame.draw.circle(surface, mix(t["border"], t["border_focus"], k), c, 11, 2)
            if k > 0.02:
                pygame.draw.circle(surface, t["accent"], c, max(1, int(6 * k)))
            color = t["text"] if self.enabled else t["text_disabled"]
            self._text(surface, self.options[i], t["font_size"], color, (r.x + 32, r.centery), "midleft")
            if i == self.selected:
                self._ring(surface, pygame.Rect(c[0] - 12, c[1] - 12, 24, 24), 12)


class dropdown(widget):
    """A closed box that opens a list. on_change(index, option).
    Up/Down change the choice while closed, Enter/Space opens the list."""

    focusable = True

    def __init__(self, options, selected=0, on_change=None, placeholder="Choose...",
                 max_visible=8, **kw):
        super().__init__(**kw)
        self.options = list(options)
        self.selected = selected
        self.on_change = on_change
        self.placeholder = placeholder
        self.max_visible = max_visible
        self.open = False
        self._arrow = anim(0.0)

    @property
    def value(self):
        return self.options[self.selected] if 0 <= self.selected < len(self.options) else None

    def default_size(self):
        fs = self.theme["font_size"]
        w = max([self.ode.text_size(o, fs)[0] for o in self.options] + [self.ode.text_size(self.placeholder, fs)[0]])
        return (w + 70, 44)

    def select(self, i, notify=True):
        if 0 <= i < len(self.options) and i != self.selected:
            self.selected = i
            if notify:
                _call(self.on_change, i, self.options[i])
            return "changed"
        return None

    def show(self):
        if self.options:
            self.open = True
            self._arrow.to(1)
            self.ode.overlays.open_popup(_list_popup(self))

    def closed(self):
        self.open = False
        self._arrow.to(0)

    def on_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.visible_rect().collidepoint(event.pos):
                self.show()
                return "open"
        elif event.type == pygame.KEYDOWN and self.focused:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.show()
                return "open"
            if event.key == pygame.K_DOWN:
                return self.select(min(len(self.options) - 1, self.selected + 1))
            if event.key == pygame.K_UP:
                return self.select(max(0, self.selected - 1))
        return None

    def paint(self, surface):
        t = self.theme
        r = self.rect
        bg = mix(t["surface"], t["surface_hover"], self._hover.value)
        pygame.draw.rect(surface, bg, r, border_radius=t["radius"])
        pygame.draw.rect(surface, t["border_focus"] if self.open else t["border"], r, 1, border_radius=t["radius"])
        txt = self.value if self.value is not None else self.placeholder
        col = t["text"] if self.value is not None and self.enabled else t["text_muted"]
        shapes().text_fit(surface, txt, t["font_size"], col, r.x + t["padding"],
                          r.centery - self.ode.text_size("Ag", t["font_size"])[1] // 2, r.w - 50)
        a = self._arrow.value
        cx, cy = r.right - 22, r.centery
        dy = 4 - 8 * a
        pygame.draw.lines(surface, t["text"], False, [(cx - 6, cy - dy / 2 - 1), (cx, cy + dy / 2 + 1), (cx + 6, cy - dy / 2 - 1)], 2)
        self._ring(surface)


class text_area(widget):
    """Multi-line text editor.

    Typing, Enter, Backspace/Delete, arrows, Home/End, PageUp/PageDown,
    Shift+arrows or mouse drag to select, Ctrl+A/C/X/V, Ctrl+Z/Ctrl+Y,
    mouse wheel. `text` gets/sets the whole text. on_change(text).
    tab_inserts=True makes Tab insert spaces instead of moving focus.
    """

    focusable = True

    def __init__(self, text="", on_change=None, read_only=False, mono=False,
                 font_size=None, placeholder="", tab_inserts=False, max_len=None, **kw):
        super().__init__(**kw)
        self.lines = str(text).split("\n")
        self.on_change = on_change
        self.read_only = read_only
        self.mono = mono
        self.font_size = font_size
        self.placeholder = placeholder
        self.wants_tab = tab_inserts
        self.max_len = max_len
        self.cursor = (len(self.lines) - 1, len(self.lines[-1]))
        self.anchor = None
        self.scroll_x = 0
        self.scroll_y = 0
        self._undo = []
        self._redo = []
        self._dragging = False
        self._want_col = None

    # -- text -----------------------------------------------------------
    @property
    def text(self):
        return "\n".join(self.lines)

    @text.setter
    def text(self, value):
        self.lines = str(value).split("\n")
        self.cursor = (len(self.lines) - 1, len(self.lines[-1]))
        self.anchor = None

    def default_size(self):
        return (480, 220)

    def _fs(self):
        return self.font_size or self.theme["font_size"]

    def _font(self):
        return self.ode.get_resource_manager().get_font(self._fs(), self.ode.font_path(mono=self.mono))

    def _line_h(self):
        return self._font().get_linesize()

    def _measure(self, s):
        return self.ode.text_size(s, self._fs(), mono=self.mono)[0]

    def _inner(self):
        p = self.theme["padding"]
        return self.rect.inflate(-p * 2, -p * 2)

    # -- selection --------------------------------------------------------
    def selection(self):
        if self.anchor is None or self.anchor == self.cursor:
            return None
        a, b = sorted([self.anchor, self.cursor])
        return a, b

    def selected_text(self):
        s = self.selection()
        if not s:
            return ""
        (r1, c1), (r2, c2) = s
        if r1 == r2:
            return self.lines[r1][c1:c2]
        parts = [self.lines[r1][c1:]] + self.lines[r1 + 1:r2] + [self.lines[r2][:c2]]
        return "\n".join(parts)

    def _delete_selection(self):
        s = self.selection()
        if not s:
            return False
        (r1, c1), (r2, c2) = s
        self.lines[r1:r2 + 1] = [self.lines[r1][:c1] + self.lines[r2][c2:]]
        self.cursor = (r1, c1)
        self.anchor = None
        return True

    def _snapshot(self):
        self._undo.append((list(self.lines), self.cursor))
        if len(self._undo) > 200:
            self._undo.pop(0)
        self._redo.clear()

    def insert(self, s):
        """Insert text at the cursor (replaces the selection)."""
        if self.read_only:
            return None
        s = str(s).replace("\r\n", "\n").replace("\r", "\n")
        if self.max_len is not None:
            room = self.max_len - len(self.text) + len(self.selected_text())
            s = s[:max(0, room)]
            if not s and not self.selection():
                return None
        self._snapshot()
        self._delete_selection()
        r, c = self.cursor
        before, after = self.lines[r][:c], self.lines[r][c:]
        parts = s.split("\n")
        if len(parts) == 1:
            self.lines[r] = before + s + after
            self.cursor = (r, c + len(s))
        else:
            new = [before + parts[0]] + parts[1:-1] + [parts[-1] + after]
            self.lines[r:r + 1] = new
            self.cursor = (r + len(parts) - 1, len(parts[-1]))
        self._changed()
        return "changed"

    def _changed(self):
        self._keep_visible()
        _call(self.on_change, self.text)

    def _move(self, pos, select):
        if select:
            if self.anchor is None:
                self.anchor = self.cursor
        else:
            self.anchor = None
        self.cursor = pos
        self._keep_visible()

    def _keep_visible(self):
        inner = self._inner()
        lh = self._line_h()
        r, c = self.cursor
        y = r * lh
        if y < self.scroll_y:
            self.scroll_y = y
        elif y + lh > self.scroll_y + inner.h:
            self.scroll_y = y + lh - inner.h
        x = self._measure(self.lines[r][:c])
        if x < self.scroll_x:
            self.scroll_x = max(0, x - 40)
        elif x > self.scroll_x + inner.w - 4:
            self.scroll_x = x - inner.w + 40

    def _pos_at(self, p):
        inner = self._inner()
        lh = self._line_h()
        r = int((p[1] - inner.y + self.scroll_y) // lh)
        r = max(0, min(len(self.lines) - 1, r))
        x = p[0] - inner.x + self.scroll_x
        line = self.lines[r]
        best, bestd = 0, abs(x)
        for i in range(1, len(line) + 1):
            d = abs(self._measure(line[:i]) - x)
            if d < bestd:
                best, bestd = i, d
        return (r, best)

    # -- events ---------------------------------------------------------
    def on_event(self, event):
        inner_hit = self.visible_rect().collidepoint(event.pos) if _is_mouse(event) else False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and inner_hit:
            self._move(self._pos_at(event.pos), _shift())
            if not _shift():
                self.anchor = self.cursor
            self._dragging = True
            return "press"
        if event.type == pygame.MOUSEMOTION and self._dragging:
            self.cursor = self._pos_at(event.pos)
            self._keep_visible()
            return None
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._dragging = False
            return None
        if event.type == pygame.MOUSEWHEEL and self.hovered:
            lh = self._line_h()
            max_y = max(0, len(self.lines) * lh - self._inner().h)
            self.scroll_y = max(0, min(max_y, self.scroll_y - event.y * lh * 3))
            return "scroll"
        if not self.focused:
            return None
        if event.type == pygame.TEXTINPUT:
            if pygame.key.get_mods() & pygame.KMOD_CTRL:
                return None
            return self.insert(event.text)
        if event.type != pygame.KEYDOWN:
            return None
        k = event.key
        ctrl = event.mod & pygame.KMOD_CTRL
        sel = bool(event.mod & pygame.KMOD_SHIFT)
        r, c = self.cursor
        if ctrl and k == pygame.K_a:
            self.anchor = (0, 0)
            self.cursor = (len(self.lines) - 1, len(self.lines[-1]))
            return "select"
        if ctrl and k == pygame.K_c:
            if self.selection():
                clipboard_put(self.selected_text())
            return "copy"
        if ctrl and k == pygame.K_x:
            if self.selection() and not self.read_only:
                clipboard_put(self.selected_text())
                self._snapshot()
                self._delete_selection()
                self._changed()
            return "cut"
        if ctrl and k == pygame.K_v:
            return self.insert(clipboard_get())
        if ctrl and k == pygame.K_z:
            if self._undo and not self.read_only:
                self._redo.append((list(self.lines), self.cursor))
                self.lines, self.cursor = self._undo.pop()
                self.anchor = None
                self._changed()
            return "undo"
        if ctrl and k == pygame.K_y:
            if self._redo and not self.read_only:
                self._undo.append((list(self.lines), self.cursor))
                self.lines, self.cursor = self._redo.pop()
                self.anchor = None
                self._changed()
            return "redo"
        if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            return self.insert("\n")
        if k == pygame.K_TAB and self.wants_tab:
            return self.insert("    ")
        if k == pygame.K_BACKSPACE and not self.read_only:
            if self.selection():
                self._snapshot()
                self._delete_selection()
            elif c > 0:
                self._snapshot()
                self.lines[r] = self.lines[r][:c - 1] + self.lines[r][c:]
                self.cursor = (r, c - 1)
            elif r > 0:
                self._snapshot()
                prev = len(self.lines[r - 1])
                self.lines[r - 1] += self.lines.pop(r)
                self.cursor = (r - 1, prev)
            else:
                return None
            self._changed()
            return "changed"
        if k == pygame.K_DELETE and not self.read_only:
            if self.selection():
                self._snapshot()
                self._delete_selection()
            elif c < len(self.lines[r]):
                self._snapshot()
                self.lines[r] = self.lines[r][:c] + self.lines[r][c + 1:]
            elif r < len(self.lines) - 1:
                self._snapshot()
                self.lines[r] += self.lines.pop(r + 1)
            else:
                return None
            self._changed()
            return "changed"
        if k == pygame.K_LEFT:
            if c > 0:
                self._move((r, c - 1), sel)
            elif r > 0:
                self._move((r - 1, len(self.lines[r - 1])), sel)
            self._want_col = None
            return "move"
        if k == pygame.K_RIGHT:
            if c < len(self.lines[r]):
                self._move((r, c + 1), sel)
            elif r < len(self.lines) - 1:
                self._move((r + 1, 0), sel)
            self._want_col = None
            return "move"
        if k in (pygame.K_UP, pygame.K_DOWN, pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            page = max(1, self._inner().h // self._line_h())
            d = {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -page, pygame.K_PAGEDOWN: page}[k]
            if self._want_col is None:
                self._want_col = c
            nr = max(0, min(len(self.lines) - 1, r + d))
            self._move((nr, min(self._want_col, len(self.lines[nr]))), sel)
            return "move"
        if k == pygame.K_HOME:
            self._move((0, 0) if ctrl else (r, 0), sel)
            return "move"
        if k == pygame.K_END:
            self._move((len(self.lines) - 1, len(self.lines[-1])) if ctrl else (r, len(self.lines[r])), sel)
            return "move"
        return None

    # -- drawing --------------------------------------------------------
    def paint(self, surface):
        t = self.theme
        r = self.rect
        pygame.draw.rect(surface, t["surface"], r, border_radius=t["radius"])
        border = t["border_focus"] if self.focused else mix(t["border"], t["border_focus"], self._hover.value * 0.4)
        pygame.draw.rect(surface, border, r, 2 if self.focused else 1, border_radius=t["radius"])
        inner = self._inner()
        old = surface.get_clip()
        surface.set_clip(inner.clip(old) if old else inner)
        lh = self._line_h()
        fs = self._fs()
        first = max(0, int(self.scroll_y // lh))
        last = min(len(self.lines), first + inner.h // lh + 2)
        sel = self.selection()
        for i in range(first, last):
            y = inner.y + i * lh - self.scroll_y
            line = self.lines[i]
            if sel:
                (r1, c1), (r2, c2) = sel
                if r1 <= i <= r2:
                    a = c1 if i == r1 else 0
                    b = c2 if i == r2 else len(line)
                    x1 = self._measure(line[:a])
                    x2 = self._measure(line[:b]) + (8 if i != r2 else 0)
                    pygame.draw.rect(surface, t["selection"],
                                     (inner.x + x1 - self.scroll_x, y, max(2, x2 - x1), lh))
            if line:
                surface.blit(self.ode.render_text(line, fs, t["text"], mono=self.mono),
                             (inner.x - self.scroll_x, y))
        if not self.text and self.placeholder:
            surface.blit(self.ode.render_text(self.placeholder, fs, t["text_muted"]), inner.topleft)
        if self.focused and not self.read_only and int(time.time() * 2) % 2 == 0:
            cr, cc = self.cursor
            cx = inner.x + self._measure(self.lines[cr][:cc]) - self.scroll_x
            cy = inner.y + cr * lh - self.scroll_y
            pygame.draw.line(surface, t["text"], (cx, cy + 2), (cx, cy + lh - 2), 2)
        surface.set_clip(old)
        # scroll bar
        total = len(self.lines) * lh
        if total > inner.h:
            bar_h = max(24, inner.h * inner.h // total)
            y = inner.y + (inner.h - bar_h) * self.scroll_y // max(1, total - inner.h)
            pygame.draw.rect(surface, t["border"], (r.right - 7, y, 4, bar_h), border_radius=2)


# ----------------------------------------------------------------------
# icons and images
# ----------------------------------------------------------------------
class icons:
    """Simple line icons drawn in code (no image files needed).
    icons.draw(surface, "folder", rect, color)."""

    NAMES = ("close", "check", "plus", "minus", "left", "right", "up", "down",
             "chevron_down", "chevron_right", "menu", "folder", "file", "search",
             "home", "settings", "info", "warning", "error", "trash", "save",
             "refresh", "dot")

    @staticmethod
    def draw(surface, name, rect, color=(255, 255, 255), width=2):
        r = pygame.Rect(rect)
        s = min(r.w, r.h)
        r = pygame.Rect(0, 0, s, s)
        r.center = pygame.Rect(rect).center
        x, y, cx, cy = r.x, r.y, r.centerx, r.centery
        u = s / 24.0

        def P(a, b):
            return (x + a * u, y + b * u)

        L = lambda pts: pygame.draw.lines(surface, color, False, [P(*p) for p in pts], width)
        if name == "close":
            L([(6, 6), (18, 18)]); L([(18, 6), (6, 18)])
        elif name == "check":
            L([(5, 12), (10, 17), (19, 7)])
        elif name == "plus":
            L([(12, 5), (12, 19)]); L([(5, 12), (19, 12)])
        elif name == "minus":
            L([(5, 12), (19, 12)])
        elif name in ("left", "right", "up", "down"):
            pts = {"left": [(19, 12), (5, 12)], "right": [(5, 12), (19, 12)],
                   "up": [(12, 19), (12, 5)], "down": [(12, 5), (12, 19)]}[name]
            head = {"left": [(11, 6), (5, 12), (11, 18)], "right": [(13, 6), (19, 12), (13, 18)],
                    "up": [(6, 11), (12, 5), (18, 11)], "down": [(6, 13), (12, 19), (18, 13)]}[name]
            L(pts); L(head)
        elif name == "chevron_down":
            L([(6, 9), (12, 15), (18, 9)])
        elif name == "chevron_right":
            L([(9, 6), (15, 12), (9, 18)])
        elif name == "menu":
            for b in (7, 12, 17):
                L([(5, b), (19, b)])
        elif name == "folder":
            L([(3, 7), (3, 19), (21, 19), (21, 9), (11, 9), (9, 6), (3, 6), (3, 7)])
        elif name == "file":
            L([(6, 3), (6, 21), (18, 21), (18, 8), (13, 3), (6, 3)]); L([(13, 3), (13, 8), (18, 8)])
        elif name == "search":
            pygame.draw.circle(surface, color, P(10, 10), 6 * u, width); L([(14.5, 14.5), (20, 20)])
        elif name == "home":
            L([(3, 12), (12, 4), (21, 12)]); L([(6, 10), (6, 20), (18, 20), (18, 10)])
        elif name == "settings":
            pygame.draw.circle(surface, color, (cx, cy), 4 * u, width)
            import math
            for k in range(8):
                a = k * math.pi / 4
                pygame.draw.line(surface, color, (cx + math.cos(a) * 6.5 * u, cy + math.sin(a) * 6.5 * u),
                                 (cx + math.cos(a) * 9.5 * u, cy + math.sin(a) * 9.5 * u), width + 1)
            pygame.draw.circle(surface, color, (cx, cy), 7 * u, width)
        elif name in ("info", "error"):
            pygame.draw.circle(surface, color, (cx, cy), 10 * u, width)
            if name == "info":
                L([(12, 11), (12, 17)]); pygame.draw.circle(surface, color, P(12, 7.5), max(1, 1.3 * u))
            else:
                L([(8.5, 8.5), (15.5, 15.5)]); L([(15.5, 8.5), (8.5, 15.5)])
        elif name == "warning":
            L([(12, 3), (22, 20), (2, 20), (12, 3)]); L([(12, 9), (12, 14)])
            pygame.draw.circle(surface, color, P(12, 17), max(1, 1.3 * u))
        elif name == "trash":
            L([(4, 6), (20, 6)]); L([(9, 6), (9, 3), (15, 3), (15, 6)]); L([(6, 6), (7, 21), (17, 21), (18, 6)])
        elif name == "save":
            L([(4, 4), (4, 20), (20, 20), (20, 8), (16, 4), (4, 4)]); L([(8, 4), (8, 9), (15, 9), (15, 4)])
        elif name == "refresh":
            import math
            pts = [(cx + math.cos(a / 10.0) * 8 * u, cy + math.sin(a / 10.0) * 8 * u) for a in range(-10, 46)]
            pygame.draw.lines(surface, color, False, pts, width)
            L([(17, 2.5), (19.5, 7), (15, 8)])
        elif name == "dot":
            pygame.draw.circle(surface, color, (cx, cy), 4 * u)
        else:
            pygame.draw.rect(surface, color, r.inflate(-6 * u, -6 * u), width)


class icon(widget):
    """A built-in icon (icons.NAMES) as a widget."""

    def __init__(self, name, size=24, color=None, **kw):
        super().__init__(**kw)
        self.name = name
        self.size = size
        self.color = color

    def default_size(self):
        return (self.size, self.size)

    def paint(self, surface):
        r = pygame.Rect(0, 0, self.size, self.size)
        r.center = self.rect.center
        icons.draw(surface, self.name, r, self.color or self.theme["text"])


class image(widget):
    """A picture from a file or a pygame Surface.
    fit: "contain" (whole picture, keeps shape), "cover" (fills, crops),
    "stretch" or "none". radius rounds the corners."""

    def __init__(self, source, fit="contain", radius=0, **kw):
        super().__init__(**kw)
        self.source = source
        self.fit = fit
        self.radius = radius
        self._cache = None

    def _image(self):
        if isinstance(self.source, pygame.Surface):
            return self.source
        try:
            return self.ode.get_resource_manager().get_image(self.source)
        except Exception:
            return None

    def default_size(self):
        img = self._image()
        return img.get_size() if img is not None else (64, 64)

    def _scaled(self, img):
        key = (id(img), self.rect.size, self.fit, self.radius)
        if self._cache and self._cache[0] == key:
            return self._cache[1]
        iw, ih = img.get_size()
        w, h = self.rect.size
        if self.fit == "stretch":
            out = pygame.transform.smoothscale(img, (max(1, w), max(1, h)))
        elif self.fit == "none":
            out = img
        else:
            k = (min if self.fit == "contain" else max)(w / max(1, iw), h / max(1, ih))
            sw, sh = max(1, int(iw * k)), max(1, int(ih * k))
            out = pygame.transform.smoothscale(img, (sw, sh))
            if self.fit == "cover":
                crop = pygame.Rect(0, 0, w, h)
                crop.center = (sw // 2, sh // 2)
                out = out.subsurface(crop.clip(out.get_rect())).copy()
        if self.radius:
            mask = pygame.Surface(out.get_size(), pygame.SRCALPHA)
            pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=self.radius)
            out = out.convert_alpha() if pygame.display.get_surface() else out.copy()
            out.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        self._cache = (key, out)
        return out

    def paint(self, surface):
        img = self._image()
        if img is None:
            pygame.draw.rect(surface, self.theme["surface_alt"], self.rect, border_radius=self.radius)
            icons.draw(surface, "file", self.rect.inflate(-self.rect.w // 2, -self.rect.h // 2), self.theme["text_muted"])
            return
        out = self._scaled(img)
        surface.blit(out, out.get_rect(center=self.rect.center))


# ----------------------------------------------------------------------
# layout containers
# ----------------------------------------------------------------------
class container(widget):
    """Holds child widgets. Base of row, column, grid, panel."""

    def __init__(self, children=(), padding=0, spacing=None, **kw):
        super().__init__(**kw)
        self.items = []
        self.padding = padding
        self.spacing = spacing
        for c in children:
            self.add(c)

    def add(self, *ws):
        for w in ws:
            w.parent = self
            self.items.append(w)
        return ws[0] if len(ws) == 1 else ws

    def remove(self, w):
        if w in self.items:
            self.items.remove(w)
            w.parent = None

    def clear(self):
        for w in self.items:
            w.parent = None
        self.items = []

    def children(self):
        return [c for c in self.items if getattr(c, "visible", True)]

    def _gap(self):
        return self.theme["spacing"] if self.spacing is None else self.spacing

    def layout(self, rect):
        super().layout(rect)
        inner = self.rect.inflate(-self.padding * 2, -self.padding * 2)
        for c in self.children():
            if not getattr(c, "_fixed", False):
                c.layout(inner)


class _linear(container):
    vertical = True

    def __init__(self, children=(), padding=0, spacing=None, align="stretch", rtl=False, **kw):
        super().__init__(children, padding, spacing, **kw)
        self.align = align          # stretch | start | center | end (across the line)
        self.rtl = rtl              # rows only: lay children right to left

    def default_size(self):
        kids = self.children()
        sizes = [c.pref_size() for c in kids]
        gap = self._gap() * max(0, len(kids) - 1)
        p2 = self.padding * 2
        if self.vertical:
            return (max([s[0] for s in sizes] + [0]) + p2, sum(s[1] for s in sizes) + gap + p2)
        return (sum(s[0] for s in sizes) + gap + p2, max([s[1] for s in sizes] + [0]) + p2)

    def layout(self, rect):
        widget.layout(self, rect)
        inner = self.rect.inflate(-self.padding * 2, -self.padding * 2)
        kids = self.children()
        if not kids:
            return
        gap = self._gap()
        sizes = [c.pref_size() for c in kids]
        main = inner.h if self.vertical else inner.w
        fixed = sum((s[1] if self.vertical else s[0]) for c, s in zip(kids, sizes)
                    if not getattr(c, "weight", 0))
        weights = sum(getattr(c, "weight", 0) for c in kids)
        free = max(0, main - fixed - gap * (len(kids) - 1))
        order = list(zip(kids, sizes))
        if self.rtl and not self.vertical:
            order.reverse()
        pos = inner.y if self.vertical else inner.x
        for c, s in order:
            wgt = getattr(c, "weight", 0)
            length = int(free * wgt / weights) if wgt and weights else (s[1] if self.vertical else s[0])
            cross_len = inner.w if self.vertical else inner.h
            want = s[0] if self.vertical else s[1]
            if self.align == "stretch":
                cl, co = cross_len, 0
            else:
                cl = min(want, cross_len)
                co = {"start": 0, "center": (cross_len - cl) // 2, "end": cross_len - cl}[self.align]
            if self.vertical:
                r = pygame.Rect(inner.x + co, pos, cl, length)
            else:
                r = pygame.Rect(pos, inner.y + co, length, cl)
            c.layout(r)
            pos += length + gap


class column(_linear):
    """Children top to bottom. weight>0 children share the free height.
    align: "stretch" (full width), "start", "center", "end"."""
    vertical = True


class row(_linear):
    """Children left to right (rtl=True: right to left)."""
    vertical = False


class grid(container):
    """Children in a table with `cols` equal columns."""

    def __init__(self, children=(), cols=2, padding=0, spacing=None, row_height=None, **kw):
        super().__init__(children, padding, spacing, **kw)
        self.cols = max(1, cols)
        self.row_height = row_height

    def _rows(self):
        kids = self.children()
        return [kids[i:i + self.cols] for i in range(0, len(kids), self.cols)]

    def default_size(self):
        gap = self._gap()
        rows = self._rows()
        cw = max([c.pref_size()[0] for c in self.children()] + [0])
        heights = [self.row_height or max(c.pref_size()[1] for c in r) for r in rows]
        return (cw * self.cols + gap * (self.cols - 1) + self.padding * 2,
                sum(heights) + gap * max(0, len(rows) - 1) + self.padding * 2)

    def layout(self, rect):
        widget.layout(self, rect)
        inner = self.rect.inflate(-self.padding * 2, -self.padding * 2)
        gap = self._gap()
        cw = (inner.w - gap * (self.cols - 1)) / self.cols
        y = inner.y
        for r in self._rows():
            h = self.row_height or max(c.pref_size()[1] for c in r)
            for i, c in enumerate(r):
                c.layout(pygame.Rect(int(inner.x + i * (cw + gap)), y, int(cw), h))
            y += h + gap


class spacer(widget):
    """Empty space; weight=1 by default so it pushes the others apart."""

    def __init__(self, size=0, weight=1, **kw):
        super().__init__(weight=weight, **kw)
        self.size = size

    def default_size(self):
        return (self.size, self.size)


class panel(column):
    """A column with a box behind it and an optional title."""

    def __init__(self, children=(), title=None, padding=None, spacing=None, color=None, **kw):
        super().__init__(children, padding=16 if padding is None else padding, spacing=spacing, **kw)
        self.title = title
        self.color = color

    def _title_h(self):
        return (self.ode.text_size(self.title, self.theme["font_size"], bold=True)[1] + 10) if self.title else 0

    def default_size(self):
        w, h = super().default_size()
        return (w, h + self._title_h())

    def layout(self, rect):
        rect = pygame.Rect(rect)
        th = self._title_h()
        super().layout(pygame.Rect(rect.x, rect.y + th, rect.w, rect.h - th))
        self.rect = rect

    def paint(self, surface):
        t = self.theme
        pygame.draw.rect(surface, self.color or t["surface"], self.rect, border_radius=t["radius"] + 4)
        pygame.draw.rect(surface, mix(t["border"], t["bg"], 0.5), self.rect, 1, border_radius=t["radius"] + 4)
        if self.title:
            self._text(surface, self.title, t["font_size"], t["text"],
                       (self.rect.x + self.padding, self.rect.y + self.padding - 4), bold=True)
        super().paint(surface)


class center(container):
    """Puts one child in the middle at its natural size (max_width /
    max_height limit it, so pages look right on any screen size)."""

    def __init__(self, child, max_width=None, max_height=None, fill_width=False, **kw):
        super().__init__([child], **kw)
        self.max_width = max_width
        self.max_height = max_height
        self.fill_width = fill_width

    def default_size(self):
        return self.items[0].pref_size()

    def layout(self, rect):
        widget.layout(self, rect)
        c = self.items[0]
        w, h = c.pref_size()
        if self.fill_width:
            w = self.rect.w - self.padding * 2
        if self.max_width:
            w = min(w if not self.fill_width else self.max_width, self.max_width)
        w = min(w, self.rect.w)
        if self.max_height:
            h = min(h, self.max_height)
        h = min(h, self.rect.h)
        r = pygame.Rect(0, 0, w, h)
        r.center = self.rect.center
        c.layout(r)


# ----------------------------------------------------------------------
# scrolling
# ----------------------------------------------------------------------
class scroll_panel(widget):
    """Shows a tall child through a window you can scroll (wheel, drag the
    bar, or move the focus with Tab: the focused widget is kept in view)."""

    def __init__(self, content, bar=True, **kw):
        super().__init__(**kw)
        self.content = content
        content.parent = self
        self.bar = bar
        self.scroll = 0.0
        self._smooth = anim(0.0, duration=0.18)
        self.viewport = pygame.Rect(0, 0, 0, 0)
        self._drag = None
        self._last_focus = None

    def children(self):
        return [self.content]

    def default_size(self):
        w, h = self.content.pref_size()
        return (w + 14, min(h, 400))

    def _content_h(self):
        return self.content.pref_size()[1]

    def max_scroll(self):
        return max(0, self._content_h() - self.viewport.h)

    def scroll_to(self, y, smooth=True):
        self.scroll = max(0.0, min(float(self.max_scroll()), float(y)))
        if smooth:
            self._smooth.to(self.scroll)
        else:
            self._smooth.set(self.scroll)

    def layout(self, rect):
        super().layout(rect)
        self._relayout()

    def _relayout(self):
        sb = 12 if self.bar and self._content_h() > self.rect.h else 0
        self.viewport = pygame.Rect(self.rect.x, self.rect.y, self.rect.w - sb, self.rect.h)
        if self.scroll > self.max_scroll():
            self.scroll_to(self.max_scroll(), smooth=False)
        off = int(self._smooth.value)
        self.content.layout(pygame.Rect(self.viewport.x, self.viewport.y - off,
                                        self.viewport.w, max(self._content_h(), self.viewport.h)))

    def _bar_rect(self):
        total = self._content_h()
        vh = self.viewport.h
        if total <= vh:
            return None
        h = max(30, vh * vh // total)
        y = self.rect.y + int((vh - h) * self.scroll / max(1, total - vh))
        return pygame.Rect(self.rect.right - 9, y, 6, h)

    def on_event(self, event):
        self._relayout()
        if event.type == pygame.MOUSEWHEEL and self.hovered:
            used = self.content.handle_event(event)
            if used == "scroll":
                return used
            self.scroll_to(self.scroll - event.y * 60)
            return "scroll"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            b = self._bar_rect()
            if b and b.inflate(8, 0).collidepoint(event.pos):
                self._drag = (event.pos[1], self.scroll)
                return "press"
        if event.type == pygame.MOUSEMOTION and self._drag:
            y0, s0 = self._drag
            total = self._content_h()
            vh = self.viewport.h
            bar_h = max(30, vh * vh // max(1, total))
            k = (total - vh) / max(1, vh - bar_h)
            self.scroll_to(s0 + (event.pos[1] - y0) * k, smooth=False)
            return "scroll"
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self._drag:
            self._drag = None
            return "release"
        if _is_mouse(event) and not self.viewport.collidepoint(event.pos):
            if event.type == pygame.MOUSEMOTION and not any(event.buttons):
                self.content.unhover()
                return None
            if event.type == pygame.MOUSEBUTTONDOWN:
                return None
        return self.content.handle_event(event)

    def update(self, dt):
        super().update(dt)
        f = self.ode.focus.current
        if f is not None and f is not self._last_focus and self.ode.focus.keyboard:
            p = f
            while p is not None and p is not self:
                p = getattr(p, "parent", None)
            if p is self:
                top = f.rect.y - self.viewport.y + self._smooth.value
                if top < self.scroll:
                    self.scroll_to(top - 8)
                elif top + f.rect.h > self.scroll + self.viewport.h:
                    self.scroll_to(top + f.rect.h - self.viewport.h + 8)
        self._last_focus = f

    def paint(self, surface):
        self._relayout()
        old = surface.get_clip()
        surface.set_clip(self.viewport.clip(old) if old else self.viewport)
        self.content.draw(surface)
        surface.set_clip(old)
        b = self._bar_rect()
        if b:
            t = self.theme
            pygame.draw.rect(surface, t["surface_alt"], (b.x, self.rect.y, b.w, self.rect.h), border_radius=3)
            pygame.draw.rect(surface, mix(t["border"], t["border_focus"], self._hover.value * 0.5),
                             b, border_radius=3)


class scroll_list(widget):
    """A list of rows you can scroll and pick from.

    items: strings, or (text, value) pairs, or (icon_name, text, value).
    on_select(index, item) on click / arrows; on_activate(index, item) on
    double click or Enter.
    """

    focusable = True

    def __init__(self, items=(), on_select=None, on_activate=None, selected=-1,
                 row_height=40, **kw):
        super().__init__(**kw)
        self.items = list(items)
        self.on_select = on_select
        self.on_activate = on_activate
        self.selected = selected
        self.row_height = row_height
        self.scroll = 0.0
        self._smooth = anim(0.0, duration=0.15)
        self._hover_i = -1
        self._last_click = (0.0, -1)

    def set_items(self, items, selected=-1):
        self.items = list(items)
        self.selected = selected
        self.scroll = 0.0
        self._smooth.set(0)

    def default_size(self):
        return (320, self.row_height * min(8, max(3, len(self.items))))

    @staticmethod
    def _parts(item):
        if isinstance(item, (tuple, list)):
            if len(item) >= 3:
                return item[0], str(item[1]), item[2]
            return None, str(item[0]), item[1] if len(item) > 1 else item[0]
        return None, str(item), item

    def value(self):
        if 0 <= self.selected < len(self.items):
            return self._parts(self.items[self.selected])[2]
        return None

    def _max(self):
        return max(0, len(self.items) * self.row_height - self.rect.h)

    def _scroll_to(self, y):
        self.scroll = max(0.0, min(float(self._max()), y))
        self._smooth.to(self.scroll)

    def _index_at(self, pos):
        if not self.visible_rect().collidepoint(pos):
            return -1
        i = int((pos[1] - self.rect.y + self._smooth.value) // self.row_height)
        return i if 0 <= i < len(self.items) else -1

    def select(self, i, notify=True):
        if not self.items:
            return None
        i = max(0, min(len(self.items) - 1, i))
        top = i * self.row_height
        if top < self.scroll:
            self._scroll_to(top)
        elif top + self.row_height > self.scroll + self.rect.h:
            self._scroll_to(top + self.row_height - self.rect.h)
        if i != self.selected:
            self.selected = i
            if notify:
                _call(self.on_select, i, self.items[i])
            return "select"
        return None

    def activate(self):
        if 0 <= self.selected < len(self.items):
            _call(self.on_activate, self.selected, self.items[self.selected])
            return "activate"
        return None

    def on_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self._hover_i = self._index_at(event.pos)
        elif event.type == pygame.MOUSEWHEEL and self.hovered:
            self._scroll_to(self.scroll - event.y * self.row_height * 2)
            return "scroll"
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            i = self._index_at(event.pos)
            if i >= 0:
                now = time.monotonic()
                double = self._last_click[1] == i and now - self._last_click[0] < 0.4
                self._last_click = (now, i)
                r = self.select(i)
                if double:
                    return self.activate()
                return r or "press"
        elif event.type == pygame.KEYDOWN and self.focused:
            page = max(1, self.rect.h // self.row_height)
            moves = {pygame.K_DOWN: 1, pygame.K_UP: -1, pygame.K_PAGEDOWN: page, pygame.K_PAGEUP: -page}
            if event.key in moves:
                return self.select((self.selected if self.selected >= 0 else -1) + moves[event.key]) or "move"
            if event.key == pygame.K_HOME:
                return self.select(0)
            if event.key == pygame.K_END:
                return self.select(len(self.items) - 1)
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return self.activate()
        return None

    def paint(self, surface):
        t = self.theme
        r = self.rect
        pygame.draw.rect(surface, t["surface"], r, border_radius=t["radius"])
        old = surface.get_clip()
        clip = r.inflate(-2, -2)
        surface.set_clip(clip.clip(old) if old else clip)
        off = self._smooth.value
        first = int(off // self.row_height)
        last = min(len(self.items), first + r.h // self.row_height + 2)
        fs = t["font_size"] - 2
        for i in range(first, last):
            y = r.y + i * self.row_height - int(off)
            row_r = pygame.Rect(r.x + 4, y + 2, r.w - 8, self.row_height - 4)
            ic, text, _v = self._parts(self.items[i])
            fg = t["text"]
            if i == self.selected:
                pygame.draw.rect(surface, t["accent"], row_r, border_radius=t["small_radius"])
                fg = t["accent_text"]
            elif i == self._hover_i and self.hovered:
                pygame.draw.rect(surface, t["surface_hover"], row_r, border_radius=t["small_radius"])
            x = row_r.x + 10
            if ic:
                icons.draw(surface, ic, pygame.Rect(x, row_r.centery - 10, 20, 20), fg)
                x += 30
            shapes().text_fit(surface, text, fs, fg, x, row_r.centery - self.ode.text_size("Ag", fs)[1] // 2,
                              row_r.right - x - 8)
        surface.set_clip(old)
        total = len(self.items) * self.row_height
        if total > r.h:
            h = max(24, r.h * r.h // total)
            y = r.y + int((r.h - h) * self.scroll / max(1, total - r.h))
            pygame.draw.rect(surface, t["border"], (r.right - 7, y, 4, h), border_radius=2)
        pygame.draw.rect(surface, t["border_focus"] if self.show_focus() else mix(t["border"], t["bg"], 0.4),
                         r, 2 if self.show_focus() else 1, border_radius=t["radius"])


# ----------------------------------------------------------------------
# tabs and menus
# ----------------------------------------------------------------------
class tabs(widget):
    """Pages with a tab bar on top. pages: [("Title", widget), ...].
    on_change(index). Left/Right switch tabs when the bar has the focus."""

    focusable = True

    def __init__(self, pages, selected=0, on_change=None, bar_height=46, **kw):
        super().__init__(**kw)
        self.pages = list(pages)
        for _t, w in self.pages:
            w.parent = self
        self.selected = selected
        self.on_change = on_change
        self.bar_height = bar_height
        self._x = anim(0.0, duration=0.2)
        self._w = anim(0.0, duration=0.2)
        self._hover_i = -1
        self._placed = False

    def children(self):
        if 0 <= self.selected < len(self.pages):
            return [self.pages[self.selected][1]]
        return []

    def default_size(self):
        w = max([p.pref_size()[0] for _t, p in self.pages] + [sum(self._tab_w(i) for i in range(len(self.pages)))])
        h = max([p.pref_size()[1] for _t, p in self.pages] + [0])
        return (w, h + self.bar_height + 8)

    def _tab_w(self, i):
        return self.ode.text_size(self.pages[i][0], self.theme["font_size"])[0] + 36

    def _tab_rects(self):
        x = self.rect.x
        out = []
        for i in range(len(self.pages)):
            w = self._tab_w(i)
            out.append(pygame.Rect(x, self.rect.y, w, self.bar_height))
            x += w + 4
        return out

    def body(self):
        return pygame.Rect(self.rect.x, self.rect.y + self.bar_height + 8, self.rect.w,
                           self.rect.h - self.bar_height - 8)

    def layout(self, rect):
        super().layout(rect)
        for c in self.children():
            c.layout(self.body())
        rs = self._tab_rects()
        if rs and 0 <= self.selected < len(rs):
            if not self._placed:
                self._x.set(rs[self.selected].x)
                self._w.set(rs[self.selected].w)
                self._placed = True
            else:
                self._x.to(rs[self.selected].x)
                self._w.to(rs[self.selected].w)

    def select(self, i, notify=True):
        if 0 <= i < len(self.pages) and i != self.selected:
            self.selected = i
            self.layout(self.rect)
            if notify:
                _call(self.on_change, i)
            return "changed"
        return None

    def on_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self._hover_i = next((i for i, r in enumerate(self._tab_rects()) if r.collidepoint(event.pos)), -1)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, r in enumerate(self._tab_rects()):
                if r.collidepoint(event.pos):
                    return self.select(i) or "press"
        if event.type == pygame.KEYDOWN and self.focused:
            if event.key == pygame.K_RIGHT:
                return self.select(min(len(self.pages) - 1, self.selected + 1))
            if event.key == pygame.K_LEFT:
                return self.select(max(0, self.selected - 1))
        return super().on_event(event)

    def paint(self, surface):
        t = self.theme
        rs = self._tab_rects()
        pygame.draw.line(surface, mix(t["border"], t["bg"], 0.5), (self.rect.x, self.rect.y + self.bar_height),
                         (self.rect.right, self.rect.y + self.bar_height))
        for i, r in enumerate(rs):
            if i == self._hover_i and self.hovered and i != self.selected:
                pygame.draw.rect(surface, t["surface_hover"], r, border_radius=t["small_radius"])
            col = t["text"] if i == self.selected else t["text_muted"]
            self._text(surface, self.pages[i][0], t["font_size"], col, r.center, "center", bold=(i == self.selected))
        if rs:
            pygame.draw.rect(surface, t["accent"], (int(self._x.value), self.rect.y + self.bar_height - 3,
                                                    int(self._w.value), 3), border_radius=2)
            if self.show_focus() and 0 <= self.selected < len(rs):
                pygame.draw.rect(surface, t["border_focus"], rs[self.selected].inflate(2, -6), 2,
                                 border_radius=t["small_radius"])
        for c in self.children():
            c.draw(surface)


class menu_bar(widget):
    """A bar of menus at the top of the screen.

    menus: [("File", [("Open", callback), ("Save", callback, "Ctrl+S"),
                      None,  # separator
                      ("Quit", callback)]), ...]
    """

    def __init__(self, menus, height=38, **kw):
        super().__init__(**kw)
        self.menus = list(menus)
        self.height = height
        self.open_index = -1
        self._hover_i = -1

    def default_size(self):
        return (sum(r.w for r in self._title_rects()) + 20, self.height)

    def _title_rects(self):
        x = self.rect.x + 6
        out = []
        for title, _items in self.menus:
            w = self.ode.text_size(title, self.theme["font_size"] - 2)[0] + 28
            out.append(pygame.Rect(x, self.rect.y, w, self.rect.h or self.height))
            x += w
        return out

    def _open(self, i):
        r = self._title_rects()[i]
        # opening closes the previous menu first (which resets open_index)
        self.ode.overlays.open_popup(_menu_popup(self.menus[i][1], (r.x, r.bottom), owner=self))
        self.open_index = i

    def closed(self):
        self.open_index = -1

    def on_event(self, event):
        rs = self._title_rects()
        if event.type == pygame.MOUSEMOTION:
            self._hover_i = next((i for i, r in enumerate(rs) if r.collidepoint(event.pos)), -1)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, r in enumerate(rs):
                if r.collidepoint(event.pos):
                    self._open(i)
                    return "open"
        return None

    def paint(self, surface):
        t = self.theme
        pygame.draw.rect(surface, t["surface"], self.rect)
        pygame.draw.line(surface, mix(t["border"], t["bg"], 0.5), self.rect.bottomleft, self.rect.bottomright)
        for i, r in enumerate(self._title_rects()):
            if i == self.open_index or (i == self._hover_i and self.hovered):
                pygame.draw.rect(surface, t["surface_hover"], r.inflate(-4, -8), border_radius=t["small_radius"])
            self._text(surface, self.menus[i][0], t["font_size"] - 2, t["text"], r.center, "center")


# ----------------------------------------------------------------------
# popups (dropdown lists, menus, context menus)
# ----------------------------------------------------------------------
def _screen_rect():
    surf = pygame.display.get_surface()
    return surf.get_rect() if surf is not None else pygame.Rect(0, 0, *ODE().size())


class _list_popup(widget):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.row_h = 38
        n = min(len(owner.options), owner.max_visible)
        r = pygame.Rect(owner.rect.x, owner.rect.bottom + 4, owner.rect.w, n * self.row_h + 8)
        scr = _screen_rect()
        if r.bottom > scr.bottom and owner.rect.y - r.h - 4 >= 0:
            r.bottom = owner.rect.y - 4
        self.rect = r.clamp(scr) if r.h <= scr.h else r
        self.top = max(0, min(owner.selected, len(owner.options) - n))
        self.index = owner.selected
        self.visible_rows = n

    def _i_at(self, pos):
        if not self.rect.collidepoint(pos):
            return -1
        i = self.top + int((pos[1] - self.rect.y - 4) // self.row_h)
        return i if 0 <= i < len(self.owner.options) else -1

    def _pick(self, i):
        self.ode.overlays.close_popup()
        self.owner.select(i)

    def _see(self):
        if self.index < self.top:
            self.top = self.index
        elif self.index >= self.top + self.visible_rows:
            self.top = self.index - self.visible_rows + 1

    def on_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            i = self._i_at(event.pos)
            if i >= 0:
                self.index = i
        elif event.type == pygame.MOUSEWHEEL:
            self.top = max(0, min(len(self.owner.options) - self.visible_rows, self.top - event.y))
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            i = self._i_at(event.pos)
            if i >= 0:
                self._pick(i)
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_DOWN:
                self.index = min(len(self.owner.options) - 1, self.index + 1)
                self._see()
            elif event.key == pygame.K_UP:
                self.index = max(0, self.index - 1)
                self._see()
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                if self.index >= 0:
                    self._pick(self.index)
        return True

    def close(self):
        self.owner.closed()

    def paint(self, surface):
        t = self.theme
        shapes().shadow(surface, self.rect, t["radius"])
        pygame.draw.rect(surface, t["surface"], self.rect, border_radius=t["radius"])
        pygame.draw.rect(surface, t["border"], self.rect, 1, border_radius=t["radius"])
        fs = t["font_size"] - 2
        for k in range(self.visible_rows):
            i = self.top + k
            if i >= len(self.owner.options):
                break
            r = pygame.Rect(self.rect.x + 4, self.rect.y + 4 + k * self.row_h, self.rect.w - 8, self.row_h)
            fg = t["text"]
            if i == self.index:
                pygame.draw.rect(surface, t["accent"], r, border_radius=t["small_radius"])
                fg = t["accent_text"]
            shapes().text_fit(surface, self.owner.options[i], fs, fg, r.x + 10,
                              r.centery - self.ode.text_size("Ag", fs)[1] // 2, r.w - 20)
        if len(self.owner.options) > self.visible_rows:
            total = len(self.owner.options)
            h = max(20, self.rect.h * self.visible_rows // total)
            y = self.rect.y + (self.rect.h - h) * self.top // max(1, total - self.visible_rows)
            pygame.draw.rect(surface, t["border"], (self.rect.right - 6, y, 3, h), border_radius=2)


class _menu_popup(widget):
    def __init__(self, items, pos, owner=None):
        super().__init__()
        self.items = list(items)
        self.owner = owner
        self.row_h = 36
        t = self.theme
        fs = t["font_size"] - 2
        w = 160
        for it in self.items:
            if it:
                w = max(w, self.ode.text_size(it[0], fs)[0] + 60 +
                        (self.ode.text_size(it[2], fs - 2)[0] + 30 if len(it) > 2 and it[2] else 0))
        h = sum(self.row_h if it else 11 for it in self.items) + 8
        self.rect = pygame.Rect(pos[0], pos[1], w, h).clamp(_screen_rect())
        self.index = -1

    def _rows(self):
        y = self.rect.y + 4
        out = []
        for i, it in enumerate(self.items):
            h = self.row_h if it else 11
            out.append((i, it, pygame.Rect(self.rect.x + 4, y, self.rect.w - 8, h)))
            y += h
        return out

    def _enabled(self, it):
        return it and (len(it) < 4 or it[3])

    def _run(self, i):
        it = self.items[i]
        self.ode.overlays.close_popup()
        if self._enabled(it):
            _call(it[1])

    def on_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.index = next((i for i, it, r in self._rows() if it and r.collidepoint(event.pos)), -1)
            if isinstance(self.owner, menu_bar) and not self.rect.collidepoint(event.pos):
                for j, r in enumerate(self.owner._title_rects()):
                    if r.collidepoint(event.pos) and j != self.owner.open_index:
                        self.owner._open(j)
                        break
        elif event.type == pygame.MOUSEBUTTONUP and event.button in (1, 3):
            for i, it, r in self._rows():
                if it and r.collidepoint(event.pos):
                    self._run(i)
                    break
        elif event.type == pygame.KEYDOWN:
            real = [i for i, it in enumerate(self.items) if it]
            if not real:
                return True
            if event.key == pygame.K_DOWN:
                later = [i for i in real if i > self.index]
                self.index = later[0] if later else real[0]
            elif event.key == pygame.K_UP:
                earlier = [i for i in real if i < self.index]
                self.index = earlier[-1] if earlier else real[-1]
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) and self.index >= 0:
                self._run(self.index)
            elif isinstance(self.owner, menu_bar) and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                n = len(self.owner.menus)
                d = 1 if event.key == pygame.K_RIGHT else -1
                self.owner._open((self.owner.open_index + d) % n)
        return True

    def close(self):
        if self.owner is not None and hasattr(self.owner, "closed"):
            self.owner.closed()

    def paint(self, surface):
        t = self.theme
        shapes().shadow(surface, self.rect, t["radius"])
        pygame.draw.rect(surface, t["surface"], self.rect, border_radius=t["radius"])
        pygame.draw.rect(surface, t["border"], self.rect, 1, border_radius=t["radius"])
        fs = t["font_size"] - 2
        for i, it, r in self._rows():
            if not it:
                pygame.draw.line(surface, mix(t["border"], t["bg"], 0.5), (r.x + 8, r.centery), (r.right - 8, r.centery))
                continue
            on = self._enabled(it)
            fg = t["text"] if on else t["text_disabled"]
            if i == self.index and on:
                pygame.draw.rect(surface, t["accent"], r, border_radius=t["small_radius"])
                fg = t["accent_text"]
            self._text(surface, it[0], fs, fg, (r.x + 14, r.centery), "midleft")
            if len(it) > 2 and it[2]:
                self._text(surface, it[2], fs - 2, fg if i == self.index else t["text_muted"],
                           (r.right - 12, r.centery), "midright")


# ----------------------------------------------------------------------
# windows and dialogs
# ----------------------------------------------------------------------
class window(widget):
    """A window inside the screen: title bar you can drag, close button,
    any widget as content. window(...).open() shows it."""

    TITLE_H = 40

    def __init__(self, title="", content=None, rect=(120, 120, 520, 360), closable=True,
                 draggable=True, on_close=None, modal=False, padding=16, **kw):
        super().__init__(rect=rect, **kw)
        self.title = title
        self.content = content
        if content is not None:
            content.parent = self
        self.closable = closable
        self.draggable = draggable
        self.on_close = on_close
        self.modal = modal
        self.padding = padding
        self.is_open = False
        self._drag = None
        self._close_hover = False
        self._appear = anim(0.0, duration=0.16)

    def children(self):
        return [self.content] if self.content is not None else []

    def body(self):
        p = self.padding
        return pygame.Rect(self.rect.x + p, self.rect.y + self.TITLE_H + p,
                           self.rect.w - 2 * p, self.rect.h - self.TITLE_H - 2 * p)

    def _close_rect(self):
        return pygame.Rect(self.rect.right - 36, self.rect.y + 6, 28, 28)

    def layout(self, rect=None):
        if rect is not None:
            self.rect = pygame.Rect(rect)
        if self.content is not None:
            self.content.layout(self.body())

    def center_on_screen(self):
        self.rect.center = _screen_rect().center
        return self

    def open(self):
        if not self.is_open:
            self.is_open = True
            self._appear.set(0)
            self._appear.to(1)
            self.layout()
            if self.modal:
                self._prev_focus = self.ode.focus.current
                # the screen behind stops getting mouse moves: clear its hover
                root = self.ode.focus.root
                if root is not None and hasattr(root, "unhover"):
                    root.unhover()
                for w in self.ode.overlays.windows:
                    w.unhover()
                self.ode.overlays.modals.append(self)
            else:
                self.ode.overlays.windows.append(self)
            self.ode.focus.set(None)
            self.opened()
        else:
            self.ode.overlays.raise_window(self)
        return self

    def opened(self):
        pass

    def close(self, result=None):
        if not self.is_open:
            return
        self.is_open = False
        ov = self.ode.overlays
        if self in ov.windows:
            ov.windows.remove(self)
        if self in ov.modals:
            ov.modals.remove(self)
            self.ode.focus.set(getattr(self, "_prev_focus", None))
        elif self.ode.focus.inside(self):
            self.ode.focus.set(None)
        _call(self.on_close, result)

    def on_event(self, event):
        self.layout()
        if event.type == pygame.MOUSEMOTION:
            self._close_hover = self._close_rect().collidepoint(event.pos)
            if self._drag:
                dx, dy = self._drag
                r = pygame.Rect(event.pos[0] - dx, event.pos[1] - dy, self.rect.w, self.rect.h)
                scr = _screen_rect()
                r.x = max(scr.x - r.w + 80, min(scr.right - 80, r.x))
                r.y = max(scr.y, min(scr.bottom - self.TITLE_H, r.y))
                self.rect = r
                self.layout()
                return "move"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.closable and self._close_rect().collidepoint(event.pos):
                self._close_down = True
                return "press"
            bar = pygame.Rect(self.rect.x, self.rect.y, self.rect.w, self.TITLE_H)
            if self.draggable and bar.collidepoint(event.pos):
                self._drag = (event.pos[0] - self.rect.x, event.pos[1] - self.rect.y)
                return "press"
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self._drag:
                self._drag = None
                return "release"
            if getattr(self, "_close_down", False):
                self._close_down = False
                if self._close_rect().collidepoint(event.pos):
                    self.close(None)
                    return "close"
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and self.closable:
            if self.modal or self.ode.focus.inside(self):
                self.close(None)
                return "close"
        if self.content is not None:
            return self.content.handle_event(event)
        return None

    def paint(self, surface):
        t = self.theme
        k = self._appear.value
        r = self.rect if k >= 1 else self.rect.inflate(-int(24 * (1 - k)), -int(24 * (1 - k)))
        shapes().shadow(surface, r, t["radius"] + 4, size=18)
        pygame.draw.rect(surface, t["surface"], r, border_radius=t["radius"] + 4)
        bar = pygame.Rect(r.x, r.y, r.w, self.TITLE_H)
        pygame.draw.rect(surface, t["surface_alt"], bar, border_top_left_radius=t["radius"] + 4,
                         border_top_right_radius=t["radius"] + 4)
        pygame.draw.rect(surface, t["border"], r, 1, border_radius=t["radius"] + 4)
        shapes().text_fit(surface, self.title, t["font_size"] - 2, t["text"], r.x + 16,
                          bar.centery - self.ode.text_size("Ag", t["font_size"] - 2)[1] // 2, r.w - 70)
        if self.closable:
            cr = self._close_rect()
            if self._close_hover:
                pygame.draw.rect(surface, t["danger"], cr, border_radius=t["small_radius"])
            icons.draw(surface, "close", cr.inflate(-8, -8), t["text"])
        if k >= 1 and self.content is not None:
            old = surface.get_clip()
            clip = self.rect.inflate(-2, -2)
            surface.set_clip(clip.clip(old) if old else clip)
            self.content.draw(surface)
            surface.set_clip(old)


class dialog(window):
    """A modal message with buttons. on_result(button_text) is called when
    a button is pressed (None for Esc / close). Blocks the rest of the UI
    until it is closed.

        dialog("Delete?", "This can't be undone.", ("Delete", "Cancel"),
               on_result=lambda b: ...).open()
    """

    def __init__(self, title, text="", buttons=("OK",), on_result=None, width=520,
                 default=0, kinds=None, content=None, **kw):
        self.on_result = on_result
        self.buttons = []
        kinds = kinds or {}
        for i, b in enumerate(buttons):
            kind = kinds.get(b, "primary" if i == default else "normal")
            self.buttons.append(button(b, on_click=(lambda b=b: self.close(b)), kind=kind))
        self.default = default
        body = []
        if text:
            body.append(label(text, wrap=True, color=None))
        if content is not None:
            body.append(content)
        body.append(spacer(weight=1))
        body.append(row([spacer()] + self.buttons, spacing=10))
        col = column(body, spacing=16)
        # measure the height the text needs at this width
        inner_w = width - 32
        lab = body[0] if text else None
        if lab is not None:
            lab._wrap_w = inner_w
        h = col.pref_size()[1] + window.TITLE_H + 32 + 10
        r = pygame.Rect(0, 0, width, max(180, h))
        r.center = _screen_rect().center
        super().__init__(title, col, rect=r, modal=True,
                         on_close=lambda result: _call(self.on_result, result), **kw)

    def opened(self):
        if 0 <= self.default < len(self.buttons):
            self.ode.focus.set(self.buttons[self.default])


def message_box(title, text, on_result=None, button_text="OK"):
    """A modal message with one button."""
    return dialog(title, text, (button_text,), on_result=on_result).open()


def confirm(title, text, on_result=None, yes="Yes", no="No", danger=False):
    """Ask yes/no. on_result(True) or on_result(False)."""
    kinds = {yes: "danger"} if danger else None
    return dialog(title, text, (yes, no), kinds=kinds,
                  on_result=lambda b: _call(on_result, b == yes)).open()


def toast(text, kind="info", seconds=3.0):
    """A short message that appears at the bottom and fades away.
    kind: "info", "success", "warning" or "danger"."""
    ODE().overlays.toast(text, kind, seconds)


class file_picker(window):
    """Choose a file (or a folder with pick_folder=True).

    on_pick(path) gets the full path, or None when cancelled.
    extensions=[".png", ".jpg"] shows only those files.
    """

    def __init__(self, on_pick=None, start_dir=None, extensions=None, pick_folder=False,
                 show_hidden=False, title=None, rect=None, **kw):
        self.on_pick = on_pick
        self.extensions = [e.lower() for e in extensions] if extensions else None
        self.pick_folder = pick_folder
        self.show_hidden = show_hidden
        self.path = os.path.abspath(start_dir or os.path.expanduser("~"))
        self._fs = apps_mODE()
        self.path_label = label("", size=18, color=None)
        self.listing = scroll_list([], on_activate=self._activate, on_select=self._selected)
        self.listing.weight = 1
        self.name_label = label("", size=18)
        up = button("", icon="up", on_click=self.go_up, tooltip="Parent folder", min_size=(44, 40))
        home = button("", icon="home", on_click=lambda: self.go(os.path.expanduser("~")),
                      tooltip="Home folder", min_size=(44, 40))
        self.ok = button("Choose folder" if pick_folder else "Open", kind="primary", on_click=self._ok)
        cancel = button("Cancel", on_click=lambda: self.close(None))
        top = row([up, home, self.path_label], spacing=8, align="center")
        self.path_label.weight = 1
        bottom = row([self.name_label, cancel, self.ok], spacing=10, align="center")
        self.name_label.weight = 1
        content = column([top, self.listing, bottom], spacing=12)
        if rect is None:
            scr = _screen_rect()
            w, h = min(760, scr.w - 40), min(560, scr.h - 40)
            rect = pygame.Rect(0, 0, w, h)
            rect.center = scr.center
        super().__init__(title or ("Choose a folder" if pick_folder else "Open a file"),
                         content, rect=rect, modal=True, **kw)
        self.go(self.path)

    def _drives(self):
        return ["%s:\\" % d for d in string.ascii_uppercase if os.path.exists("%s:\\" % d)]

    def go(self, path):
        if path == "":
            # Windows: the list of drives
            self.path = ""
            self.path_label.text = "This PC"
            self.listing.set_items([("folder", d, d) for d in self._drives()])
            return
        path = os.path.abspath(path)
        folders, files = self._fs.list_dir(path, self.show_hidden, self.extensions)
        if not folders and not files and not os.path.isdir(path):
            toast("Can't open " + path, "danger")
            return
        self.path = path
        self.path_label.text = path
        items = [("folder", f, os.path.join(path, f)) for f in folders]
        if not self.pick_folder:
            items += [("file", f, os.path.join(path, f)) for f in files]
        self.listing.set_items(items)
        self.name_label.text = ""

    def go_up(self):
        if self.path == "":
            return
        parent = os.path.dirname(self.path.rstrip("\\/")) if len(self.path) > 3 or os.name != "nt" else ""
        if os.name == "nt" and (parent == "" or parent == self.path):
            self.go("")
        elif parent and parent != self.path:
            self.go(parent)

    def _selected(self, i, item):
        self.name_label.text = scroll_list._parts(item)[1]

    def _activate(self, i, item):
        kind, _name, full = item
        if kind == "folder":
            self.go(full)
        else:
            self._finish(full)

    def _ok(self):
        v = self.listing.value()
        if self.pick_folder:
            self._finish(v if v and os.path.isdir(v) else (self.path or None))
        elif v and os.path.isfile(v):
            self._finish(v)
        elif v and os.path.isdir(v):
            self.go(v)

    def _finish(self, path):
        cb = self.on_pick
        self.on_pick = None
        self.close(None)
        _call(cb, path)

    def close(self, result=None):
        cb = self.on_pick
        self.on_pick = None
        self.on_close = None
        window.close(self, None)
        if cb is not None:
            _call(cb, None)


# ----------------------------------------------------------------------
# the overlay layer
# ----------------------------------------------------------------------
class _Overlays:
    TOAST_COLORS = {"info": "info", "success": "success", "warning": "warning", "danger": "danger"}

    def __init__(self):
        self.popup = None
        self.windows = []
        self.modals = []
        self.toasts = []
        self._hint = None
        self._hint_t0 = 0.0
        self._hint_blocked = False
        self.mouse_pos = (0, 0)

    # popups
    def open_popup(self, p):
        self.close_popup()
        self.popup = p

    def close_popup(self):
        p, self.popup = self.popup, None
        if p is not None and hasattr(p, "close"):
            p.close()

    def context_menu(self, items, pos):
        self.open_popup(_menu_popup(items, pos))

    # windows
    def raise_window(self, w):
        if w in self.windows:
            self.windows.remove(w)
            self.windows.append(w)

    # tooltips / toasts
    def hint(self, w):
        if w is not self._hint:
            self._hint = w
            self._hint_t0 = time.monotonic()
            self._hint_blocked = False

    def toast(self, text, kind="info", seconds=3.0):
        self.toasts.append({"text": str(text), "kind": kind, "t0": time.monotonic(),
                            "life": float(seconds)})
        self.toasts = self.toasts[-5:]

    def busy(self):
        return bool(self.popup or self.modals)

    def handle_event(self, event):
        """True when the event was used here (do not pass it on)."""
        if event.type == pygame.MOUSEMOTION:
            self.mouse_pos = event.pos
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN, pygame.MOUSEWHEEL):
            self._hint_blocked = True
        if self.popup is not None:
            p = self.popup
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.close_popup()
                return True
            if event.type == pygame.MOUSEBUTTONDOWN and not p.rect.collidepoint(event.pos):
                self.close_popup()
                owner = getattr(p, "owner", None)
                # a click on a menu title switches menus; elsewhere it just closes
                if isinstance(owner, menu_bar):
                    for j, r in enumerate(owner._title_rects()):
                        if r.collidepoint(event.pos) and j != owner.open_index:
                            owner._open(j)
                return True
            if event.type in (pygame.KEYDOWN, pygame.TEXTINPUT, pygame.MOUSEBUTTONDOWN,
                              pygame.MOUSEBUTTONUP, pygame.MOUSEWHEEL):
                p.handle_event(event)
                return True
            if event.type == pygame.MOUSEMOTION:
                p.handle_event(event)
                return p.rect.collidepoint(event.pos) or isinstance(getattr(p, "owner", None), menu_bar)
        if self.modals:
            self.modals[-1].handle_event(event)
            return event.type not in (pygame.QUIT, pygame.VIDEORESIZE, pygame.WINDOWRESIZED)
        if self.windows:
            if _is_mouse(event):
                hit = None
                for w in reversed(self.windows):
                    if w._drag or w.rect.collidepoint(event.pos):
                        hit = w
                        break
                if hit is not None:
                    if event.type == pygame.MOUSEBUTTONDOWN:
                        self.raise_window(hit)
                    for w in self.windows:
                        if w is not hit and event.type == pygame.MOUSEMOTION:
                            w.unhover()
                    hit.handle_event(event)
                    return True
                if event.type == pygame.MOUSEMOTION:
                    for w in self.windows:
                        w.unhover()
                    return False
                if event.type == pygame.MOUSEBUTTONUP:
                    for w in self.windows:
                        w.handle_event(event)
                return False
            if event.type in (pygame.KEYDOWN, pygame.TEXTINPUT):
                for w in reversed(self.windows):
                    if ODE().focus.inside(w):
                        w.handle_event(event)
                        return True
        return False

    def update(self, dt):
        now = time.monotonic()
        self.toasts = [t for t in self.toasts if now - t["t0"] < t["life"] + 0.4]
        for w in self.windows + self.modals:
            w.update(dt)

    def draw(self, surface):
        th = ODE().theme
        for w in self.windows:
            w.draw(surface)
        for i, w in enumerate(self.modals):
            dim = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            c = th["dim"]
            dim.fill(c if len(c) == 4 else (*c[:3], 150))
            surface.blit(dim, (0, 0))
            w.draw(surface)
        if self.popup is not None:
            self.popup.draw(surface)
        self._draw_hint(surface, th)
        self._draw_toasts(surface, th)

    def _draw_hint(self, surface, th):
        w = self._hint
        if w is None or self._hint_blocked or self.popup is not None:
            return
        if not getattr(w, "hovered", False) or not w.tooltip:
            return
        if time.monotonic() - self._hint_t0 < 0.55:
            return
        ode = ODE()
        lines = shapes().wrap(w.tooltip, th["small_font_size"], 360)
        surfs = [ode.render_text(l, th["small_font_size"], th["tooltip_text"]) for l in lines]
        bw = max(s.get_width() for s in surfs) + 20
        bh = sum(s.get_height() for s in surfs) + 12
        r = pygame.Rect(self.mouse_pos[0] + 14, self.mouse_pos[1] + 22, bw, bh)
        r.clamp_ip(surface.get_rect())
        pygame.draw.rect(surface, th["tooltip_bg"], r, border_radius=th["small_radius"])
        y = r.y + 6
        for s in surfs:
            surface.blit(s, (r.x + 10, y))
            y += s.get_height()

    def _draw_toasts(self, surface, th):
        if not self.toasts:
            return
        ode = ODE()
        now = time.monotonic()
        sw, sh = surface.get_size()
        y = sh - 30
        for t in reversed(self.toasts):
            age = now - t["t0"]
            a = min(1.0, age / 0.2) * (1.0 if age < t["life"] else max(0.0, 1 - (age - t["life"]) / 0.4))
            fs = th["font_size"] - 2
            txt = ode.render_text(t["text"], fs, th["text"])
            w, h = min(sw - 40, txt.get_width() + 62), txt.get_height() + 24
            box = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.rect(box, (*th["surface_alt"][:3], 245), box.get_rect(), border_radius=h // 2)
            col = th.get(self.TOAST_COLORS.get(t["kind"], "info"), th["info"])
            pygame.draw.circle(box, col, (22, h // 2), 7)
            box.blit(txt, (40, (h - txt.get_height()) // 2))
            box.set_alpha(int(255 * a))
            y -= h + int(10 * a)
            surface.blit(box, ((sw - w) // 2, y + int((1 - a) * 16)))


# ----------------------------------------------------------------------
# keyboard focus
# ----------------------------------------------------------------------
class focus_manager:
    """Moves the keyboard focus with Tab / Shift+Tab across every focusable
    widget of the screen (and the open windows); a click focuses what was
    clicked. The focused widget gets the keys (Enter, Space, arrows...).
    `keyboard` is True after Tab, so focus rings show only for keyboard use.
    """

    def __init__(self):
        self.root = None
        self.current = None
        self.keyboard = False

    def roots(self):
        ov = ODE().overlays
        if ov.modals:
            return [ov.modals[-1]]
        return ([self.root] if self.root is not None else []) + list(ov.windows)

    def focusables(self):
        out = []
        for r in self.roots():
            if isinstance(r, (list, tuple)):
                items = [w for x in r for w in x.walk()]
            else:
                items = r.walk()
            for w in items:
                if getattr(w, "focusable", False) and getattr(w, "enabled", True) and getattr(w, "visible", True):
                    out.append(w)
        return out

    def set(self, w):
        if self.current is not None and self.current is not w:
            self.current.focused = False
        self.current = w
        if w is not None:
            w.focused = True

    def next(self, step=1):
        items = self.focusables()
        if not items:
            self.set(None)
            return None
        if self.current in items:
            i = (items.index(self.current) + step) % len(items)
        else:
            i = 0 if step > 0 else len(items) - 1
        self.set(items[i])
        return items[i]

    def inside(self, container_widget):
        p = self.current
        while p is not None:
            if p is container_widget:
                return True
            p = getattr(p, "parent", None)
        return False

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
            if ODE().overlays.popup is not None:
                return False
            cur = self.current
            if cur is not None and getattr(cur, "wants_tab", False) and not (event.mod & pygame.KMOD_CTRL):
                return False
            self.keyboard = True
            self.next(-1 if event.mod & pygame.KMOD_SHIFT else 1)
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
            ov = ODE().overlays
            if ov.popup is not None:
                return False
            if ov.modals and not ov.modals[-1].rect.collidepoint(event.pos):
                return False    # clicks outside a dialog keep its focus
            hit = None
            for w in self.focusables():
                vr = w.visible_rect() if hasattr(w, "visible_rect") else w.rect
                if vr is not None and vr.collidepoint(event.pos):
                    hit = w
            self.keyboard = False
            self.set(hit)
        return False


# ----------------------------------------------------------------------
# scenes and the app loop
# ----------------------------------------------------------------------
class scene:
    """One screen of your program. Put your widgets in `self.root` (usually
    a column) or override handle_event/update/draw for full control.

    on_enter(**data) runs when the app switches to it, on_exit() when it
    leaves. self.app is the running app.
    """

    def __init__(self):
        self.ode = ODE()
        self.app = None
        self.root = None

    def on_enter(self, **data):
        pass

    def on_exit(self):
        pass

    def handle_event(self, event):
        if self.root is not None:
            return self.root.handle_event(event)
        return None

    def update(self, dt):
        if self.root is not None:
            self.root.update(dt)

    def layout(self, rect):
        if self.root is not None and not getattr(self.root, "_fixed", False):
            self.root.layout(rect)

    def draw(self, surface):
        surface.fill(self.ode.theme["bg"])
        if self.root is not None:
            self.root.draw(surface)


class app:
    """A ready main loop: window, scenes, focus, overlays, custom cursor.

        a = app("My program", size=(1280, 720))
        a.add("home", HomeScene())
        a.run("home")

    fullscreen=True opens fullscreen at the desktop size (the ODE default).
    cursor=True draws ODE's own mouse pointer (mouse/m.png).
    """

    def __init__(self, title="ODE", size=(1280, 720), fullscreen=False, fps=60,
                 theme=None, resizable=True, cursor=False, quit_on_escape=False, icon=None):
        self.ode = ODE()
        if theme is not None:
            self.ode.set_theme(theme)
        self.ode.configure(size=None if fullscreen else size, fullscreen=fullscreen,
                           title=title, resizable=resizable, icon=icon)
        self.ode.start()
        self.screen = self.ode.screen()
        self.ode.app = self
        self.fps = fps
        self.quit_on_escape = quit_on_escape
        self.scenes = {}
        self.stack = []
        self.running = True
        self.frames = 0
        self._cursor = mouse().mouse_obj(self.screen) if cursor else None

    @property
    def current(self):
        return self.stack[-1] if self.stack else None

    def add(self, name, sc):
        sc.app = self
        self.scenes[name] = sc
        return sc

    def _get(self, s):
        if isinstance(s, scene):
            s.app = self
            return s
        return self.scenes[s]

    def _enter(self, sc, data):
        self.ode.focus.set(None)
        self.ode.overlays.close_popup()
        sc.on_enter(**data)
        self.ode.focus.root = sc.root
        sc.layout(self.ode.screen().get_rect())

    def switch(self, s, **data):
        """Replace the current scene."""
        sc = self._get(s)
        if self.stack:
            self.stack.pop().on_exit()
        self.stack.append(sc)
        self._enter(sc, data)
        return sc

    def push(self, s, **data):
        """Open a scene on top; pop() comes back."""
        sc = self._get(s)
        self.stack.append(sc)
        self._enter(sc, data)
        return sc

    def pop(self, **data):
        if len(self.stack) > 1:
            self.stack.pop().on_exit()
            self.ode.focus.set(None)
            self.ode.focus.root = self.current.root
            self.current.layout(self.ode.screen().get_rect())
        return self.current

    def quit(self):
        self.running = False

    def frame(self, events=None, dt=None):
        """Run one frame. Tests can pass their own events (and dt)."""
        ode = self.ode
        if dt is None:
            dt = ode.clock().tick(self.fps) / 1000.0
        if events is None:
            events = pygame.event.get()
        ode.size()          # picks up a resized window
        surface = ode.screen()
        rect = surface.get_rect()
        sc = self.current
        if sc is not None:
            ode.focus.root = sc.root
            sc.layout(rect)
        for e in events:
            if e.type == pygame.QUIT:
                self.quit()
                continue
            if self._cursor:
                self._cursor["handle_event"](e)
            if ode.handle_event(e):
                continue
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE and self.quit_on_escape:
                self.quit()
                continue
            sc = self.current
            if sc is not None:
                sc.handle_event(e)
        sc = self.current
        ode.size()
        surface = ode.screen()
        rect = surface.get_rect()
        if sc is not None:
            ode.focus.root = sc.root
            sc.layout(rect)
            sc.update(dt)
        ode.overlays.update(dt)
        if sc is not None:
            sc.draw(surface)
        else:
            surface.fill(ode.theme["bg"])
        ode.draw_overlays(surface)
        if self._cursor:
            self._cursor["update"](surface)
        pygame.display.flip()
        self.frames += 1
        return self.running

    def run(self, first=None, **data):
        """Main loop until quit() or the window is closed."""
        if first is not None:
            self.switch(first, **data)
        while self.running:
            self.frame()
