"""First-run guide: read the notice, choose a microphone, choose the text size, try one sentence."""
import os
import tkinter as tk

import notice
from widgets import FONT, Meter, Pill

SAMPLE = "今天天氣很好，我們一起去上課。"
TITLES = (notice.TITLE, "選擇麥克風", "調整字的大小和顏色", "試說一句話")
CHECK, BACK, NEXT = "\ue73e", "\ue72b", "\ue72a"


class Setup:
    def __init__(self, app, microphones):
        self.app, self.microphones = app, microphones
        self.step, self.loud, self.mic_ok, self.done, self.heard = 0, 0, True, False, ""
        self.px = lambda n: round(n * app.k)
        self.frame = tk.Frame(app.root)
        self.frame.place(x=0, y=0, relwidth=1, relheight=1)
        self.choice = tk.StringVar(value=app.cfg["mic"] or "")
        self.names = [n for _, n in microphones()]
        app.root.minsize(app.root.minsize()[0], self.px(650))   # room for every page
        self.draw()

    # ---- pages ------------------------------------------------------------
    def label(self, parent, text, size, color, bold=False, **kw):
        return tk.Label(parent, text=text, bg=self.c["bg"], fg=color, justify="left", anchor="w",
                        font=(FONT, size, "bold" if bold else "normal"), **kw)

    def pill(self, parent, text, command, icon="", main=False):
        c = self.c
        b = Pill(parent, text, command, icon, 14, main)
        b.style(*((c["go"], c["gohover"], "white") if main else (c["btn"], c["hover"], c["btnfg"])), parent["bg"])
        return b

    def draw(self):
        c, px = self.app.c, self.px
        self.c = c
        for w in self.frame.winfo_children():
            w.destroy()
        self.frame.config(bg=c["bg"])
        bar = tk.Frame(self.frame, bg=c["bar"], padx=px(24), pady=px(14))
        bar.pack(side="bottom", fill="x")
        last = self.step == 3
        self.pill(bar, "開始使用" if last else "下一步" if self.step else "我知道了", self.next,
                  NEXT if self.step in (1, 2) else CHECK, True).pack(side="right")
        if self.step:
            self.pill(bar, "上一步", self.back, BACK).pack(side="right", padx=px(8))
        if self.step == 1:
            self.pill(bar, "略過設定", self.finish).pack(side="left")
        body = tk.Frame(self.frame, bg=c["bg"], padx=px(56), pady=px(28))
        body.pack(fill="both", expand=True)
        self.label(body, f"第 {self.step + 1} 步，共 4 步", 13, c["dim"]).pack(anchor="w")
        self.label(body, TITLES[self.step], 26, c["fg"], True).pack(anchor="w", pady=(0, px(12)))
        (self.page_notice, self.page_mic, self.page_look, self.page_try)[self.step](body)

    def page_notice(self, body):
        tk.Frame(body, bg=self.c["bg"], height=self.px(8)).pack()
        self.app.terms(body, self.c["bg"], self.px(670), gap=9)
        foot = tk.Frame(body, bg=self.c["bg"])
        foot.pack(side="bottom", fill="x")
        self.app.credits(foot, self.c["bg"])

    def page_mic(self, body):
        c, px = self.c, self.px
        self.label(body, "選好後說幾句話，看音量條有沒有跳動。", 15, c["btnfg"]).pack(anchor="w")
        row = tk.Frame(body, bg=c["bg"])
        row.pack(side="bottom", anchor="w", pady=(px(8), 0))
        self.pill(row, "重新整理", self.refresh, "\ue72c").pack(side="left")
        self.pill(row, "Windows 麥克風權限", self.privacy, "\ue713").pack(side="left", padx=px(8))
        state = tk.Frame(body, bg=c["bg"])
        state.pack(side="bottom", anchor="w", pady=px(8))
        self.meter = Meter(state)
        self.meter.style(c["meter"], c["bg"])
        self.meter.pack(side="left")
        self.status = self.label(state, "", 16, c["fg"], True)
        self.status.pack(side="left", padx=px(16))
        box = tk.Frame(body, bg=c["bg"])
        box.pack(anchor="w", pady=px(8))
        for text, value in [("Windows 預設麥克風", "")] + [(n, n) for n in self.names]:
            tk.Radiobutton(box, text="  " + text, value=value, variable=self.choice, tristatevalue="\0", command=self.pick,
                           font=(FONT, 15), bg=c["bg"], fg=c["fg"], selectcolor=c["btn"], bd=0, takefocus=0,
                           activebackground=c["bg"], activeforeground=c["fg"], highlightthickness=0,
                           cursor="hand2").pack(anchor="w")

    def page_look(self, body):
        c, px = self.c, self.px
        self.label(body, "選學生坐在位子上看得清楚的大小。之後隨時可以再改。", 15, c["btnfg"]).pack(anchor="w")
        row = tk.Frame(body, bg=c["bg"])
        row.pack(anchor="w", pady=px(16))
        for text, command, icon in (("縮小", lambda: self.look(-4), "\ue8e7"), ("放大", lambda: self.look(4), "\ue8e8"),
                                    ("黑白", lambda: self.look(0), "\ue793")):
            self.pill(row, text, command, icon).pack(side="left", padx=(0, px(8)))
        self.wrap(self.label(body, SAMPLE, self.app.cfg["size"], c["fg"], True)).pack(anchor="w", fill="x")

    def page_try(self, body):
        c, px = self.c, self.px
        self.label(body, "請唸：" + SAMPLE, 18, c["btnfg"]).pack(anchor="w")
        self.status = self.label(body, "", 15, c["meter"], True)
        self.status.pack(side="bottom", anchor="w", pady=px(8))
        self.result = self.wrap(self.label(body, "", self.app.cfg["size"], c["fg"], True))
        self.result.pack(anchor="w", fill="x", pady=px(16))
        self.heard = ""

    @staticmethod
    def wrap(label):
        label.bind("<Configure>", lambda e: label.config(wraplength=e.width))
        return label

    # ---- actions ----------------------------------------------------------
    def pick(self):
        self.app.cfg["mic"] = self.choice.get() or None
        self.loud, self.mic_ok = 0, True
        self.app.engine.set_mic(self.app.cfg["mic"])

    def refresh(self):
        # Reopening the microphone makes Windows list newly plugged ones.
        self.pick()
        self.app.root.after(1200, self.relist)

    def relist(self):
        if not self.done and self.step == 1:
            self.names = [n for _, n in self.microphones()]
            self.draw()

    @staticmethod
    def privacy():
        os.startfile("ms-settings:privacy-microphone")

    def look(self, step):
        self.app.resize(step) if step else self.app.flip_theme()
        self.draw()

    def next(self):
        if self.step == 3:
            return self.finish()
        self.step += 1
        self.app.engine.start()   # only after the notice has been read
        self.draw()

    def back(self):
        self.step -= 1
        self.draw()

    def finish(self):
        if self.done:
            return
        self.done = True
        self.app.engine.stop()
        # Let the last test words arrive and be dropped before captions start.
        self.app.root.after(700, self.app.setup_finished)

    # ---- from the app -----------------------------------------------------
    def event(self, kind, value):
        if kind == "mic":
            self.mic_ok = value
        elif self.step == 3 and not self.done and value:
            self.heard = value
            self.result.config(text=value, fg=self.c["live"] if kind == "partial" else self.c["fg"])

    def tick(self, level):
        if self.done:
            return
        if self.step == 1:
            self.meter.show(level)
            self.loud += level > .45
            if not self.mic_ok:
                self.status.config(text="沒有聲音，請換一支麥克風，或檢查權限")
            else:
                self.status.config(text="聽得到聲音，可以按下一步" if self.loud > 8 else "請對著麥克風說話")
        elif self.step == 3:
            self.status.config(text="沒有聲音，請回上一步換麥克風" if not self.mic_ok else
                               "字幕正常，可以開始使用" if self.heard else
                               "正在聽…" if self.app.ready else "正在準備…")
