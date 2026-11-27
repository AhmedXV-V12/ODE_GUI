"""The home screen (clock, date, usage widget, folders, the dock of pinned
apps), the status bar on top, the navigation bar at the bottom, and the
folder view."""
import time

import pygame

from ODE import ODE, confirm, dialog, text_field

from . import ui


def clock_text(h24=True, when=None):
    t = time.localtime(when)
    if h24:
        return time.strftime("%H:%M", t)
    s = time.strftime("%I:%M", t).lstrip("0")
    return s + (" AM" if t.tm_hour < 12 else " PM")


def date_text(when=None):
    t = time.localtime(when)
    return time.strftime("%A, %d %B", t).replace(" 0", " ")


class _ask_dialog(dialog):
    """A dialog with one text field; Enter in the field presses OK."""

    def on_event(self, event):
        r = super().on_event(event)
        if r == "submit":
            self.close(self.buttons[0].text)
        return r


def ask_text(title, initial, on_ok, ok="OK"):
    tf = text_field("Name", value=initial, max_len=40)
    d = _ask_dialog(title, "", (ok, "Cancel"), content=tf, width=460,
                    on_result=lambda b: on_ok(tf.value.strip()) if b == ok and tf.value.strip() else None)
    d.open()
    ODE().focus.set(tf)
    d.field = tf
    return d


