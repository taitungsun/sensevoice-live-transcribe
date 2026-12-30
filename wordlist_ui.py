"""The custom word list: type the correct word; the captions use it when the sound matches."""
import tkinter as tk

from textfix import WordList
from widgets import FONT, Pill


class WordWindow:
    def __init__(self, app):
        self.app = app
        self.entries = WordList.parse(app.words_text)
        c, px = app.c, lambda n: round(n * app.k)
        w = self.window = tk.Toplevel(app.root, padx=px(26), pady=px(20), bg=c["bar"])
        w.title("自訂詞庫")
        w.transient(app.root)

        def label(parent, text, size, color, bold=False):
            return tk.Label(parent, text=text, font=(FONT, size, "bold" if bold else "normal"),
                            bg=c["bar"], fg=color, justify="left")

        label(w, "加入人名或專有名詞，字幕就會寫對。", 15, c["fg"], True).pack(anchor="w")
        label(w, "不一定要設定，一般上課可以不用。", 12, c["dim"]).pack(anchor="w", pady=(0, px(12)))
        form = tk.Frame(w, bg=c["bar"])
        form.pack(fill="x")
        self.word = tk.Entry(form, font=(FONT, 17), width=18, bd=0, bg=c["bg"], fg=c["fg"], insertbackground=c["fg"],
                             highlightthickness=1, highlightbackground=c["dim"], highlightcolor=c["meter"])
        self.word.pack(side="left", fill="x", expand=True, ipady=px(5))
        self.word.bind("<Return>", lambda e: self.add())
        self.word.bind("<<Paste>>", self.paste)
        add = Pill(form, "加入", self.add, "\ue710", 14, True)
        add.style(c["go"], c["gohover"], "white", c["bar"])
        add.pack(side="left", padx=(px(12), 0))
        self.message = label(w, "", 12, c["dim"])
        self.message.pack(anchor="w", pady=px(8))

        bottom = tk.Frame(w, bg=c["bar"])
        bottom.pack(side="bottom", fill="x", pady=(px(14), 0))
        done = Pill(bottom, "完成", self.close, "\ue73e", 14, True)
        done.style(c["go"], c["gohover"], "white", c["bar"])
        done.pack(side="right")
        for text, command, icon in (("刪除選取的詞", self.remove, "\ue74d"), ("複製全部", self.copy, "\ue8c8")):
            b = Pill(bottom, text, command, icon)
            b.style(c["btn"], c["hover"], c["btnfg"], c["bar"])
            b.pack(side="left", padx=(0, px(8)))
        self.list = tk.Listbox(w, font=(FONT, 15), height=6, width=40, bg=c["bg"], fg=c["fg"], bd=0,
                               highlightthickness=0, selectbackground=c["go"], selectforeground="white",
                               activestyle="none")
        self.list.pack(fill="both", expand=True)
        self.list.bind("<Delete>", lambda e: self.remove())
        self.show()
        self.say()
        app._center(w)
        # Typing a space here must not start or stop the captions.
        for widget in (w, self.word, self.list):
            widget.bindtags(tuple(t for t in widget.bindtags() if t != str(app.root)))
        w.protocol("WM_DELETE_WINDOW", self.close)
        w.grab_set()
        self.word.focus_set()

    def say(self, text="例如：加入「王曉明」，字幕就不會寫成「王小明」。", warn=False):
        self.message.config(text=text, fg=self.app.c["live"] if warn else self.app.c["dim"])

    def show(self):
        self.list.delete(0, "end")
        for wrong, right in self.entries:
            self.list.insert("end", f"  {wrong} → {right}" if wrong else f"  {right}")

    def _put(self, wrong, right):
        self.entries = [e for e in self.entries if e != (wrong, right) and not (wrong and e[0] == wrong)]
        self.entries.append((wrong, right))

    def add(self):
        word = self.word.get().strip()
        entry = (WordList.parse(word) or [("", "")])[0]
        # "wrong=right" is not shown, but still works for the rare word that sounds different.
        if not entry[0] and not WordList.by_sound(entry[1], 2):
            self.say("請輸入兩個字以上的中文詞。", True)
            self.word.focus_set()
            return False
        self._put(*entry)
        self.word.delete(0, "end")
        self.show()
        self.list.see("end")
        self.say(f"已加入「{entry[1]}」。")
        self.save()
        self.word.focus_set()
        return True

    def paste(self, event):
        """Several lines at once: a list copied from another computer, or a class list."""
        try:
            text = self.window.clipboard_get()
        except tk.TclError:
            return None
        found = WordList.parse(text)
        if len(found) < 2 and "=" not in text:
            return None
        for wrong, right in found:
            self._put(wrong, right)
        self.show()
        self.say(f"已加入 {len(found)} 個詞。")
        self.save()
        return "break"

    def copy(self):
        self.window.clipboard_clear()
        self.window.clipboard_append(WordList.join(self.entries))
        self.say("已複製。在另一台電腦打開自訂詞庫，貼在格子裡就會全部加入。" if self.entries else "詞庫是空的。")

    def remove(self):
        picked = self.list.curselection()
        if not picked:
            return self.say("請先在下面點選要刪除的詞。", True)
        del self.entries[picked[0]]
        self.show()
        self.say("已刪除。")
        self.save()

    def save(self):
        self.app.set_words(WordList.join(self.entries))

    def close(self):
        # Text still in the boxes would be lost without a word otherwise.
        if self.word.get().strip() and not self.add():
            return
        self.window.destroy()
