"""Microphone -> voice detection -> SenseVoice. Nothing is written to disk."""
import os
import queue
import threading
import time

import numpy as np
import sherpa_onnx
import sounddevice as sd

from textfix import clean

RATE = 16000
WINDOW = 512                 # Silero VAD frame
PRE_ROLL = int(0.6 * RATE)   # keep the start of the first word
MAX_SEG = 12 * RATE          # a speaker who never pauses is cut at this length
TAIL = 3 * RATE              # ... at the quietest point of the last 3 s


_audio_lock = threading.RLock()   # PortAudio must not restart while it is being read


def microphones():
    """Names of Windows (WASAPI) inputs, default first."""
    with _audio_lock:
        return _microphones()


def _microphones():
    for api in sd.query_hostapis():
        if "WASAPI" in api["name"]:
            ids = [i for i in api["devices"] if sd.query_devices(i)["max_input_channels"] > 0]
            ids.sort(key=lambda i: i != api["default_input_device"])
            return [(i, sd.query_devices(i)["name"]) for i in ids]
    return []


class Engine:
    """Puts events on self.events: ("partial"|"final", text), ("mic", ok), ("ready",), ("error", msg)."""

    def __init__(self, model_dir, threads=None):
        self.dir = model_dir
        self.threads = threads or max(2, min(4, (os.cpu_count() or 4) // 2))
        self.events = queue.Queue()
        self.audio = queue.Queue()
        self.level = 0.0
        self.wanted = False       # user wants to listen
        self.mic_name = None      # None = Windows default
        self._reopen = False
        self._stream = None
        self._last_audio = self._last_sound = 0.0
        threading.Thread(target=self._work, daemon=True).start()
        threading.Thread(target=self._mic_loop, daemon=True).start()

    # ---- microphone -------------------------------------------------------
    def start(self):
        self.wanted = True

    def stop(self):
        self.wanted = False

    def set_mic(self, name):
        self.mic_name = name
        self._reopen = True

    def _callback(self, data, frames, t, status):
        now = time.monotonic()
        mono = data[:, 0].copy()
        peak = float(np.abs(mono).max())
        self._last_audio = now
        if peak > 1e-5:           # muted or blocked microphones send pure zeros
            self._last_sound = now
        self.level = max(peak, self.level * 0.8)
        self.audio.put(mono)

    def _close(self):
        s, self._stream = self._stream, None
        self.level = 0.0
        if s:
            try:
                s.abort()
                s.close()
            except Exception:
                pass
            self.audio.put(None)  # finish the sentence in progress

    def _open(self):
        # PortAudio only sees newly plugged microphones after a restart.
        with _audio_lock:
            sd._terminate()
            sd._initialize()
            mics = _microphones()
        pick = next((i for i, n in mics if n == self.mic_name), mics[0][0] if mics else None)
        if pick is None:
            raise RuntimeError("no microphone")
        self._stream = sd.InputStream(
            samplerate=RATE, device=pick, channels=1, dtype="float32", blocksize=WINDOW,
            callback=self._callback, extra_settings=sd.WasapiSettings(auto_convert=True))
        self._stream.start()
        self._last_audio = self._last_sound = time.monotonic()

    def _mic_loop(self):
        """Keeps the microphone running; reconnects if it is unplugged."""
        ok = True

        def report(state):
            nonlocal ok
            if state != ok:
                ok = state
                self.events.put(("mic", ok))

        while True:
            time.sleep(0.2)
            if self._reopen or (not self.wanted and self._stream):
                self._reopen = False
                self._close()
            if not self.wanted:
                report(True)
                continue
            if self._stream is None:
                try:
                    self._open()
                except Exception:
                    self._close()
                    report(False)
                    time.sleep(1.5)
                continue
            now = time.monotonic()
            if now - self._last_audio > 2:
                self._close()
                report(False)
            else:
                report(now - self._last_sound < 4)

    # ---- recognition ------------------------------------------------------
    def _load(self):
        j = lambda *p: os.path.join(self.dir, *p)
        for f in (j("sensevoice", "model.int8.onnx"), j("sensevoice", "tokens.txt"), j("silero_vad.onnx")):
            if not os.path.isfile(f):
                raise FileNotFoundError(f)
        self.rec = sherpa_onnx.OfflineRecognizer.from_sense_voice(
            model=j("sensevoice", "model.int8.onnx"), tokens=j("sensevoice", "tokens.txt"),
            num_threads=self.threads, language="zh", use_itn=True)
        c = sherpa_onnx.VadModelConfig()
        c.silero_vad.model = j("silero_vad.onnx")
        c.silero_vad.threshold = 0.4
        c.silero_vad.min_silence_duration = 0.5
        c.silero_vad.min_speech_duration = 0.2
        c.silero_vad.max_speech_duration = 60
        c.sample_rate = RATE
        self.vad = sherpa_onnx.VoiceActivityDetector(c, buffer_size_in_seconds=100)

    def decode(self, samples):
        s = self.rec.create_stream()
        s.accept_waveform(RATE, samples)
        self.rec.decode_stream(s)
        return clean(s.result.text)

    def _work(self):
        try:
            self._load()
            self.decode(np.zeros(RATE, dtype="float32"))  # warm up
        except Exception as e:
            self.events.put(("error", str(e)))
            return
        self.events.put(("ready",))
        pending = np.zeros(0, dtype="float32")
        buf, speaking, next_partial = pending, False, 0

        def final(samples):
            self.events.put(("final", self.decode(samples)))

        while True:
            chunk = self.audio.get()
            if chunk is None:
                if speaking:
                    final(buf)
                self.vad.reset()
                pending = buf = np.zeros(0, dtype="float32")
                speaking = False
                continue
            pending = np.concatenate([pending, chunk])
            while len(pending) >= WINDOW:
                frame, pending = pending[:WINDOW], pending[WINDOW:]
                self.vad.accept_waveform(frame)
                buf = np.concatenate([buf, frame])
                now_speaking = self.vad.is_speech_detected()
                while not self.vad.empty():
                    self.vad.pop()
                if now_speaking:
                    if not speaking:
                        speaking, next_partial = True, 0
                    if len(buf) >= MAX_SEG:
                        cut = self._quiet_point(buf)
                        final(buf[:cut])
                        buf, next_partial = buf[cut:], 0
                elif speaking:
                    final(buf)
                    speaking, buf = False, buf[:0]
                else:
                    buf = buf[-PRE_ROLL:]
            # Preview text while the person is still talking; skipped if the PC is behind.
            if speaking and len(buf) >= next_partial and self.audio.qsize() < 10:
                t = time.monotonic()
                text = self.decode(buf)
                took = time.monotonic() - t
                if text:
                    self.events.put(("partial", text.rstrip("。")))  # not finished yet
                next_partial = len(buf) + int(max(0.35, 2 * took) * RATE)

    @staticmethod
    def _quiet_point(buf):
        step = RATE // 20
        start = len(buf) - TAIL
        power = [float(np.square(buf[i:i + 2 * step]).mean())
                 for i in range(start, len(buf) - 2 * step, step)]
        return start + int(np.argmin(power)) * step + step
