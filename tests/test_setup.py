"""The first-run guide, with a stand-in engine. Optional argument: folder for screenshots."""
import json, os, queue, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import engine, app as A
from textfix import WordList
engine.microphones = lambda: [(1, "桌上型麥克風 (RØDE NT-USB Mini)"), (2, "麥克風 (Logitech Webcam C925e)")]
class Stub:
    level = 0; on = False; mic_name = None
    def __init__(s): s.events = queue.Queue()
    def start(s): s.on = True
    def stop(s): s.on = False
    def set_mic(s, n): s.mic_name = n
bad = 0
def check(n, c):
    global bad; print("PASS" if c else "FAIL", n); bad += not c
tmp = tempfile.mkdtemp(); e = Stub(); a = A.App(e, WordList, tmp); r = a.root
def pump(t=.3):
    end = time.time() + t
    while time.time() < end: r.update(); time.sleep(.01)
def shot(n):
    if len(sys.argv) > 1:
        from PIL import ImageGrab
        r.attributes("-topmost", True); pump(); x, y = r.winfo_rootx(), r.winfo_rooty()
        ImageGrab.grab((x, y, x + r.winfo_width(), y + r.winfo_height()), all_screens=True).save(os.path.join(sys.argv[1], n))
def all_of(w, kind): return [x for x in w.winfo_children() if x.winfo_class() == kind] + [y for x in w.winfo_children() for y in all_of(x, kind)]
def fits():
    r.geometry("300x360"); pump()
    def walk(w): return [w] + [y for x in w.winfo_children() for y in walk(x)]
    return all(w.winfo_rootx() >= r.winfo_rootx() and w.winfo_rootx() + w.winfo_reqwidth() <= r.winfo_rootx() + r.winfo_width() + 1
               for w in walk(a.setup.frame) if isinstance(w, A.Pill))
pump(); s = a.setup
check("notice first, microphone still off", s is not None and s.step == 0 and not e.on); shot("s_notice.png")
r.geometry("300x300"); pump(); shot("s_small.png")
last = [w for w in all_of(s.frame, "Label") if w["text"].endswith("進行校正。")][0]; credit = [w for w in all_of(s.frame, "Label") if w["text"] == f"{r.title()} v{A.VERSION}"][0]
check("guide text fits the smallest window", last.winfo_rooty() + last.winfo_height() < credit.winfo_rooty() and credit.winfo_rooty() + 2 * credit.winfo_height() <= r.winfo_rooty() + r.winfo_height()); r.geometry("1200x700")
s.next(); pump(); check("microphone on after the notice", e.on)
check("only one microphone looks selected", all(str(b["tristatevalue"]) != s.choice.get() for b in all_of(s.frame, "Radiobutton")))
shot("s0.png")
e.events.put(("ready",)); pump(); a.toggle(); check("captions wait for the guide", not a.listening)
e.events.put(("mic", False)); pump(); check("silent microphone is reported", "沒有聲音" in s.status["text"])
s.choice.set("桌上型麥克風 (RØDE NT-USB Mini)"); s.pick(); check("microphone chosen", e.mic_name == a.cfg["mic"] != None)
e.level = .3; pump(.8); check("sound is confirmed", "聽得到" in s.status["text"]); shot("s1.png")
e.events.put(("final", "聊天")); pump(); check("test speech stays out of the captions", a.content() == "")
s.next(); s.look(4); check("text size", a.cfg["size"] == 44); s.look(0); check("theme", a.cfg["theme"] == "light"); shot("s2.png"); s.look(0)
s.next(); e.events.put(("partial", "今天")); pump(); e.events.put(("final", "今天天氣很好，我們一起去上課。")); pump()
check("test sentence shown", s.result["text"].startswith("今天天氣") and "正常" in s.status["text"]); shot("s3.png")
check("buttons fit in the smallest window", fits()); shot("s4.png")
check("test sentence visible in the smallest window", s.result.winfo_height() >= s.result.winfo_reqheight() - 2 and s.result.winfo_ismapped())
s.back(); s.next(); s.next(); e.events.put(("final", "尾巴")); pump(1.2)
check("captions start afterwards, empty", a.setup is None and a.listening and e.on and a.content() == "")
check("remembered", json.load(open(os.path.join(tmp, "settings.json"), encoding="utf-8"))["setup_done"])
a.put("上課內容", False); a.start_setup(); pump(); check("can run again, captions kept", a.setup and not a.listening and a.content() == "上課內容")
a.setup.finish(); pump(1); shot("s_main.png")
def dialog(open_it, name, title):
    r.attributes("-topmost", False); open_it(); w = r.winfo_children()[-1]; w.attributes("-topmost", True); w.lift(); pump(.5)
    if len(sys.argv) > 1:
        from PIL import ImageGrab
        x, y = w.winfo_rootx(), w.winfo_rooty(); ImageGrab.grab((x, y, x + w.winfo_width(), y + w.winfo_height()), all_screens=True).save(os.path.join(sys.argv[1], name))
    check(f"{title} opens and fits a 768-pixel screen", w.title() == title and w.winfo_reqheight() / a.k < 680); w.destroy()
r.geometry("1200x700"); pump()
dialog(a.show_terms, "s_terms.png", "使用說明"); a.set_words("小老師\n光合作用"); dialog(a.edit_words, "s_words.png", "自訂詞庫")
a.settings_menu(popup=False); check("settings menu", [a.menu.entrycget(i, "label") for i in (0, 1, 3)] == ["麥克風", "自訂詞庫（選用）", "回復預設設定"] and a.menu.index("end") == 3)
A.App.show_terms, keep = (lambda s: setattr(s, "clicked", True)), A.App.show_terms
a.guide_link.event_generate("<Button-1>"); pump(); check("guide opens from the line", getattr(a, "clicked", False)); A.App.show_terms = keep
a.set_words("小老師\n廣絡=網路")
a.edit_words(); w = a.word_window; pump()
def fill(x): w.word.delete(0, "end"); w.word.insert(0, x)
fill("王曉明"); w.add(); check("word added and used at once", a.words.apply("王小明") == "王曉明" and "王曉明" in open(os.path.join(tmp, "words.txt"), encoding="utf-8").read())
fill("A"); check("unusable word is explained", not w.add() and "中文" in w.message["text"])
fill(""); w.list.selection_set(0); w.remove(); check("word removed", "小老師" not in a.words_text)
w.copy(); saved = a.words_text; check("copied", r.clipboard_get() == saved)
r.clipboard_clear(); r.clipboard_append("特教班\n綜職科"); w.paste(None); check("pasted list", a.words_text == saved + "\n特教班\n綜職科")
fill("cloud=Claude"); w.close(); check("unfinished entry is kept on close", a.words.apply("cloud") == "Claude" and not w.window.winfo_exists())
check("listens again", a.listening)
a.cfg.update(size=80, theme="light", mic="x"); words = a.words_text
A.messagebox.askokcancel = lambda *x, **k: False; a.reset_settings(); check("cancel keeps the settings", a.cfg["size"] == 80 and a.setup is None)
A.messagebox.askokcancel = lambda *x, **k: True; a.reset_settings(); pump()
check("defaults restored, words and captions kept", (a.cfg["size"], a.cfg["theme"], a.cfg["mic"], e.mic_name) == (40, "dark", None, None) and a.setup and a.words_text == words != "" and a.content() == "上課內容")
a.setup.finish(); pump(1)
a.start_setup(); e.events.put(("error", "x")); pump(); check("model error is visible", a.setup is None and a.notice.winfo_ismapped())
a.unsaved = False; a.close(); sys.exit(bad)
