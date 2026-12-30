"""After build.cmd: adds the guide and licences, then makes the zip to hand out."""
import os, shutil, sys, zipfile
from importlib import metadata
ROOT = os.path.dirname(os.path.abspath(__file__))
NAME = "sensevoice-live-transcribe"
folder = os.path.join(ROOT, sys.argv[2] if len(sys.argv) > 2 else "dist", NAME)
lic = os.path.join(folder, "app", "licenses")
shutil.copy(os.path.join(ROOT, "README.txt"), folder)
shutil.rmtree(lic, ignore_errors=True)
os.makedirs(lic)
for pkg in ("sherpa-onnx", "numpy", "sounddevice", "cffi", "opencc-python-reimplemented", "pypinyin", "pyinstaller"):
    for f in metadata.files(pkg) or []:
        if any(w in f.name.upper() for w in ("LICEN", "COPYING", "NOTICE")) and f.suffix not in (".py", ".pyc"):
            shutil.copy(f.locate(), os.path.join(lic, f"{pkg}_{f.name}.txt"))
shutil.copy(os.path.join(sys.base_prefix, "LICENSE.txt"), os.path.join(lic, "python.txt"))
shutil.copy(os.path.join(ROOT, "LICENSE"), os.path.join(lic, "sensevoice-live-transcribe.txt"))
with open(os.path.join(lic, "NOTICE.txt"), "w", encoding="utf-8") as f:
    f.write("""This program includes:
- SenseVoice Small speech model (FunAudioLLM / Alibaba Group), sherpa-onnx export by csukuangfj
  FunASR Model Open Source License Agreement: https://github.com/modelscope/FunASR/blob/main/MODEL_LICENSE
- sherpa-onnx, Apache 2.0: https://github.com/k2-fsa/sherpa-onnx
- ONNX Runtime, MIT: https://github.com/microsoft/onnxruntime
- Silero VAD, MIT: https://github.com/snakers4/silero-vad
- PortAudio, MIT: https://www.portaudio.com/license.html
- OpenCC dictionaries, Apache 2.0: https://github.com/BYVoid/OpenCC
- pypinyin, python-sounddevice, cffi, NumPy, Python, Tcl/Tk: see the other files here
""")
out = os.path.join(ROOT, "release", f"{NAME}-{sys.argv[1]}.zip")
os.makedirs(os.path.dirname(out), exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
    for d, _, files in os.walk(folder):
        for n in files:
            p = os.path.join(d, n)
            z.write(p, os.path.relpath(p, os.path.dirname(folder)))
print(out, round(os.path.getsize(out) / 1e6), "MB")
