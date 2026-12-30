"""即時字幕 - live captions for students with hearing impairment."""
import ctypes
import json
import math
import os
import queue
import sys
import time
import tkinter as tk
import tkinter.font as tkfont
import webbrowser
from tkinter import filedialog, messagebox

import notice
from widgets import FONT, Meter, Pill, icon_font, wrap_text

VERSION = "0.7.3"
TITLE = "SPEDKIT 即時字幕"
BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "sensevoice-live-transcribe")
DEFAULTS = {"size": 40, "theme": "dark", "mic": None}
PARAGRAPH_GAP = 2.5   # a silence this long (seconds) starts a new paragraph
# Olive is this tool's colour in the SPEDKIT design rules (section 3)
THEMES = {
    "dark": dict(bg="#13171C", fg="#F7F8FA", live="#FFD166", bar="#1B2128", btn="#2A323C", hover="#374250",
                 btnfg="#E8ECF0", dim="#8E9AA7", go="#6B7932", gohover="#5F6C2B", meter="#A9B86A"),
    "light": dict(bg="#FCFBF8", fg="#15191E", live="#0B57B0", bar="#F0EEE8", btn="#FFFFFF", hover="#E2DFD6",
                  btnfg="#2A323C", dim="#69727C", go="#5E6A2B", gohover="#4D5723", meter="#5E6A2B"),
}
STOP, STOPHOVER = "#C0392B", "#A93226"
# Glyphs from the icon font that comes with Windows
MIC, SQUARE, WARN = "\ue720", "\ue71a", "\ue7ba"