class Home:
    """Everything on the home screen itself. The shell passes it the
    events no layer takes."""

    def __init__(self, shell):
        self.shell = shell
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.drag = ui.Drag()
        self.hover = None
        self.pressed = None
        self.nav_hover = None

    @property
    def cfg(self):
        return self.shell.cfg

    def layout(self, rect):
        self.rect = pygame.Rect(rect)

    def on_wall(self):
        """(text, muted) colours for drawing straight on the wallpaper."""
        return ui.wall_colors(self.cfg.get("wallpaper"))

    # -- geometry --------------------------------------------------------------
    def clock_size(self):
        return int(max(54, min(128, self.rect.h * 0.12)) * min(1.25, max(0.85, ui.k())))

    def clock_pos(self):
        return (self.rect.centerx, self.shell.status_h + int(self.rect.h * 0.07))

    def date_y(self):
        return self.clock_pos()[1] + int(self.clock_size() * 1.02) + ui.px(12)

    # The wallpapers carry the IFelx mark in the middle, so the home items
    # sit low, above the dock (bottom up: dock, folders, usage widget).
    def folder_size(self):
        icon = ui.px(64)
        return max(ui.px(112), icon + ui.px(30)), icon + ui.px(44)

    def folder_cols(self):
        n = len(self.cfg.get("folders", []))
        return max(1, min(n or 1, (self.rect.w - 40) // self.folder_size()[0]))

    def folders_top(self):
        n = len(self.cfg.get("folders", []))
        rows = (n + self.folder_cols() - 1) // self.folder_cols()
        return self.dock_rect().y - ui.px(40) - rows * self.folder_size()[1]

    def usage_rect(self):
        if not self.cfg.get("usage_widget"):
            return None
        w = min(ui.px(600), self.rect.w - 40)
        r = pygame.Rect(0, 0, w, ui.px(100))
        r.midbottom = (self.rect.centerx, self.folders_top() - ui.px(18))
        r.y = max(r.y, self.date_y() + ui.px(40))
        return r

    def folder_rects(self):
        folders = self.cfg.get("folders", [])
        tw, th_ = self.folder_size()
        cols = self.folder_cols()
        top = self.folders_top()
        out = []
        for i in range(len(folders)):
            n_row = min(cols, len(folders) - (i // cols) * cols)
            x0 = self.rect.centerx - (n_row * tw) // 2
            out.append(pygame.Rect(x0 + (i % cols) * tw, top + (i // cols) * th_, tw, th_))
        return out

    def folder_icon_rect(self, i):
        t = self.folder_rects()[i]
        icon = ui.px(64)
        return pygame.Rect(t.centerx - icon // 2, t.y + ui.px(6), icon, icon)

    def pinned(self):
        out = []
        for app_id in self.cfg.get("pinned", []):
            a = self.shell.registry.get(app_id)
            if a is not None:
                out.append(a)
        return out

    def dock_rect(self):
        n = max(1, len(self.pinned()))
        slot = ui.px(84)
        n = min(n, max(1, (self.rect.w - ui.px(60)) // slot))
        w = n * slot + ui.px(24)
        h = ui.px(56) + ui.px(28)
        r = pygame.Rect(0, 0, w, h)
        r.midbottom = (self.rect.centerx, self.rect.bottom - self.shell.nav_h - ui.px(14))
        return r

    def dock_rects(self):
        d = self.dock_rect()
        slot, icon = ui.px(84), ui.px(56)
        apps = self.pinned()[:max(1, (d.w - ui.px(24)) // slot)]
        out = []
        for i, a in enumerate(apps):
            r = pygame.Rect(d.x + ui.px(12) + i * slot + (slot - icon) // 2, d.centery - icon // 2, icon, icon)
            out.append((a, r))
        return out

    def item_at(self, pos):
        for a, r in self.dock_rects():
            if r.inflate(ui.px(14), ui.px(14)).collidepoint(pos):
                return ("dock", a.id)
        for i, r in enumerate(self.folder_rects()):
            if r.collidepoint(pos):
                return ("folder", i)
        return None

    # status bar and nav bar
    def status_rect(self):
        return pygame.Rect(0, 0, self.rect.w, self.shell.status_h)

    def nav_rect(self):
        return pygame.Rect(0, self.rect.bottom - self.shell.nav_h, self.rect.w, self.shell.nav_h)

    def nav_buttons(self):
        n = self.nav_rect()
        gap = ui.px(120)
        w = ui.px(96)
        out = []
        for i, name in enumerate(("back", "home", "recents")):
            r = pygame.Rect(0, n.y, w, n.h)
            r.centerx = n.centerx + (i - 1) * gap
            out.append((name, r))
        return out

    def nav_at(self, pos):
        for name, r in self.nav_buttons():
            if r.collidepoint(pos):
                return name
        return None

    # -- events ----------------------------------------------------------------
    def handle_event(self, e):
        sh = self.shell
        if e.type == pygame.MOUSEMOTION:
            self.hover = self.item_at(e.pos)
            self.nav_hover = self.nav_at(e.pos)
            if self.drag.active:
                self.drag.move(e.pos)
                kind = self.drag.data[0] if self.drag.data else None
                if self.drag.moved and self.drag.dy < -ui.px(12) and abs(self.drag.dy) > abs(self.drag.dx):
                    start = self.drag.start
                    self.drag.end()
                    self.pressed = None
                    if kind == "nav":
                        sh.recents.open()
                    else:
                        sh.drawer.start_pull(start, e.pos)
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.status_rect().collidepoint(e.pos):
                sh.panel.start_pull(e.pos)
                return
            if self.nav_rect().collidepoint(e.pos):
                self.drag.begin(e.pos, ("nav", self.nav_at(e.pos)))
                return
            item = self.item_at(e.pos)
            self.drag.begin(e.pos, item)
            self.pressed = item
            return
        if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            if not self.drag.active:
                return
            data, moved = self.drag.data, self.drag.moved
            self.drag.end()
            self.pressed = None
            if moved or data is None:
                return
            if data[0] == "nav":
                if data[1] and self.nav_at(e.pos) == data[1]:
                    sh.nav(data[1])
            elif self.item_at(e.pos) == data:
                self.activate(data)
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 3:
            self.context(e.pos)
            return
        if e.type == pygame.MOUSEWHEEL:
            pos = ODE().overlays.mouse_pos
            if self.status_rect().collidepoint(pos) and e.y < 0:
                sh.panel.open(1)
            elif self.nav_rect().collidepoint(pos) and e.y > 0:
                sh.recents.open()
            elif e.y < 0:
                sh.drawer.open()
            return
        if e.type == pygame.TEXTINPUT and e.text.strip():
            sh.drawer.open(query=e.text)
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_UP:
            sh.drawer.open()

    def activate(self, item):
        kind, v = item
        if kind == "dock":
            app = self.shell.registry.get(v)
            if app is not None:
                self.shell.open_app(app)
        elif kind == "folder":
            self.shell.folder.open_folder(v)

    def context(self, pos):
        sh = self.shell
        item = self.item_at(pos)
        ov = ODE().overlays
        if item and item[0] == "dock":
            ov.context_menu([("Open", lambda: self.activate(item)),
                             ("Unpin from dock", lambda: sh.unpin(item[1]))], pos)
        elif item and item[0] == "folder":
            i = item[1]
            ov.context_menu([("Open", lambda: self.activate(item)),
                             ("Rename…", lambda: self.rename_folder(i)),
                             None,
                             ("Delete folder", lambda: self.delete_folder(i))], pos)
        else:
            ov.context_menu([("New folder…", self.new_folder),
                             ("All apps", sh.drawer.open),
                             ("Settings", sh.open_settings)], pos)

    def new_folder(self):
        def ok(name):
            self.cfg["folders"].append({"name": name, "apps": []})
            self.cfg.save()
        return ask_text("New folder", "Folder", ok, ok="Create")

    def rename_folder(self, i):
        folders = self.cfg["folders"]

        def ok(name):
            if 0 <= i < len(folders):
                folders[i]["name"] = name
                self.cfg.save()
        return ask_text("Rename folder", folders[i]["name"], ok, ok="Rename")

    def delete_folder(self, i):
        folders = self.cfg["folders"]
        name = folders[i]["name"]

        def done(yes):
            if yes and 0 <= i < len(folders) and folders[i]["name"] == name:
                del folders[i]
                self.cfg.save()
        return confirm("Delete folder?", "The folder \"%s\" is removed. Its apps stay installed." % name,
                       on_result=done, yes="Delete", no="Cancel", danger=True)

    # -- drawing ---------------------------------------------------------------
    def draw(self, surface):
        t = ui.th()
        cx, cy = self.clock_pos()
        fg, muted = self.on_wall()
        ui.text_on_picture(surface, clock_text(self.cfg.get("clock_24h", True)), self.clock_size(), fg,
                           (cx, cy), "midtop", bold=True)
        ui.text_on_picture(surface, date_text(), t["font_size"] + 2, muted, (cx, self.date_y()), "midtop")
        u = self.usage_rect()
        if u is not None:
            self.draw_usage(surface, u)
        self.draw_folders(surface)
        self.draw_dock(surface)

    def draw_usage(self, surface, r):
        t = ui.th()
        ui.box(surface, t["surface"], r, ui.px(24), alpha=215)
        info = self.shell.usage or {}
        bat = info.get("battery")
        cols = [("CPU", info.get("cpu"), None),
                ("RAM", info.get("mem"), _gb(info.get("mem_used"), info.get("mem_total"))),
                ("Battery", bat[0] if bat else None, ("charging" if bat and bat[1] else None) if bat else "not found")]
        w = (r.w - ui.px(24)) // 3
        for i, (name, val, extra) in enumerate(cols):
            x = r.x + ui.px(12) + i * w + ui.px(12)
            ui.text(surface, name, t["small_font_size"], t["text_muted"], (x, r.y + ui.px(14)))
            shown = "–" if val is None else "%d%%" % round(val)
            ui.text(surface, shown, t["font_size"] + 4, t["text"], (x, r.y + ui.px(36)), bold=True)
            if extra:
                ui.text(surface, extra, t["small_font_size"] - 2, t["text_muted"],
                        (x + w - ui.px(30), r.y + ui.px(16)), "topright")
            bar = pygame.Rect(x, r.bottom - ui.px(22), w - ui.px(30), ui.px(6))
            ui.box(surface, t["surface_alt"], bar, 3)
            if val is not None:
                fill = pygame.Rect(bar.x, bar.y, max(6, int(bar.w * val / 100.0)), bar.h)
                col = t["danger"] if val >= 90 and name != "Battery" else t["accent"]
                if name == "Battery" and val <= 15:
                    col = t["danger"]
                ui.box(surface, col, fill, 3)

    def draw_folders(self, surface):
        t = ui.th()
        fg, _muted = self.on_wall()
        folders = self.cfg.get("folders", [])
        for i, tr in enumerate(self.folder_rects()):
            ir = self.folder_icon_rect(i)
            hov = self.hover == ("folder", i)
            if self.pressed == ("folder", i):
                ir = ir.inflate(-4, -4)
            ui.box(surface, fg if not hov else t["accent"], ir, int(ir.w * 0.3),
                   alpha=34 if not hov else 120)
            pygame.draw.rect(surface, t["border"], ir, 1, border_radius=int(ir.w * 0.3))
            apps = [self.shell.registry.get(a) for a in folders[i].get("apps", [])]
            apps = [a for a in apps if a is not None][:4]
            m = (ir.w - ui.px(14)) // 2
            for j, a in enumerate(apps):
                mr = pygame.Rect(ir.x + ui.px(5) + (j % 2) * (m + ui.px(4)),
                                 ir.y + ui.px(5) + (j // 2) * (m + ui.px(4)), m, m)
                ui.draw_app_icon(surface, a, mr)
            name = ui.ellipsize(folders[i].get("name", "Folder"), t["small_font_size"], tr.w - ui.px(8))
            ui.text_on_picture(surface, name, t["small_font_size"], fg, (tr.centerx, ir.bottom + ui.px(8)), "midtop")

    def draw_dock(self, surface):
        t = ui.th()
        d = self.dock_rect()
        # the hint that the drawer is one swipe away
        cx, cy, s = d.centerx, d.y - ui.px(14), ui.px(7)
        pygame.draw.lines(surface, self.on_wall()[1], False,
                          [(cx - s * 1.6, cy + s * 0.5), (cx, cy - s * 0.5), (cx + s * 1.6, cy + s * 0.5)], 2)
        ui.box(surface, t["surface"], d, d.h // 2 if d.h < ui.px(100) else ui.px(32), alpha=200)
        pygame.draw.rect(surface, t["border"], d, 1, border_radius=d.h // 2)
        for a, r in self.dock_rects():
            if self.pressed == ("dock", a.id):
                r = r.inflate(-4, -4)
            ui.draw_app_icon(surface, a, r, hover=1.0 if self.hover == ("dock", a.id) else 0.0)
            if self.shell.tasks.find(a.id) is not None:
                pygame.draw.circle(surface, self.on_wall()[0], (r.centerx, r.bottom + ui.px(7)), 3)

    def draw_status(self, surface, alpha=255):
        t = ui.th()
        fg, muted = self.on_wall()
        r = self.status_rect()
        ui.box(surface, (0, 0, 0) if ui.wall_is_dark(self.cfg.get("wallpaper")) else (255, 255, 255), r, 0, alpha=70)
        fs = t["small_font_size"]
        x = ui.px(18)
        tr = ui.text(surface, clock_text(self.cfg.get("clock_24h", True)), fs, fg,
                     (x, r.centery), "midleft", bold=True)
        n = len(self.shell.notes)
        if n:
            dot = (tr.right + ui.px(16), r.centery)
            pygame.draw.circle(surface, t["accent"] if sum(t["bg"]) > 380 else t["info"], dot, ui.px(5))
            ui.text(surface, str(n), fs - 2, muted, (dot[0] + ui.px(10), r.centery), "midleft")
        right = r.right - ui.px(18)
        mark = ui.logo(ui.px(18), fg)
        if mark is not None:
            surface.blit(mark, mark.get_rect(midright=(right, r.centery)))
            right -= ui.px(30)
        bat = self.shell.battery
        if bat:
            pct, charging = bat
            body = pygame.Rect(0, 0, ui.px(26), ui.px(13))
            body.midright = (right - 3, r.centery)
            pygame.draw.rect(surface, fg, body, 2, border_radius=3)
            pygame.draw.rect(surface, fg, (body.right, body.centery - 3, 3, 6))
            inner = body.inflate(-6, -6)
            inner.w = max(2, int(inner.w * pct / 100.0))
            pygame.draw.rect(surface, t["danger"] if pct <= 15 else fg, inner)
            label = ("%d%%" % pct) + (" +" if charging else "")
            ui.text(surface, label, fs - 2, fg, (body.x - ui.px(8), r.centery), "midright")

    def draw_nav(self, surface):
        n = self.nav_rect()
        fg, muted = self.on_wall()
        ui.box(surface, (0, 0, 0) if ui.wall_is_dark(self.cfg.get("wallpaper")) else (255, 255, 255), n, 0, alpha=90)
        for name, r in self.nav_buttons():
            col = fg if self.nav_hover == name else muted
            c = r.center
            s = ui.px(9)
            if name == "back":
                pts = [(c[0] + s * 0.8, c[1] - s), (c[0] - s * 0.8, c[1]), (c[0] + s * 0.8, c[1] + s)]
                pygame.draw.polygon(surface, col, pts, 2)
            elif name == "home":
                pygame.draw.circle(surface, col, c, s + 1, 2)
            else:
                q = pygame.Rect(0, 0, 2 * s, 2 * s)
                q.center = c
                pygame.draw.rect(surface, col, q, 2, border_radius=3)


def _gb(used, total):
    if not used or not total:
        return None
    return "%.1f / %.0f GB" % (used / 1024.0 ** 3, total / 1024.0 ** 3)


class FolderLayer(ui.Layer):
    """A folder opened from the home screen: its apps in a box."""

    DURATION = 0.18

    def __init__(self, shell):
        super().__init__(shell)
        self.index = -1
        self.grid = ui.AppGrid(max_cols=4)
        self.drag = ui.Drag()

    def folder(self):
        f = self.shell.cfg.get("folders", [])
        return f[self.index] if 0 <= self.index < len(f) else None

    def open_folder(self, i):
        self.index = i
        self.refresh()
        self.open()

    def refresh(self):
        f = self.folder()
        apps = [self.shell.registry.get(a) for a in (f or {}).get("apps", [])]
        self.grid.set_apps([a for a in apps if a is not None])

    def box_rect(self):
        area = self.shell.work_area()
        n = max(1, len(self.grid.apps))
        cols = min(4, n)
        tile_w = max(ui.px(104), ui.px(60) + ui.px(24))
        rows = (n + cols - 1) // cols
        w = min(area.w - 40, cols * tile_w + ui.px(48))
        w = max(w, min(area.w - 40, ui.px(340)))
        h = min(area.h - 40, ui.px(74) + rows * (ui.px(60) + ui.px(46)) + ui.px(24))
        r = pygame.Rect(0, 0, w, h)
        r.center = area.center
        return r

    def layout(self, rect):
        super().layout(rect)
        b = self.box_rect()
        self.grid.rect = pygame.Rect(b.x + ui.px(16), b.y + ui.px(66), b.w - ui.px(32), b.h - ui.px(80))

    def handle_event(self, e):
        self.layout(self.rect)
        sh = self.shell
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.close()
        elif e.type == pygame.MOUSEMOTION:
            self.grid.hover = self.grid.index_at(e.pos)
        elif e.type == pygame.MOUSEWHEEL:
            self.grid.scroll_to(self.grid.scroll - e.y * ui.px(80))
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if not self.box_rect().collidepoint(e.pos):
                self.close()
                return True
            self.drag.begin(e.pos, self.grid.index_at(e.pos))
            self.grid.pressed = self.drag.data
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.drag.active:
            i = self.drag.data
            self.drag.end()
            self.grid.pressed = -1
            if i is not None and i >= 0 and self.grid.index_at(e.pos) == i:
                sh.open_app(self.grid.apps[i])
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 3:
            i = self.grid.index_at(e.pos)
            if i >= 0:
                app = self.grid.apps[i]
                ODE().overlays.context_menu([
                    ("Open", lambda: sh.open_app(app)),
                    ("Unpin from dock" if sh.is_pinned(app.id) else "Pin to dock",
                     lambda: sh.toggle_pin(app.id)),
                    None,
                    ("Remove from folder", lambda: self.remove(app.id)),
                ], e.pos)
        return True

    def remove(self, app_id):
        f = self.folder()
        if f and app_id in f.get("apps", []):
            f["apps"].remove(app_id)
            self.shell.cfg.save()
            self.refresh()

    def draw(self, surface):
        kk = self.k.value
        if kk <= 0.002 or self.folder() is None:
            return
        self.layout(self.rect)
        t = ui.th()
        ui.dim(surface, kk)
        b = self.box_rect()
        s = 0.9 + 0.1 * kk
        shown = pygame.Rect(0, 0, int(b.w * s), int(b.h * s))
        shown.center = b.center
        ui.shadow(surface, shown, ui.px(28), size=18)
        ui.box(surface, t["surface"], shown, ui.px(28))
        if kk < 0.98:
            return
        ui.text(surface, self.folder().get("name", "Folder"), t["font_size"] + 4, t["text"],
                (b.centerx, b.y + ui.px(20)), "midtop", bold=True)
        self.grid.draw(surface, empty_text="Empty: add apps from the app list")
