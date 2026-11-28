"""Drawing helpers shared by the screens: text, rounded boxes, app icons,
the IFelx logo, the wallpaper, a drag tracker and a scrolling app grid."""
import os
import zlib

import pygame

from ODE import ODE, anim, icons, mix, shapes

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
LOGO = os.path.join(ASSETS, "logo.png")

# tile colours for apps that do not name one (IFelx blue first)
PALETTE = [(21, 90, 182), (14, 116, 144), (79, 70, 229), (176, 64, 56),
           (196, 120, 32), (36, 132, 84), (122, 64, 168), (72, 76, 88)]


def short_path(p):
    """A path with the home folder written as ~ (shorter, and keeps the
    user name out of screenshots)."""
    try:
        full = os.path.realpath(p)
        home = os.path.realpath(os.path.expanduser("~"))
    except OSError:
        return p
    if os.path.normcase(full).startswith(os.path.normcase(home) + os.sep):
        return "~" + full[len(home):]
    return full


def th():
    return ODE().theme


def k():
    """Size factor that follows the font size setting (22 = 1.0)."""
    return th()["font_size"] / 22.0


def px(v):
    return int(round(v * k()))


def text(surface, s, size, color, pos, anchor="topleft", bold=False):
    surf = ODE().render_text(s, max(8, int(size)), color, bold=bold)
    r = surf.get_rect(**{anchor: pos})
    surface.blit(surf, r)
    return r


def text_on_picture(surface, s, size, color, pos, anchor="topleft", bold=False):
    """Text with a soft shadow under it, readable on any wallpaper."""
    shade = (0, 0, 0) if sum(color[:3]) > 380 else (255, 255, 255)
    surf = ODE().render_text(s, max(8, int(size)), shade, bold=bold)
    surf.set_alpha(110)
    r = surf.get_rect(**{anchor: pos})
    surface.blit(surf, r.move(1, 2))
    return text(surface, s, size, color, pos, anchor, bold)


def text_w(s, size, bold=False):
    return ODE().text_size(s, max(8, int(size)), bold)[0]


def ellipsize(s, size, width, bold=False):
    if text_w(s, size, bold) <= width:
        return s
    while s and text_w(s + "…", size, bold) > width:
        s = s[:-1]
    return s + "…"


def box(surface, color, rect, radius=0, alpha=255):
    """A filled rounded box, optionally see-through."""
    rect = pygame.Rect(rect)
    if alpha >= 255:
        pygame.draw.rect(surface, color[:3], rect, border_radius=radius)
        return
    if rect.w <= 0 or rect.h <= 0:
        return
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(s, (*color[:3], max(0, int(alpha))), s.get_rect(), border_radius=radius)
    surface.blit(s, rect.topleft)


def dim(surface, amount):
    """Darken the whole surface; amount 0..1."""
    if amount <= 0:
        return
    c = th()["dim"]
    a = c[3] if len(c) == 4 else 150
    s = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    s.fill((*c[:3], int(a * min(1.0, amount))))
    surface.blit(s, (0, 0))


def shadow(surface, rect, radius, size=14):
    shapes().shadow(surface, pygame.Rect(rect), radius, size=size)


def on_color(bg):
    """Black or white text, whichever reads better on bg."""
    lum = 0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]
    return (17, 17, 17) if lum > 160 else (255, 255, 255)


# ---------------------------------------------------------------- images
_cache = {}


def image(path, size, color=None):
    """A PNG scaled to size (w, h), tinted when color is given; cached."""
    key = (path, tuple(size), color)
    if key in _cache:
        return _cache[key]
    try:
        img = pygame.image.load(path)
        img = img.convert_alpha() if pygame.display.get_surface() else img
    except (pygame.error, FileNotFoundError, OSError):
        _cache[key] = None
        return None
    iw, ih = img.get_size()
    kk = min(size[0] / float(max(1, iw)), size[1] / float(max(1, ih)))
    img = pygame.transform.smoothscale(img, (max(1, int(iw * kk)), max(1, int(ih * kk))))
    if color is not None:
        img = img.copy()
        img.fill((*color[:3], 255), special_flags=pygame.BLEND_RGBA_MULT)
    _cache[key] = img
    return img