class App:
    def __init__(self, engine, wordlist_cls, data=DATA):
        self.engine, self.WordList, self.data = engine, wordlist_cls, data
        os.makedirs(data, exist_ok=True)
        self.cfg = {**DEFAULTS, "geometry": "1200x700", "setup_done": False}
        try:
            with open(self._path("settings.json"), encoding="utf-8") as f:
                self.cfg.update(json.load(f))
        except (OSError, ValueError):
            pass
        try:
            with open(self._path("words.txt"), encoding="utf-8-sig") as f:
                self.words_text = f.read()
        except OSError:
            self.words_text = ""
        self.words = wordlist_cls(self.words_text)
        self.listening = self.ready = self.failed = False
        self.unsaved = False
        self.last_final = 0.0
        self._build()
        self._theme()
        self.setup = None
        if not self.cfg["setup_done"]:
            self.start_setup()
        self.root.after(50, self._poll)

    def _path(self, name):
        return os.path.join(self.data, name)

    # ---- window -----------------------------------------------------------
    def _build(self):
        r = self.root = tk.Tk()
        r.title(TITLE)
        self._icon(os.path.join(BASE, "icon.ico"))
        try:
            r.geometry(self.cfg["geometry"])
        except tk.TclError:
            r.geometry("1200x700")
        k = self.k = r.winfo_fpixels("1i") / 96
        px = lambda n: round(n * k)
        self.bar = tk.Frame(r, padx=px(16), pady=px(12))
        self.bar.pack(side="bottom", fill="x")
        self.reminder = tk.Frame(r, pady=px(6))
        self.reminder.pack(side="bottom", fill="x")
        self.reminder_line = tk.Frame(self.reminder)
        self.reminder_line.pack()
        self.reminder_text = tk.Label(self.reminder_line, text=notice.SHORT, font=(FONT, 12))
        self.reminder_text.pack(side="left")
        self.guide_link = tk.Label(self.reminder_line, text=notice.TITLE, font=(FONT, 12, "underline"), cursor="hand2")
        self.guide_link.pack(side="left", padx=(px(8), 0))
        self.guide_link.bind("<Button-1>", lambda e: self.show_terms())
        self.notice = tk.Frame(r, bg=STOP, pady=px(10))
        inner = tk.Frame(self.notice, bg=STOP)
        inner.pack()
        if icon_font(r):
            tk.Label(inner, text=WARN, font=(icon_font(r), 17), bg=STOP, fg="white").pack(side="left", padx=px(10))
        self.notice_text = tk.Label(inner, font=(FONT, 17, "bold"), bg=STOP, fg="white")
        self.notice_text.pack(side="left")
        self.text = tk.Text(r, wrap="char", bd=0, padx=px(44), pady=px(28), highlightthickness=0,
                            cursor="arrow", state="disabled")
        self.text.pack(side="top", fill="both", expand=True)
        self.hint = tk.Label(self.text, font=(FONT, 24))
        self.latest = Pill(r, "回到最新", lambda: self.text.see("end"), "\ue74b", 15, True)

        self.go = Pill(self.bar, "準備中", self.toggle, MIC, 16, True, widest="無法使用")
        self.go.pack(side="left")
        self.meter = Meter(self.bar)
        self.meter.pack(side="left", padx=px(18))
        self.buttons = []
        for label, command, icon, gap in (
                ("清除", self.clear, "\ue74d", 0), ("存檔", self.save, "\ue74e", 6),
                ("設定", self.settings_menu, "\ue713", 18),
                ("黑白", self.flip_theme, "\ue793", 18),
                ("放大", lambda: self.resize(4), "\ue8e8", 6), ("縮小", lambda: self.resize(-4), "\ue8e7", 6)):
            b = Pill(self.bar, label, command, icon)
            b.pack(side="right", padx=(0, px(gap)))
            self.buttons.append(b)
        r.update_idletasks()
        r.minsize(self.bar.winfo_reqwidth(), 360)
        self.at_end = True
        self.text.bind("<Configure>", lambda e: self.at_end and r.after_idle(self.text.see, "end"))
        self.text.bind("<Control-MouseWheel>", lambda e: (self.resize(4 if e.delta > 0 else -4), "break")[1])
        r.bind("<space>", lambda e: self.toggle())
        r.bind("<Control-s>", lambda e: self.save())
        r.bind("<F11>", lambda e: r.attributes("-fullscreen", not r.attributes("-fullscreen")))
        r.bind("<Escape>", lambda e: r.attributes("-fullscreen", False))
        r.protocol("WM_DELETE_WINDOW", self.close)

    def _icon(self, path):
        """Exact icon sizes: Tk alone gives the taskbar a 32-pixel icon, which looks blurred at 24."""
        self.root.iconbitmap(default=path)
        self.root.update_idletasks()
        u = ctypes.windll.user32
        u.LoadImageW.restype = u.SendMessageW.restype = ctypes.c_void_p
        u.LoadImageW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
        u.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_void_p]
        u.GetParent.restype, u.GetParent.argtypes = ctypes.c_void_p, [ctypes.c_void_p]
        scale = self.root.winfo_fpixels("1i") / 96
        for which, size in ((0, 16), (1, 24)):      # title bar, taskbar
            n = round(size * scale)
            icon = u.LoadImageW(None, path, 1, n, n, 0x10)
            if icon:
                u.SendMessageW(u.GetParent(self.root.winfo_id()), 0x80, which, icon)

    def _theme(self):
        c = self.c = THEMES.get(self.cfg["theme"], THEMES["dark"])
        size = self.cfg["size"]
        self.root.config(bg=c["bg"])
        self.bar.config(bg=c["bar"])
        self.meter.style(c["meter"], c["bar"])
        self.hint.config(bg=c["bg"], fg=c["dim"])
        self.reminder.config(bg=c["bg"])
        self.reminder_line.config(bg=c["bg"])
        self.reminder_text.config(bg=c["bg"], fg=c["dim"])
        self.guide_link.config(bg=c["bg"], fg=c["btnfg"])
        self.text.config(bg=c["bg"], fg=c["fg"], font=(FONT, size, "bold"), spacing1=size // 4,
                         spacing2=size // 5, spacing3=size // 4, selectbackground="#3B78C2", selectforeground="white")
        self.text.tag_config("live", foreground=c["live"])
        for b in self.buttons:
            b.style(c["btn"], c["hover"], c["btnfg"], c["bar"])
        self.latest.style(c["go"], c["gohover"], "white", c["bg"])
        self._go_button()
        # Match the Windows title bar to the theme
        self.root.update_idletasks()
        dark = ctypes.c_int(self.cfg["theme"] != "light")
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.windll.user32.GetParent(self.root.winfo_id()), 20, ctypes.byref(dark), 4)

    def _go_button(self):
        c = self.c
        if self.failed or not self.ready:
            self.go.style(c["btn"], c["btn"], c["dim"], c["bar"], "無法使用" if self.failed else "準備中", MIC, False)
        elif self.listening:
            self.go.style(STOP, STOPHOVER, "white", c["bar"], "停止", SQUARE)
        else:
            self.go.style(c["go"], c["gohover"], "white", c["bar"], "開始", MIC)

    def _show_hint(self):
        """A short message in the empty window; captions replace it."""
        text = "" if self.failed or self.text.compare("end-1c", ">", "1.0") else (
            "正在準備…" if not self.ready else "請開始說話" if self.listening else "按「開始」顯示字幕")
        if text:
            self.hint.config(text=text)
            self.hint.place(relx=.5, rely=.5, anchor="center")
        else:
            self.hint.place_forget()

    def show_notice(self, message):
        if message:
            self.notice_text.config(text=message)
            self.notice.pack(side="top", fill="x", before=self.text)
        else:
            self.notice.pack_forget()

    # ---- first-run guide --------------------------------------------------
    def start_setup(self):
        from engine import microphones
        from firstrun import Setup
        if self.setup or self.failed:
            return
        if self.listening:
            self.toggle()
        self.show_notice("")
        self.engine.mic_name = self.cfg["mic"]
        self.setup = Setup(self, microphones)

    def reset_settings(self):
        if messagebox.askokcancel(TITLE, "麥克風、字的大小和顏色會回到預設值，再重新設定一次。\n\n"
                                  "自訂詞庫和畫面上的字幕不會刪除。", parent=self.root):
            self.cfg.update(DEFAULTS)
            self.engine.set_mic(None)
            self._theme()
            self.start_setup()

    def setup_finished(self):
        self.root.minsize(self.root.minsize()[0], 360)
        self.setup.frame.destroy()
        self.setup = None
        self.cfg["setup_done"] = True
        self.save_settings()
        self.toggle()

    # ---- captions ---------------------------------------------------------
    def _live_start(self):
        ranges = self.text.tag_ranges("live")
        return ranges[0] if ranges else None

    def put(self, text, live):
        """Replace the yellow preview with newer text; keep the reader's place."""
        follow = self.text.yview()[1] > 0.999
        self.text.config(state="normal")
        start = self._live_start()
        if start:
            self.text.delete(start, "end-1c")
        if text:
            text = self.words.apply(text)
            has_text = self.text.compare("end-1c", ">", "1.0")
            new_par = has_text and time.monotonic() - self.last_final > PARAGRAPH_GAP
            if start is None:
                self._par = new_par       # decided when the sentence begins
            lead = "\n" if has_text and self._par else ""
            prev = self.text.get("end-2c", "end-1c") if has_text else ""
            if not lead and prev.isascii() and prev.strip() and text[0].isascii():
                lead = " "
            self.text.insert("end-1c", lead + text, "live" if live else "")
            if not live:
                self.unsaved = True
        if not live:
            self.last_final = time.monotonic()
        self.text.config(state="disabled")
        if follow:
            self.text.see("end")

    def content(self):
        return self.text.get("1.0", "end-1c").strip()

    # ---- events -----------------------------------------------------------
    def _poll(self):
        try:
            while True:
                self._event(*self.engine.events.get_nowait())
        except queue.Empty:
            pass
        level = self.engine.level
        db = 0 if level < 1e-3 else min(1, (20 * math.log10(level) + 60) / 55)
        self.meter.show(max(0, db))
        if self.setup:
            self.setup.tick(max(0, db))
        self._show_hint()
        self.at_end = self.text.yview()[1] > 0.999
        if self.at_end:
            self.latest.place_forget()
        else:
            self.latest.place(relx=0.5, rely=1.0, y=-self.bar.winfo_height() - 16, anchor="s")
        self.root.after(50, self._poll)

    def _event(self, kind, value=None):
        if self.setup and kind in ("partial", "final", "mic"):
            self.setup.event(kind, value)
        elif kind in ("partial", "final"):
            self.put(value, kind == "partial")
        elif kind == "mic":
            self.show_notice("" if value else "麥克風沒有聲音，請檢查麥克風是否接好或被靜音")
        elif kind == "ready":
            self.ready = True
            self.toggle()
        elif kind == "error":
            self.failed = True
            if self.setup:
                self.setup.done = True
                self.setup.frame.destroy()
                self.setup = None
            self._go_button()
            self.show_notice("找不到語音模型或無法載入，請重新解壓縮整個資料夾")
            print(value, file=sys.stderr) if sys.stderr else None

    # ---- buttons ----------------------------------------------------------
    def toggle(self):
        if not self.ready or self.setup:
            return
        self.listening = not self.listening
        (self.engine.start if self.listening else self.engine.stop)()
        # Keep the screen on: the student reads without touching the PC.
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000003 if self.listening else 0x80000000)
        self._go_button()

    def resize(self, step):
        self.cfg["size"] = max(20, min(120, self.cfg["size"] + step))
        self._theme()
        self.text.see("end")

    def flip_theme(self):
        self.cfg["theme"] = "light" if self.cfg["theme"] == "dark" else "dark"
        self._theme()

    def settings_menu(self, popup=True):
        from engine import microphones
        look = dict(tearoff=0, font=(FONT, 13), bg=self.c["btn"], fg=self.c["btnfg"], bd=0,
                    activebackground=self.c["go"], activeforeground="white", selectcolor=self.c["btnfg"])
        top = tk.Menu(self.root, **look)
        menu = tk.Menu(top, **look)
        top.add_cascade(label="麥克風", menu=menu)
        top.add_command(label="自訂詞庫（選用）", command=self.edit_words)
        top.add_separator()
        top.add_command(label="回復預設設定", command=self.reset_settings)
        choice = tk.StringVar(value=self.cfg["mic"] or "")

        def use(name):
            self.cfg["mic"] = name or None
            self.engine.set_mic(self.cfg["mic"])

        menu.add_radiobutton(label="Windows 預設麥克風", variable=choice, value="", command=lambda: use(""))
        for _, name in microphones():
            menu.add_radiobutton(label=name, variable=choice, value=name, command=lambda n=name: use(n))
        self._mic_choice, self.menu = choice, top
        if popup:
            top.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())

    def _center(self, w):
        """Over the main window, but never outside the screen."""
        w.update_idletasks()
        r, wide, high = self.root, w.winfo_reqwidth(), w.winfo_reqheight()
        x = r.winfo_rootx() + (r.winfo_width() - wide) // 2
        y = r.winfo_rooty() + (r.winfo_height() - high) // 2
        bottom = r.winfo_vrooty() + r.winfo_vrootheight() - high - 80
        w.geometry(f"+{x}+{max(r.winfo_vrooty(), min(y, bottom))}")

    def show_terms(self):
        c, px = self.c, lambda n: round(n * self.k)
        w = tk.Toplevel(self.root, padx=px(36), pady=px(28), bg=c["bar"])
        w.title(notice.TITLE)
        w.transient(self.root)
        w.resizable(False, False)
        self.terms(w, c["bar"], px(500))
        self.credits(w, c["bar"])
        self._center(w)
        w.bind("<Escape>", lambda e: w.destroy())
        w.bindtags((str(w), "Toplevel", "all"))
        w.grab_set()
        w.focus_set()

    def credits(self, parent, bg):
        """Centred under a thin line, as in the footer of the other SPEDKIT tools."""
        px = lambda n: round(n * self.k)
        tk.Frame(parent, bg=self.c["btn"], height=1).pack(fill="x", pady=(px(14), px(10)))
        for parts in ((f"{TITLE} v{VERSION}",),
                      ("Built with Claude　·　Designed by ", notice.CONTACT)):
            row = tk.Frame(parent, bg=bg)
            row.pack()
            for text in parts:
                link = text == notice.CONTACT
                t = tk.Label(row, text=text, font=(FONT, 11, "underline") if link else (FONT, 11), bg=bg, bd=0,
                             padx=0, fg=self.c["btnfg"] if link else self.c["dim"])
                t.pack(side="left")
                if link:
                    t.config(cursor="hand2")
                    t.bind("<Button-1>", lambda e: webbrowser.open(notice.CONTACT_URL))

    def terms(self, parent, bg, width, gap=16):
        """Headings on the left, text on the right."""
        body = tkfont.Font(self.root, family=FONT, size=14)
        grid = tk.Frame(parent, bg=bg)
        grid.pack(anchor="w")
        gap = round(gap * self.k)
        for row, (title, text) in enumerate(notice.FULL):
            tk.Label(grid, text=title, font=(FONT, 14, "bold"), bg=bg, fg=self.c["meter"]).grid(
                row=row, column=0, sticky="nw", padx=(0, round(28 * self.k)), pady=(0, gap))
            lines = tk.Frame(grid, bg=bg)
            lines.grid(row=row, column=1, sticky="nw", pady=(0, gap))
            for line in wrap_text(text, body, width).split("\n"):
                tk.Label(lines, text=line, font=body, bg=bg, fg=self.c["fg"], pady=round(self.k)).pack(anchor="w")

    def edit_words(self):
        from wordlist_ui import WordWindow
        self.word_window = WordWindow(self)

    def set_words(self, text):
        self.words_text = text
        self.words = self.WordList(text)
        with open(self._path("words.txt"), "w", encoding="utf-8") as f:
            f.write(text)

    def save(self):
        if not self.content():
            return True
        path = filedialog.asksaveasfilename(
            parent=self.root, defaultextension=".txt", filetypes=[("文字檔", "*.txt")],
            initialfile=time.strftime("字幕_%Y-%m-%d_%H%M.txt"),
            initialdir=os.path.join(os.path.expanduser("~"), "Documents"))
        if not path:
            return False
        try:
            with open(path, "w", encoding="utf-8-sig") as f:
                f.write(self.content() + "\n")
        except OSError as e:
            messagebox.showerror(TITLE, f"無法存檔：{e}", parent=self.root)
            return False
        self.unsaved = False
        return True

    def _ok_to_lose(self):
        if not self.unsaved:
            return True
        answer = messagebox.askyesnocancel(TITLE, "字幕還沒存檔，要先存檔嗎？", parent=self.root)
        return False if answer is None else (self.save() if answer else True)

    def clear(self):
        if self._ok_to_lose():
            self.text.config(state="normal")
            self.text.delete("1.0", "end")
            self.text.config(state="disabled")
            self.unsaved = False

    def close(self):
        if not self._ok_to_lose():
            return
        self.engine.stop()
        if self.root.state() == "normal" and not self.root.attributes("-fullscreen"):
            self.cfg["geometry"] = self.root.geometry()
        self.save_settings()
        self.root.destroy()

    def save_settings(self):
        with open(self._path("settings.json"), "w", encoding="utf-8") as f:
            json.dump(self.cfg, f, ensure_ascii=False, indent=1)


def selftest(wav, out):
    """Checks a packaged copy without a microphone: writes the recognised text to a file."""
    import wave
    import numpy as np
    from engine import Engine
    engine = Engine(os.path.join(BASE, "models"))
    lines = [repr(engine.events.get(timeout=60))]
    with wave.open(wav) as f:
        x = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype("float32") / 32768
    if lines[0] == "('ready',)":
        lines.append(engine.decode(x))
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--selftest":
        return selftest(*sys.argv[2:])
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        # Its own taskbar entry, so Windows uses the window icon
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SPEDKIT.LiveTranscribe")
    except (AttributeError, OSError):
        pass
    from engine import Engine
    from textfix import WordList
    engine = Engine(os.path.join(BASE, "models"))
    app = App(engine, WordList)
    engine.mic_name = app.cfg["mic"]
    app.root.mainloop()


if __name__ == "__main__":
    main()
