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
def fits():
    r.geometry("300x360"); pump()
    def walk(w): return [w] + [y for x in w.winfo_children() for y in walk(x)]
    return all(w.winfo_rootx() >= r.winfo_rootx() and w.winfo_rootx() + w.winfo_reqwidth() <= r.winfo_rootx() + r.winfo_width() + 1
               for w in walk(a.setup.frame) if isinstance(w, A.Pill))
pump(); s = a.setup
check("opens the first time", s is not None and e.on)
def all_of(w, kind): return [x for x in w.winfo_children() if x.winfo_class() == kind] + [y for x in w.winfo_children() for y in all_of(x, kind)]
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
s.back(); s.next(); s.next(); s.next(); e.events.put(("final", "尾巴")); pump(1.2)
check("captions start afterwards, empty", a.setup is None and a.listening and e.on and a.content() == "")
check("remembered", json.load(open(os.path.join(tmp, "settings.json"), encoding="utf-8"))["setup_done"])
a.put("上課內容", False); a.start_setup(); pump(); check("can run again, captions kept", a.setup and not a.listening and a.content() == "上課內容")
a.setup.finish(); pump(1); check("listens again", a.listening)
a.start_setup(); e.events.put(("error", "x")); pump(); check("model error is visible", a.setup is None and a.notice.winfo_ismapped())
a.unsaved = False; a.close(); sys.exit(bad)
