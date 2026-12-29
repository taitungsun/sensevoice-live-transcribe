"""Window behaviour with a stand-in engine: scrolling, paragraphs, saving, clearing."""
import os, queue, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app as A
from textfix import WordList
class Stub:
    level = 0; on = False
    def __init__(s): s.events = queue.Queue()
    def start(s): s.on = True
    def stop(s): s.on = False
bad = 0
def check(n, c):
    global bad; print("PASS" if c else "FAIL", n); bad += not c
tmp = tempfile.mkdtemp(); open(os.path.join(tmp, "settings.json"), "w").write('{"setup_done": true}'); e = Stub(); a = A.App(e, WordList, tmp); r = a.root
def pump(t=.25):
    end = time.time() + t
    while time.time() < end: r.update(); time.sleep(.01)
e.events.put(("ready",)); pump(); check("starts by itself", e.on)
for x in ("你", "你好"): e.events.put(("partial", x))
pump(); check("preview replaced, not repeated", a.content() == "你好")
e.events.put(("partial", "")); e.events.put(("final", "")); pump(); check("empty final removes preview", a.content() == "")
e.events.put(("final", "第一句。")); e.events.put(("partial", "第二")); e.events.put(("final", "第二句。")); pump()
check("short pause stays on one line", a.content() == "第一句。第二句。")
a.last_final -= 5; e.events.put(("partial", "新")); e.events.put(("final", "新段。")); pump()
check("long pause starts a paragraph", a.content() == "第一句。第二句。\n新段。")
for i in range(60): e.events.put(("final", "這是很長的一段字幕，用來測試捲動。"))
pump(); check("follows newest words", a.text.yview()[1] > .999)
r.geometry("1000x420"); pump(.5); check("still newest after shrinking", a.text.yview()[1] > .999)
a.text.yview_moveto(0); pump(); e.events.put(("final", "又一句。")); pump()
check("reading back is not interrupted", a.text.yview()[0] < .01 and a.latest.winfo_ismapped())
a.latest.invoke(); pump(); check("back to newest", a.text.yview()[1] > .999 and not a.latest.winfo_ismapped())
r.geometry("300x300"); pump(.4); check("all buttons visible at smallest size", all(b.winfo_width() >= b.winfo_reqwidth() for b in a.buttons))
p = os.path.join(tmp, "x.txt"); A.filedialog.asksaveasfilename = lambda **k: p; a.save()
check("saved file matches", open(p, encoding="utf-8-sig").read().strip() == a.content() and not a.unsaved)
a.unsaved = True; A.messagebox.askyesnocancel = lambda *x, **k: None; a.clear(); check("cancel keeps the text", a.content() != "")
A.messagebox.askyesnocancel = lambda *x, **k: False; a.clear(); check("clear", a.content() == "")
e.events.put(("mic", False)); pump(); check("microphone warning shown", a.notice.winfo_ismapped())
e.events.put(("mic", True)); pump(); check("warning goes away", not a.notice.winfo_ismapped())
a.toggle(); check("stop", not e.on)
a.close(); check("settings saved", os.path.exists(os.path.join(tmp, "settings.json")))
sys.exit(bad)
