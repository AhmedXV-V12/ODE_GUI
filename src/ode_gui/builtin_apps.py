"""The shell's own small apps. Each factory takes the shell and returns
the window content, or (content, cleanup) when something must run when
the window closes."""
import os
import subprocess
import sys
import time

from ODE import (button, column, grid, image, label, row, scroll_list, spacer, text_area,
                 toast)

from . import __version__, ODE_TAG, ui


# ---------------------------------------------------------------- Files
def files_app(shell, start=None):
    state = {"path": os.path.abspath(start or os.path.expanduser("~"))}
    path_label = label("", size=18, weight=1)
    listing = scroll_list([], row_height=40, weight=1)

    def go(path):
        path = os.path.abspath(path)
        try:
            names = os.listdir(path)
        except OSError:
            toast("Can't open " + path, "danger")
            return
        names = [n for n in names if not n.startswith(".")]
        folders = sorted((n for n in names if os.path.isdir(os.path.join(path, n))), key=str.casefold)
        files = sorted((n for n in names if not os.path.isdir(os.path.join(path, n))), key=str.casefold)
        state["path"] = path
        path_label.text = path
        listing.set_items([("folder", n, os.path.join(path, n)) for n in folders] +
                          [("file", n, os.path.join(path, n)) for n in files])

    def up():
        parent = os.path.dirname(state["path"].rstrip("\\/")) or state["path"]
        if parent and parent != state["path"]:
            go(parent)

    def activate(_i, item):
        kind, _name, full = item
        if kind == "folder":
            go(full)
        else:
            open_with_system(full)

    listing.on_activate = activate
    top = row([button("", icon="up", on_click=up, tooltip="Parent folder", min_size=(44, 40)),
               button("", icon="home", on_click=lambda: go(os.path.expanduser("~")),
                      tooltip="Home folder", min_size=(44, 40)),
               path_label], spacing=8, align="center")
    go(state["path"])
    return column([top, listing], spacing=12)


def open_with_system(path):
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)              # noqa: S606 (the user picked this file)
        else:
            subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
    except (OSError, AttributeError):
        toast("No program to open this file", "warning")


# ---------------------------------------------------------------- Notes
def notes_app(shell):
    path = shell.cfg.sub("notes.txt")
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
    except OSError:
        text = ""
    state = {"dirty": False, "saved": time.monotonic()}
    area = text_area(text, weight=1)

    def save():
        if not state["dirty"]:
            return
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(area.text)
            state["dirty"] = False
            state["saved"] = time.monotonic()
        except OSError:
            toast("Could not save the note", "danger")

    def changed(_text=None):
        state["dirty"] = True
        if time.monotonic() - state["saved"] > 2.0:
            save()

    area.on_change = changed
    hint = label("Saved on its own in " + ui.short_path(path), size=16, color=ui.th()["text_muted"])
    return column([area, hint], spacing=8), save


# ---------------------------------------------------------------- Calculator
class _Calc:
    OPS = {"+": "+", "−": "-", "×": "*", "÷": "/"}

    def __init__(self):
        self.expr = ""
        self.display = label("0", size=40, bold=True, align="right")
        self.history = label(" ", size=18, align="right", color=ui.th()["text_muted"])

    def press(self, key):
        if key == "C":
            self.expr = ""
        elif key == "Del":
            self.expr = self.expr[:-1]
        elif key == "=":
            if self.expr:
                res = evaluate(self.expr)
                self.history.text = self.expr + " ="
                self.expr = res if res != "Error" else ""
                self.display.text = res
                return
        elif key == "±":
            self.expr = self.expr[1:] if self.expr.startswith("−") else "−" + self.expr
        else:
            if key in self.OPS and (not self.expr or self.expr[-1] in self.OPS):
                if key == "−" and not self.expr:
                    self.expr = key
                elif self.expr:
                    self.expr = self.expr[:-1] + key
                return self._show()
            self.expr += key
        self._show()

    def _show(self):
        self.display.text = self.expr or "0"


def _tokens(expr):
    out, num = [], ""
    for ch in expr:
        if ch.isdigit() or ch == ".":
            num += ch
            continue
        if num:
            out.append(num)
            num = ""
        if ch in _Calc.OPS:
            out.append(_Calc.OPS[ch])
        elif ch in "+-*/%()":
            out.append(ch)
        elif not ch.isspace():
            raise ValueError(ch)
    if num:
        out.append(num)
    return out


def evaluate(expr):
    """Work out a calculator line (no eval). Returns the result as text."""
    try:
        toks = _tokens(expr)
        pos = [0]

        def peek():
            return toks[pos[0]] if pos[0] < len(toks) else None

        def take():
            pos[0] += 1
            return toks[pos[0] - 1]

        def factor():
            t = peek()
            if t == "-":
                take()
                return -factor()
            if t == "(":
                take()
                v = expression()
                if peek() == ")":
                    take()
                return v
            if t is None or t in "+-*/%)":
                raise ValueError("number expected")
            v = float(take())
            if peek() == "%":
                take()
                v /= 100.0
            return v

        def term():
            v = factor()
            while peek() in ("*", "/"):
                op = take()
                r = factor()
                v = v * r if op == "*" else v / r
            return v

        def expression():
            v = term()
            while peek() in ("+", "-"):
                op = take()
                r = term()
                v = v + r if op == "+" else v - r
            return v

        v = expression()
        if pos[0] != len(toks):
            raise ValueError("left over")
    except (ValueError, ZeroDivisionError, IndexError):
        return "Error"
    if v == int(v) and abs(v) < 1e15:
        return str(int(v)).replace("-", "−")
    return ("%.10g" % v).replace("-", "−")


def calculator_app(shell):
    c = _Calc()
    keys = ["C", "Del", "%", "÷",
            "7", "8", "9", "×",
            "4", "5", "6", "−",
            "1", "2", "3", "+",
            "±", "0", ".", "="]
    buttons = []
    for kk in keys:
        kind = "primary" if kk == "=" else ("flat" if kk[0].isdigit() or kk == "." else "normal")
        buttons.append(button(kk, on_click=(lambda kk=kk: c.press(kk)), kind=kind, font_size=24))
    pad = grid(buttons, cols=4, spacing=8, weight=1)
    ui_ = column([c.history, c.display, pad], spacing=8)
    ui_.calc = c            # tests reach the state through here
    return ui_


# ---------------------------------------------------------------- About
def about_app(shell):
    t = ui.th()
    mark = ui.logo(96)
    items = []
    if mark is not None:
        items.append(image(mark, fit="contain", min_size=(96, 96)))
    items += [
        label("ODE_GUI " + __version__, size=30, bold=True, align="center"),
        label("A light, Android-style shell built on ODE 2.0", align="center", color=t["text_muted"]),
        spacer(size=8, weight=0),
        label("ODE library: %s (github.com/AhmedXV-V12/ODE)" % ODE_TAG, size=18, align="center"),
        label("License: AGPL-3.0", size=18, align="center"),
        label("IFelx", size=18, align="center", color=t["text_muted"]),
        spacer(),
    ]
    return column(items, spacing=8)


def _settings(shell):
    from .settings import settings_app
    return settings_app(shell)


BUILTINS = {
    "settings": _settings,
    "files": files_app,
    "notes": notes_app,
    "calculator": calculator_app,
    "about": about_app,
}
