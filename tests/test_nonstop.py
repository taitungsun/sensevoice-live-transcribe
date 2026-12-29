"""Speech without a pause must be cut into pieces without losing words."""
import os, sys, time, wave, re
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import engine as E
E.MAX_SEG, E.TAIL = 4 * E.RATE, 2 * E.RATE
e = E.Engine(os.path.join(ROOT, "models")); e.events.get(timeout=30)
with wave.open(os.path.join(ROOT, "tests", "lesson.wav")) as f:
    x = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype("float32") / 32768
for i in range(0, len(x), 512): e.audio.put(x[i:i+512])
e.audio.put(None)
while e.audio.qsize(): time.sleep(.05)
time.sleep(1.5); fin = [v[1] for v in list(e.events.queue) if v[0] == "final"]
print(fin); n = len(re.sub(r"\W", "", "".join(fin))); print("pieces", len(fin), "characters", n, "of about 67")
sys.exit(not (len(fin) >= 5 and 61 <= n <= 73))
