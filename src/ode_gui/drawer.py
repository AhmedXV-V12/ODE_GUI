"""The app drawer: every installed app in a scrolling grid, with search.

Open it by swiping up on the home screen, the mouse wheel, the Up key,
F2 or the Super key, or by just typing on the home screen (the typed
text becomes the search). Drag it down from the top of the list, or
press Escape, to close it."""
import pygame

from ODE import ODE, icons

from . import ui


class DrawerLayer(ui.Layer):

    def __init__(self, shell):
        super().__init__(shell)
        self.grid = ui.AppGrid(max_cols=10)
        self.query = ""
        self.drag = ui.Drag()
        self._scroll0 = 0.0
        self._closing = False
        self._pulling = False

    # -- opening -------------------------------------------------------------
    def open(self, query=""):
        if not self.is_open:
            self.shell.refresh_apps()
        self.query = query or ""
        self.refilter()
        self._closing = self._pulling = False
        super().open()

    def start_pull(self, start, pos):
        """A swipe up began on the home screen: follow the finger."""
        self.shell.refresh_apps()
        self.query = ""
        self.refilter()
        self.drag.begin(start)
        self.drag.move(pos)
        self._pulling = True
        self._follow()

    def _travel(self):
        return max(1, int(self.rect.h * 0.6))

    def _follow(self):
        if self._pulling:
            p = max(0.0, min(1.0, -self.drag.dy / float(self._travel())))
        else:
            p = max(0.0, min(1.0, 1 - self.drag.dy / float(self._travel())))
        self.k.set(max(0.001, p))
        self.shell.layers_changed()

    def refilter(self):
        self.grid.set_apps(self.shell.registry.search(self.query))

    def results(self):
        return self.grid.apps

    # -- geometry ------------------------------------------------------------
    def content_rect(self):
        top = self.shell.status_h
        w = min(self.rect.w - ui.px(32), ui.px(1120))
        return pygame.Rect((self.rect.w - w) // 2, top, w, self.rect.h - top - self.shell.nav_h)

    def search_rect(self):
        c = self.content_rect()
        return pygame.Rect(c.x + ui.px(8), c.y + ui.px(26), c.w - ui.px(16) - ui.px(62), ui.px(52))

    def gear_rect(self):
        s = self.search_rect()
        return pygame.Rect(s.right + ui.px(10), s.y, s.h, s.h)

    def layout(self, rect):
        super().layout(rect)
        c = self.content_rect()
        top = self.search_rect().bottom + ui.px(52)
        self.grid.rect = pygame.Rect(c.x, top, c.w, c.bottom - top - ui.px(6))

    def offset(self):
        return int((1 - self.k.value) * self.rect.h)

    # -- events --------------------------------------------------------------
    def handle_event(self, e):
        sh = self.shell
        if e.type == pygame.TEXTINPUT:
            self.query += e.text
            self.refilter()
            return True
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                if self.query:
                    self.query = ""
                    self.refilter()
                else:
                    self.close()
            elif e.key == pygame.K_BACKSPACE:
                if e.mod & pygame.KMOD_CTRL:
                    self.query = ""
                else:
                    self.query = self.query[:-1]
                self.refilter()
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if self.grid.apps:
                    sh.open_app(self.grid.apps[max(0, self.grid.hover)])
            elif e.key == pygame.K_DOWN:
                self.grid.scroll_to(self.grid.scroll + ui.px(80))
            elif e.key == pygame.K_UP:
                self.grid.scroll_to(self.grid.scroll - ui.px(80))
            elif e.key == pygame.K_v and e.mod & pygame.KMOD_CTRL:
                from ODE import clipboard_get
                self.query += (clipboard_get() or "").split("\n")[0]
                self.refilter()
            return True
        if e.type == pygame.MOUSEWHEEL:
            self.grid.scroll_to(self.grid.scroll - e.y * ui.px(90))
            return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.gear_rect().collidepoint(e.pos):
                sh.open_settings()
                return True
            i = self.grid.index_at(e.pos)       # -1 on the search box: it can still be dragged down
            self.drag.begin(e.pos, i)
            self._scroll0 = self.grid.scroll
            self._closing = False
            self.grid.pressed = i
            return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 3:
            i = self.grid.index_at(e.pos)
            if i >= 0:
                self.context(self.grid.apps[i], e.pos)
            return True
        if e.type == pygame.MOUSEMOTION:
            self.grid.hover = self.grid.index_at(e.pos) if not self.drag.active else -1
            if self.drag.active:
                self.drag.move(e.pos)
                if self._pulling:
                    self._follow()
                elif self.drag.moved:
                    self.grid.pressed = -1
                    vertical = abs(self.drag.dy) > abs(self.drag.dx)
                    if not self._closing and vertical and self.drag.dy > 0 and self._scroll0 <= 0:
                        self._closing = True
                    if self._closing:
                        self._follow()
                    else:
                        self.grid.scroll_to(self._scroll0 - self.drag.dy, smooth=False)
            return True
        if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            if not self.drag.active:
                return True
            i, moved = self.drag.data, self.drag.moved
            dy = self.drag.dy
            self.drag.end()
            self.grid.pressed = -1
            if self._pulling:
                self._pulling = False
                if -dy > self._travel() * 0.25:
                    self.k.to(1)
                else:
                    self.k.to(0)
                self.shell.layers_changed()
                return True
            if self._closing:
                self._closing = False
                if dy > self._travel() * 0.25:
                    self.k.to(0)
                else:
                    self.k.to(1)
                self.shell.layers_changed()
                return True
            if not moved and i is not None and i >= 0 and self.grid.index_at(e.pos) == i:
                sh.open_app(self.grid.apps[i])
            return True
        return True

    def context(self, app, pos):
        sh = self.shell
        items = [("Open", lambda: sh.open_app(app)),
                 ("Unpin from dock" if sh.is_pinned(app.id) else "Pin to dock", lambda: sh.toggle_pin(app.id))]
        folders = sh.cfg.get("folders", [])
        if folders:
            items.append(None)
            for j, f in enumerate(folders):
                inside = app.id in f.get("apps", [])
                items.append((("Remove from " if inside else "Add to ") + f.get("name", "Folder"),
                              (lambda j=j: sh.toggle_in_folder(app.id, j))))
        ODE().overlays.context_menu(items, pos)

    # -- drawing -------------------------------------------------------------
    def draw(self, surface):
        kk = self.k.value
        if kk <= 0.002:
            return
        t = ui.th()
        ui.dim(surface, kk * 0.6)
        off = self.offset()
        sheet = pygame.Rect(0, off, self.rect.w, self.rect.h)
        ui.box(surface, t["bg"], sheet, ui.px(30), alpha=246)
        # grab handle
        hb = pygame.Rect(0, 0, ui.px(46), 5)
        hb.midtop = (self.rect.centerx, off + self.shell.status_h + ui.px(8))
        ui.box(surface, t["text_muted"], hb, 3, alpha=160)
        # search box
        s = self.search_rect().move(0, off)
        ui.box(surface, t["surface"], s, s.h // 2)
        pygame.draw.rect(surface, t["accent"] if self.query else t["border"], s, 1, border_radius=s.h // 2)
        ic = pygame.Rect(s.x + ui.px(16), s.centery - ui.px(11), ui.px(22), ui.px(22))
        icons.draw(surface, "search", ic, t["text_muted"])
        fs = t["font_size"]
        if self.query:
            shown = self.query
            while shown and ui.text_w(shown, fs) > s.w - ui.px(80):
                shown = shown[1:]
            tr = ui.text(surface, shown, fs, t["text"], (ic.right + ui.px(12), s.centery), "midleft")
            if int(pygame.time.get_ticks() / 500) % 2 == 0:
                pygame.draw.line(surface, t["text"], (tr.right + 2, s.centery - fs // 2),
                                 (tr.right + 2, s.centery + fs // 2), 2)
        else:
            ui.text(surface, "Search apps", fs, t["text_muted"], (ic.right + ui.px(12), s.centery), "midleft")
        g = self.gear_rect().move(0, off)
        ui.box(surface, t["surface"], g, g.h // 2)
        pygame.draw.rect(surface, t["border"], g, 1, border_radius=g.h // 2)
        icons.draw(surface, "settings", g.inflate(-ui.px(24), -ui.px(24)), t["text"])
        # header
        n = len(self.grid.apps)
        head = ("All apps · %d" % n) if not self.query else ("%d found" % n)
        ui.text(surface, head, t["small_font_size"], t["text_muted"],
                (self.grid.rect.x + ui.px(8), self.grid.rect.y - ui.px(34) + off))
        self.grid.draw(surface, dy=off, empty_text="No app matches “%s”" % self.query)
