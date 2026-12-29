"""Shows the real window, plays lesson.wav into it at normal speed, saves screenshots."""
import os, sys, tempfile, threading, time, wave, ctypes
import numpy as np
from PIL import ImageGrab
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
ctypes.windll.shcore.SetProcessDpiAwareness(1)
from engine import Engine
from textfix import WordList
import app as A
out = sys.argv[1]
class FakeMic(Engine):
    def start(self): self.fed = True; threading.Thread(target=self.feed, daemon=True).start()
    def stop(self): self.level = 0
    def feed(self):
        with wave.open(os.path.join(ROOT, "tests", "lesson.wav")) as f:
            x = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype("float32") / 32768
        t = time.monotonic()
        for i in range(0, len(x), 512):
            c = x[i:i+512]; self.level = max(float(abs(c).max()), self.level * .8); self.audio.put(c)
            time.sleep(max(0, t + (i + 512) / 16000 - time.monotonic()))
        self.audio.put(None)
D = tempfile.mkdtemp(); open(os.path.join(D, "settings.json"), "w").write('{"setup_done": true}')
a = A.App(FakeMic(os.path.join(ROOT, "models")), WordList, D)
r = a.root; r.attributes("-topmost", True)
seen = []; ev = a._event
def log(kind, value=None): seen.append((round(time.monotonic() - T, 1), kind, value)); ev(kind, value)
T = time.monotonic(); a._event = log
def shot(n): r.update(); x, y = r.winfo_rootx(), r.winfo_rooty(); ImageGrab.grab((x, y, x + r.winfo_width(), y + r.winfo_height()), all_screens=True).save(os.path.join(out, n))
r.after(2200, lambda: shot("empty.png"))
r.after(11000, lambda: shot("live.png"))
def pump(s=.4):
    end = time.monotonic() + s
    while time.monotonic() < end: r.update(); time.sleep(.01)
def end():
    a.edit_words(); pump(); w = r.winfo_children()[-1]; w.attributes("-topmost", True); w.geometry(f"+{r.winfo_rootx()+300}+{r.winfo_rooty()+60}"); pump(); shot("words.png"); w.destroy()
    a.flip_theme(); a.show_notice("麥克風沒有聲音，請檢查麥克風是否接好或被靜音"); pump(); shot("light.png")
    a.show_notice(""); r.geometry("300x360"); pump(); shot("small.png"); r.destroy()
r.after(26000, end); r.mainloop()
for s in seen: print(s)
