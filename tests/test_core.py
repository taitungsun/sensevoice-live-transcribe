"""Feeds sound files through the real engine. No microphone needed."""
import os, sys, time, wave
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import Engine, RATE
from textfix import WordList, clean

def check(name, got, want):
    print("PASS" if got == want else "FAIL", name, "" if got == want else f"got {got!r} want {want!r}")
    return got == want

ok = True
w = WordList("王曉明\n光合作用\n向量\n# note\n粒線體＝粒腺體")
ok &= check("name by sound", w.apply("請王小明回答"), "請王曉明回答")
ok &= check("merged zh/z sound", w.apply("光和作用很重要"), "光合作用很重要")
ok &= check("2 chars needs tone", w.apply("像兩個人，像亮光"), "像兩個人，向量光")
ok &= check("wrong=right", w.apply("粒線體"), "粒腺體")
ok &= check("empty list", WordList("").apply("你好"), "你好")
ok &= check("noise", clean("。"), "")
for raw, want in [("最近發生什麼事情了？。沒事了", "最近發生什麼事情了？沒事了"), ("呃。", ""), ("對，呃，他可以呃離線", "對，他可以離線"),
                  ("呃呃最近好嗎", "最近好嗎"), ("他一直打呃，呃逆很久", "他一直打呃，呃逆很久"), ("好，。", "好。"),
                  ("嗯，看看謝謝", "嗯，看看謝謝"), ("圓周率是3.14……對", "圓周率是3.14……對")]:
    ok &= check("tidy " + raw, clean(raw), want)
ok &= check("Taiwan characters", clean("这里的软件"), "這裡的軟件")
ok &= check("English case", clean("THIS IS A TEST. I AM"), "This is a test. I am")

e = Engine(os.path.join(ROOT, "models"))
print(e.events.get(timeout=30))
def run(path, repeat=1):
    with wave.open(path) as f:
        assert f.getframerate() == RATE, f.getframerate()
        x = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype("float32") / 32768
    x = np.concatenate([np.tile(x, repeat), np.zeros(RATE, dtype="float32")])
    t = time.time()
    for i in range(0, len(x), 512):
        e.audio.put(x[i:i + 512])
    e.audio.put(None)
    while e.audio.qsize(): time.sleep(.02)
    time.sleep(.6)
    out = []
    while not e.events.empty(): out.append(e.events.get())
    print(f"{os.path.basename(path)} x{repeat}: {len(x)/RATE:.1f}s audio in {time.time()-t:.1f}s")
    for o in out: print("  ", o)
    return out
ok &= check('mixed text stays aligned', WordList('向量').apply('AB 12像亮OK'), 'AB 12向量OK')
for p in sys.argv[1:]:
    ok &= any(k == "final" and v for k, v in run(p))
rng = np.random.default_rng(1)
e.audio.put(rng.normal(0, .003, RATE * 5).astype("float32")); e.audio.put(None); time.sleep(1)
ok &= check("quiet room gives no words", e.events.empty(), True)
sys.exit(not ok)
