"""Text clean-up: Taiwan characters, English case, and the class word list."""
import re
from functools import lru_cache

from opencc import OpenCC
from pypinyin import Style, lazy_pinyin, pinyin

# s2tw converts characters only. s2twp would also swap vocabulary, and captions
# must show the words that were really said.
_cc = OpenCC("s2tw")


def english_case(text):
    """SenseVoice can write English in capitals; use normal sentence case."""
    if not re.search(r"[A-Z]{2}", text):
        return text
    out, cap = [], True
    for ch in text.lower():
        if cap and "a" <= ch <= "z":
            ch, cap = ch.upper(), False
        elif ch.isalnum():
            cap = False
        out.append(ch)
        if ch in ".?!。？！":
            cap = True
    return re.sub(r"\bi\b(?=$|[\s'’,.?!])", "I", "".join(out))


_MARKS = "？！。；：，、"   # strongest first


def tidy(text):
    """Drop the filler sound "呃" and keep one mark where several meet."""
    text = re.sub(r"(?<!打)呃+(?!逆)", "", text)      # keep 打呃 and 呃逆 (hiccup)
    text = re.sub(f"[{_MARKS}](?:\\s*[{_MARKS}])+",
                  lambda m: min(re.sub(r"\s", "", m[0]), key=_MARKS.index), text)
    return text.lstrip(_MARKS + " ").rstrip()


def clean(raw):
    text = tidy(english_case(_cc.convert(raw.strip())))
    # Noise often decodes to a lone punctuation mark.
    return text if any(c.isalnum() for c in text) else ""


@lru_cache(maxsize=20000)
def _loose(ch):
    """Every reading of one character, without tone and with merged sounds."""
    out = set()
    for p in pinyin(ch, style=Style.NORMAL, heteronym=True)[0]:
        # Often merged in Taiwan Mandarin: zh/z ch/c sh/s, -ing/-in, -eng/-en
        p = re.sub(r"^([zcs])h", r"\1", p)
        out.add(re.sub(r"(in|en)g$", r"\1", p))
    return frozenset(out)


def _exact(text):
    """One reading with tone per character, chosen from the whole sentence."""
    return lazy_pinyin(text, style=Style.TONE3, errors=lambda s: list(s))


class WordList:
    """Saved one entry per line: wrong=right, or only the correct word (matched by sound)."""

    def __init__(self, text=""):
        self.pairs, words = [], set()
        for wrong, right in self.parse(text):
            if wrong:
                self.pairs.append((wrong, right))
            # A corrected word of three or more characters also catches other spellings with the same sound.
            if self.by_sound(right, 3 if wrong else 2):
                words.add(right)
        self.words = sorted(words, key=lambda w: (-len(w), w))
        self.pairs.sort(key=lambda p: len(p[0]), reverse=True)

    @staticmethod
    def by_sound(word, least):
        return len(word) >= least and all("\u4e00" <= c <= "\u9fff" for c in word)

    @staticmethod
    def parse(text):
        """[(wrong or "", right), ...] from the saved text."""
        found = []
        for line in text.splitlines():
            line = line.strip().replace("＝", "=")
            if line and not line.startswith("#"):
                wrong, right = (p.strip() for p in line.split("=", 1)) if "=" in line else ("", line)
                if right:
                    found.append((wrong, right))
        return found

    @staticmethod
    def join(entries):
        return "\n".join(f"{w}={r}" if w else r for w, r in entries)

    def apply(self, text):
        for wrong, right in self.pairs:
            text = text.replace(wrong, right)
        locked = [False] * len(text)
        chars = list(text)
        for word in self.words:
            n = len(word)
            # Two-character words have many near-homophones: need the exact tones.
            if n == 2:
                want, have = _exact(word), _exact("".join(chars))
                same = lambda i: have[i:i + 2] == want
            else:
                sounds = [_loose(c) for c in word]
                same = lambda i: all("\u4e00" <= c <= "\u9fff" and _loose(c) & s
                                     for c, s in zip(chars[i:i + n], sounds))
            for i in range(len(chars) - n + 1):
                if not any(locked[i:i + n]) and same(i):
                    chars[i:i + n] = word
                    locked[i:i + n] = [True] * n
        return "".join(chars)
