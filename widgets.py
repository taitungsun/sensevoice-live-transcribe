"""Rounded buttons and the sound meter, drawn smoothly without extra libraries."""
import re
import tkinter as tk
import tkinter.font as tkfont

import numpy as np

FONT = "Microsoft JhengHei UI"


def icon_font(root):
    have = set(tkfont.families(root))
    return next((f for f in ("Segoe Fluent Icons", "Segoe MDL2 Assets") if f in have), None)


def wrap_text(text, font, width):
    """Line breaks for Chinese: no punctuation at the start of a line, no split English words."""
    lines, line = [], ""
    for part in re.findall(r"[A-Za-z0-9'-]+|.", text):
        if line and font.measure(line + part) > width and part not in "，。、；：？！」）":
            # Take the last character along when the next one would leave punctuation alone.
            lines.append(line.rstrip())
            line = part.lstrip()
        else:
            line += part
    if lines and len(line) <= 3:        # no last line of one or two characters
        need = 4 - len(line)
        line, lines[-1] = lines[-1][-need:] + line, lines[-1][:-need]
    return "\n".join(lines + [line])


def rounded(w, h, radius, fill, behind):
    """A smooth rounded rectangle as a Tk image."""
    rgb = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], dtype=float)
    x = np.abs(np.arange(w) + .5 - w / 2) - (w / 2 - radius)
    y = np.abs(np.arange(h) + .5 - h / 2) - (h / 2 - radius)
    d = np.hypot(np.maximum(x, 0)[None, :], np.maximum(y, 0)[:, None]) - radius
    a = np.clip(.5 - d, 0, 1)[..., None]
    px = (rgb(fill) * a + rgb(behind) * (1 - a)).round().astype(np.uint8)
    return tk.PhotoImage(data=b"P6 %d %d 255\n" % (w, h) + px.tobytes(), format="PPM")


class Pill(tk.Canvas):
    def __init__(self, parent, label, command, icon="", size=13, bold=False, widest=None):
        super().__init__(parent, highlightthickness=0, bd=0, cursor="hand2", takefocus=0)
        self.command, self.enabled = command, True
        self.k = self.winfo_fpixels("1i") / 96
        self.label, self.icon = label, icon
        self.font = tkfont.Font(self, family=FONT, size=size, weight="bold" if bold else "normal")
        name = icon_font(self)
        self.ifont = tkfont.Font(self, family=name, size=size + 3) if name else None
        self.colors = ("#444444", "#555555", "#FFFFFF", "#000000")
        self.pad, self.gap = round(15 * self.k), round(8 * self.k)
        self.h = round((size * 1.34 + 24) * self.k)
        self.w = max(self._need(t) for t in (label, widest or label))
        self.config(width=self.w, height=self.h)
        self.hover = False
        self.bind("<Enter>", lambda e: self._hover(True))
        self.bind("<Leave>", lambda e: self._hover(False))
        self.bind("<ButtonRelease-1>", self._click)

    def _need(self, label):
        icon = self.ifont.measure(self.icon) + self.gap if self.ifont and self.icon else 0
        return icon + self.font.measure(label) + 2 * self.pad

    def _hover(self, on):
        self.hover = on
        self._draw()

    def _click(self, e):
        if 0 <= e.x < self.w and 0 <= e.y < self.h:
            self.invoke()

    def invoke(self):
        if self.enabled:
            self.command()

    def style(self, fill, hover, text, behind, label=None, icon=None, enabled=True):
        self.colors, self.enabled = (fill, hover, text, behind), enabled
        self.label = label or self.label
        self.icon = self.icon if icon is None else icon
        self.config(bg=behind, cursor="hand2" if enabled else "arrow")
        self._draw()

    def _draw(self):
        fill, hover, text, behind = self.colors
        self.image = rounded(self.w, self.h, self.h / 2, hover if self.hover and self.enabled else fill, behind)
        self.delete("all")
        self.create_image(0, 0, image=self.image, anchor="nw")
        x = (self.w - self._need(self.label)) / 2 + self.pad
        if self.ifont and self.icon:
            self.create_text(x, self.h / 2, text=self.icon, font=self.ifont, fill=text, anchor="w")
            x += self.ifont.measure(self.icon) + self.gap
        self.create_text(x, self.h / 2, text=self.label, font=self.font, fill=text, anchor="w")


class Meter(tk.Canvas):
    """Bars that rise with the voice, so the student can see the microphone works."""
    SHAPE = (.45, .75, 1, .85, .6, .9, .5)

    def __init__(self, parent):
        self.k = parent.winfo_fpixels("1i") / 96
        self.h = round(30 * self.k)
        super().__init__(parent, width=round(len(self.SHAPE) * 9 * self.k), height=self.h, highlightthickness=0)
        self.bars = [self.create_rectangle(0, 0, 0, 0, width=0) for _ in self.SHAPE]
        self.value = 0

    def style(self, color, behind):
        self.config(bg=behind)
        for b in self.bars:
            self.itemconfig(b, fill=color)

    def show(self, value):
        self.value += (value - self.value) * .5
        for i, (b, s) in enumerate(zip(self.bars, self.SHAPE)):
            half = max(2 * self.k, self.value * s * self.h / 2)
            x = i * 9 * self.k
            self.coords(b, x, self.h / 2 - half, x + 5 * self.k, self.h / 2 + half)