def logo(size, color=None):
    return image(LOGO, (size, size), color if color is not None else th()["text"])


def app_color(app):
    if app.color:
        return app.color
    return PALETTE[zlib.crc32(app.name.encode("utf-8")) % len(PALETTE)]


def draw_app_icon(surface, app, rect, hover=0.0):
    """The rounded tile of an app: its colour, then a PNG, an ODE icon or
    the first letter of its name."""
    rect = pygame.Rect(rect)
    ic = app.icon
    # an app's own picture is drawn as it is, with no tile behind it
    if ic and ic not in icons.NAMES and os.path.isfile(str(ic)):
        img = image(ic, rect.size)
        if img is not None:
            if hover:
                box(surface, (255, 255, 255), rect.inflate(8, 8), int(rect.w * 0.3), alpha=int(40 * hover))
            surface.blit(img, img.get_rect(center=rect.center))
            return
    col = app_color(app)
    if hover:
        col = mix(col, (255, 255, 255), 0.12 * hover)
    rad = int(rect.w * 0.3)
    pygame.draw.rect(surface, col, rect, border_radius=rad)
    fg = on_color(col)
    if ic and ic in icons.NAMES:
        inner = rect.inflate(-int(rect.w * 0.44), -int(rect.h * 0.44))
        icons.draw(surface, ic, inner, fg, width=max(2, rect.w // 26))
        return
    letter = (app.name.strip()[:1] or "?").upper()
    if getattr(app, "terminal", False):
        # a command-line tool: its letter and a ">_" mark, it opens in the Terminal
        text(surface, letter, rect.h * 0.4, fg, (rect.centerx, rect.y + rect.h * 0.4), "center", bold=True)
        mark = pygame.Rect(0, 0, int(rect.w * 0.34), int(rect.h * 0.16))
        mark.midbottom = (rect.centerx, rect.bottom - int(rect.h * 0.1))
        s = mark.h
        pygame.draw.lines(surface, fg, False, [(mark.x, mark.y), (mark.x + s * 0.6, mark.centery),
                                              (mark.x, mark.bottom)], max(2, rect.w // 28))
        pygame.draw.line(surface, fg, (mark.x + s, mark.bottom - 1), (mark.right, mark.bottom - 1),
                         max(2, rect.w // 28))
        return
    text(surface, letter, rect.h * 0.46, fg, rect.center, "center", bold=True)


# ---------------------------------------------------------------- symbols
# Icons ODE does not have, drawn 4x bigger and scaled down so the edges are
# smooth and the line ends are round.
SYMBOLS = ("power", "restart", "sleep", "logout", "contrast", "chart")
_sym = {}


def symbol(surface, name, rect, color, width=2.0):
    import math
    rect = pygame.Rect(rect)
    s = max(8, min(rect.w, rect.h))
    key = (name, s, tuple(color[:3]), width)
    img = _sym.get(key)
    if img is None:
        k4 = 4
        n = s * k4
        surf = pygame.Surface((n, n), pygame.SRCALPHA)
        c = (*color[:3], 255)
        w = max(2.0, width * k4)
        cx = cy = n / 2.0
        r = n * 0.36

        def dot(p):
            pygame.draw.circle(surf, c, (int(p[0]), int(p[1])), int(w / 2))

        def seg(p, q):
            steps = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) / (w / 4)))
            for i in range(steps + 1):
                t = i / float(steps)
                dot((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))

        def arc(a0, a1, rad, x=cx, y=cy):
            steps = max(8, int(abs(a1 - a0) / 2))
            for i in range(steps + 1):
                a = math.radians(a0 + (a1 - a0) * i / float(steps))
                dot((x + rad * math.cos(a), y - rad * math.sin(a)))

        if name == "power":
            arc(125, 415, r)                                   # open at the top
            seg((cx, cy - r * 1.12), (cx, cy - r * 0.2))
        elif name == "restart":
            arc(50, 330, r)
            a = math.radians(50)
            tip = (cx + r * math.cos(a), cy - r * math.sin(a))
            d = (math.sin(a), math.cos(a))          # the way the arrow points (clockwise)
            for turn in (35, -35):
                t_ = math.radians(turn)
                back = (-d[0] * math.cos(t_) + d[1] * math.sin(t_), -d[0] * -math.sin(t_) - d[1] * math.cos(t_))
                seg(tip, (tip[0] + back[0] * r * 0.6, tip[1] + back[1] * r * 0.6))
        elif name == "sleep":
            pygame.draw.circle(surf, c, (int(cx), int(cy)), int(r * 1.05))
            pygame.draw.circle(surf, (0, 0, 0, 0), (int(cx + r * 0.5), int(cy - r * 0.45)), int(r * 0.9))
        elif name == "logout":
            x0, x1 = cx - r * 1.0, cx + r * 0.05
            seg((x1, cy - r * 1.0), (x0, cy - r * 1.0))
            seg((x0, cy - r * 1.0), (x0, cy + r * 1.0))
            seg((x0, cy + r * 1.0), (x1, cy + r * 1.0))
            seg((cx - r * 0.35, cy), (cx + r * 1.1, cy))
            seg((cx + r * 1.1, cy), (cx + r * 0.65, cy - r * 0.45))
            seg((cx + r * 1.1, cy), (cx + r * 0.65, cy + r * 0.45))
        elif name == "contrast":
            arc(0, 360, r)
            pts = [(cx, cy - r)] + [(cx - r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a)))
                                    for a in range(0, 181, 6)]
            pygame.draw.polygon(surf, c, pts)
        elif name == "chart":
            bw = r * 0.42
            for i, hh in enumerate((0.9, 1.7, 1.25)):
                x = cx - r * 0.95 + i * r * 0.72
                pygame.draw.rect(surf, c, (int(x), int(cy + r - r * hh), int(bw), int(r * hh)),
                                 border_radius=int(bw / 3))
        img = pygame.transform.smoothscale(surf, (s, s))
        _sym[key] = img
    surface.blit(img, img.get_rect(center=rect.center))


# ---------------------------------------------------------------- wallpaper
BACKGROUNDS = os.path.join(HERE, "backgrounds")          # IFelxOS's own wallpapers
SYSTEM_BACKGROUNDS = "/dex/IFelxUi/backgrounds"          # the ones IFelxUi installs
DEFAULT_WALLPAPER = "background.png"
_wall = {}
_wall_lum = {}


def wallpaper_choices():
    """[(name, path)]: the IFelxOS wallpapers, the default one first."""
    out, seen = [], set()
    for folder in (BACKGROUNDS, SYSTEM_BACKGROUNDS):
        try:
            names = sorted(n for n in os.listdir(folder) if n.lower().endswith((".png", ".jpg", ".jpeg")))
        except OSError:
            continue
        for n in names:
            if n not in seen:
                seen.add(n)
                out.append((n, os.path.join(folder, n)))
    out.sort(key=lambda x: (x[0] != DEFAULT_WALLPAPER, x[0]))
    return out


def wallpaper_path(name):
    """The file for a wallpaper setting: a path, or a name of an IFelxOS one."""
    name = name or DEFAULT_WALLPAPER
    if os.path.isabs(name) and os.path.isfile(name):
        return name
    for folder in (BACKGROUNDS, SYSTEM_BACKGROUNDS):
        p = os.path.join(folder, os.path.basename(name))
        if os.path.isfile(p):
            return p
    return os.path.join(BACKGROUNDS, DEFAULT_WALLPAPER)


def _load_picture(path):
    try:
        img = pygame.image.load(path)
        return img.convert() if pygame.display.get_surface() else img
    except (pygame.error, FileNotFoundError, OSError):
        return None


def wallpaper(size, name=None):
    """The wallpaper scaled to cover the screen (cropped, never stretched)."""
    path = wallpaper_path(name)
    key = (path, tuple(size))
    if key in _wall:
        return _wall[key]
    w, h = size
    surf = pygame.Surface((w, h))
    surf.fill(th()["bg"])
    img = _load_picture(path)
    if img is not None:
        iw, ih = img.get_size()
        kk = max(w / float(iw), h / float(ih))
        sw, sh = max(1, int(round(iw * kk))), max(1, int(round(ih * kk)))
        big = pygame.transform.smoothscale(img, (sw, sh))
        surf.blit(big, ((w - sw) // 2, (h - sh) // 2))
    _wall.clear()
    _wall[key] = surf
    return surf


def thumbnail(path, size):
    key = ("thumb", path, tuple(size))
    if key not in _cache:
        img = _load_picture(path)
        if img is None:
            _cache[key] = None
        else:
            iw, ih = img.get_size()
            kk = max(size[0] / float(iw), size[1] / float(ih))
            big = pygame.transform.smoothscale(img, (max(1, int(iw * kk)), max(1, int(ih * kk))))
            r = pygame.Rect(0, 0, *size)
            r.center = big.get_rect().center
            _cache[key] = big.subsurface(r.clip(big.get_rect())).copy()
    return _cache[key]


def wall_is_dark(name=None):
    """Whether the wallpaper is dark, so the home screen writes on it in
    white (or in black on a light picture), whatever the theme."""
    path = wallpaper_path(name)
    if path not in _wall_lum:
        img = _load_picture(path)
        if img is None:
            c = th()["bg"]
            lum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
        else:
            small = pygame.transform.smoothscale(img, (16, 9))
            px_ = [small.get_at((x, y)) for x in range(16) for y in range(9)]
            lum = sum(0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2] for p in px_) / len(px_)
        _wall_lum[path] = lum
    return _wall_lum[path] < 150


def wall_colors(name=None):
    """(text, muted text) for drawing straight on the wallpaper."""
    if wall_is_dark(name):
        return (255, 255, 255), (196, 198, 206)
    return (17, 17, 17), (70, 72, 80)


# ---------------------------------------------------------------- layers
class Layer:
    """A screen part that slides over the home screen (panel,
    recents, folder). k goes 0 (hidden) .. 1 (open); its target says the
    state at once, the value is what is drawn."""

    DURATION = 0.24

    def __init__(self, shell):
        self.shell = shell
        self.k = anim(0.0, duration=self.DURATION)
        self.rect = pygame.Rect(0, 0, 0, 0)

    @property
    def is_open(self):
        return self.k.target > 0

    @property
    def shown(self):
        return self.is_open or self.k.value > 0.002

    def open(self):
        self.k.to(1)
        self.shell.layers_changed()

    def close(self):
        if self.k.target != 0:
            self.k.to(0)
            self.shell.layers_changed()

    def layout(self, rect):
        self.rect = pygame.Rect(rect)

    def handle_event(self, event):
        return True

    def update(self, dt):
        pass

    def draw(self, surface):
        pass


# ---------------------------------------------------------------- input
class Drag:
    """Remembers where a press started, and whether it became a drag."""

    THRESHOLD = 10

    def __init__(self):
        self.start = None
        self.pos = None
        self.moved = False
        self.data = None

    @property
    def active(self):
        return self.start is not None

    def begin(self, pos, data=None):
        self.start = self.pos = tuple(pos)
        self.moved = False
        self.data = data

    def move(self, pos):
        if self.start is None:
            return
        self.pos = tuple(pos)
        if abs(self.dx) > self.THRESHOLD or abs(self.dy) > self.THRESHOLD:
            self.moved = True

    def end(self):
        self.start = None

    @property
    def dx(self):
        return (self.pos[0] - self.start[0]) if self.start else 0

    @property
    def dy(self):
        return (self.pos[1] - self.start[1]) if self.start else 0


class AppGrid:
    """A scrolling grid of app tiles (desktop, folders). Not an ODE widget:
    the screens that own it pass it events and positions."""

    def __init__(self, max_cols=8):
        self.apps = []
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.max_cols = max_cols
        self.scroll = 0.0
        self._smooth = anim(0.0, duration=0.18)
        self.hover = -1
        self.pressed = -1

    def set_apps(self, apps):
        self.apps = list(apps)
        self.scroll_to(0, smooth=False)
        self.hover = self.pressed = -1

    # -- geometry ----------------------------------------------------------
    def metrics(self):
        icon = px(60)
        tile_w = max(px(104), icon + px(24))
        tile_h = icon + px(46)
        cols = max(1, min(self.max_cols, self.rect.w // max(1, tile_w)))
        return icon, tile_w, tile_h, cols

    def content_h(self):
        _icon, _tw, th_, cols = self.metrics()
        rows = (len(self.apps) + cols - 1) // cols
        return rows * th_

    def max_scroll(self):
        return max(0, self.content_h() - self.rect.h)

    def scroll_to(self, y, smooth=True):
        self.scroll = max(0.0, min(float(self.max_scroll()), float(y)))
        if smooth:
            self._smooth.to(self.scroll)
        else:
            self._smooth.set(self.scroll)

    def tile_rect(self, i, shown=False):
        icon, tw, th_, cols = self.metrics()
        x0 = self.rect.x + (self.rect.w - cols * tw) // 2
        off = self._smooth.value if shown else self.scroll
        return pygame.Rect(x0 + (i % cols) * tw, self.rect.y + (i // cols) * th_ - int(off), tw, th_)

    def icon_rect(self, i, shown=False):
        icon = self.metrics()[0]
        t = self.tile_rect(i, shown)
        return pygame.Rect(t.centerx - icon // 2, t.y + px(8), icon, icon)

    def index_at(self, pos):
        if not self.rect.collidepoint(pos):
            return -1
        for i in range(len(self.apps)):
            if self.tile_rect(i).collidepoint(pos):
                return i
        return -1

    # -- drawing -----------------------------------------------------------
    def draw_icon(self, surface, item, rect, hover):
        draw_app_icon(surface, item, rect)

    def draw(self, surface, dy=0, empty_text="No apps", name_color=None, on_picture=False):
        t = th()
        clip = self.rect.move(0, dy)
        old = surface.get_clip()
        surface.set_clip(clip.clip(old) if old else clip)
        color = name_color or t["text"]
        if not self.apps and empty_text:
            text(surface, empty_text, t["font_size"], t["text_muted"], (clip.centerx, clip.y + px(40)), "midtop")
        fs = t["small_font_size"]
        for i, app in enumerate(self.apps):
            tr = self.tile_rect(i, shown=True).move(0, dy)
            if tr.bottom < clip.y or tr.y > clip.bottom:
                continue
            ir = self.icon_rect(i, shown=True).move(0, dy)
            if i == self.hover:
                box(surface, color, tr.inflate(-px(6), -px(2)), px(18), alpha=18 if not on_picture else 34)
            if i == self.pressed:
                ir = ir.inflate(-4, -4)
            self.draw_icon(surface, app, ir, i == self.hover)
            name = ellipsize(app.name, fs, tr.w - px(10))
            if on_picture:
                text_on_picture(surface, name, fs, color, (tr.centerx, ir.bottom + px(8)), "midtop")
            else:
                text(surface, name, fs, color, (tr.centerx, ir.bottom + px(8)), "midtop")
        surface.set_clip(old)
        # scroll bar
        total = self.content_h()
        if total > self.rect.h > 0:
            vh = self.rect.h
            h = max(30, vh * vh // total)
            y = self.rect.y + dy + int((vh - h) * self._smooth.value / max(1, total - vh))
            box(surface, t["text"], (self.rect.right - 5, y, 4, h), 2, alpha=70)
