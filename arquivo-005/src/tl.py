"""LOIRA DO BANHEIRO previews: timelines (segments of the narration placed with gaps), word cues, captions, SRT.

One long narration take per preview is cut at sentence boundaries and re-spaced so the picture has
room to breathe (the fall, the title, the run). Times are absolute seconds in the preview.
"""
import json
import os

from PIL import ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TAKES = json.load(open(os.path.join(ROOT, "audio/narracao/takes.json"), encoding="utf-8"))["takes"]
FPS = 30
CAP_FONT = "/home/user/kaomei/stickman-video-director/skills/directing-stickman-videos/assets/fonts/Anton.ttf"
CAP_SIZE = 74
CAP_MAXW = 880
END_HOLD = 3.4
PRE = 0.9

# (take, first word, last word, gap before)
SEGS = {
    "pov": [("pov", 0, 13, 0.45), ("pov", 14, 16, 2.6), ("pov", 17, 30, 0.35), ("pov", 31, 35, 0.45), ("pov", 36, 39, 0.3), ("pov", 40, 41, 0.45),
            ("pov", 42, 47, 0.45), ("pov", 48, 50, 0.45), ("pov", 51, 53, 0.35), ("chama", 0, 2, 0.7), ("chama", 3, 5, 0.75), ("chama", 6, 8, 0.8),
            ("pov", 54, 54, 1.5), ("pov", 55, 58, 0.5), ("pov", 59, 62, 0.6), ("pov", 63, 70, 0.3), ("pov", 71, 72, 0.7), ("pov", 73, 73, 0.55),
            ("pov", 74, 78, 0.6), ("pov", 79, 85, 0.5), ("loira", 0, 2, 1.2), ("pov", 86, 92, 0.9), ("pov", 93, 97, 0.4), ("pov", 98, 102, 0.3), ("pov", 103, 108, 0.5)],
    "cls": [("cls", 0, 10, 0.45), ("cls", 11, 14, 2.6), ("cls", 15, 21, 0.4), ("cls", 22, 30, 0.55), ("cls", 31, 38, 1.7), ("cls", 39, 45, 0.7), ("cls", 46, 58, 0.4),
            ("cls", 59, 66, 0.45), ("cls", 67, 70, 0.7), ("cls", 71, 72, 0.3), ("cls", 73, 77, 0.35), ("cls", 78, 84, 0.6), ("cls", 85, 85, 0.45), ("cls", 86, 86, 0.4),
            ("cls", 87, 91, 0.7), ("cls", 92, 92, 0.75), ("cls", 93, 95, 0.4), ("cls", 96, 96, 0.75), ("cls", 97, 98, 0.4), ("cls", 99, 100, 0.6), ("loira", 3, 4, 0.9),
            ("cls", 101, 104, 1.1), ("cls", 105, 105, 0.5), ("cls", 106, 107, 0.9), ("cls", 108, 113, 0.4), ("cls", 114, 118, 0.3), ("cls", 119, 124, 0.5)],
}
TEMPO = {"pov": 1.0, "cls": 1.0, "chama": 1.0, "loira": 1.0}
MAIN = {}
DOOR = {"pov": "loira", "cls": "loira"}


def is_char(take):
    return take in ("chama", "loira")


_cf = ImageFont.truetype(CAP_FONT, CAP_SIZE)


class Timeline:
    def __init__(self, kind):
        self.kind = kind
        self.main = MAIN.get(kind, kind)
        self.segs = []          # dicts: take, a (audio start s), b (audio end s), t (placement), tempo
        self.W = {}             # (take, i) -> (start, end) absolute
        t = 0.0
        for take, i0, i1, gap in SEGS[kind]:
            ws = TAKES[take]["words"]
            tempo = TEMPO[take]
            a = max(0.0, ws[i0]["start"] - 0.05)
            b = ws[i1]["end"] + 0.12
            if i1 + 1 < len(ws):
                b = min(b, ws[i1 + 1]["start"] - 0.02)
            t += gap
            self.segs.append({"take": take, "a": a, "b": b, "t": t, "tempo": tempo, "i0": i0, "i1": i1,
                              "kind": "door" if is_char(take) else "narr"})
            for i in range(i0, i1 + 1):
                self.W[(take, i)] = (t + (ws[i]["start"] - a) / tempo, t + (ws[i]["end"] - a) / tempo)
            t += (b - a) / tempo
        self.end_voice = t
        self.DURATION = round(t + END_HOLD, 2)
        self.chunks = self._chunks()

    def w(self, i, take=None):
        return self.W[(take or self.main, i)][0]

    def we(self, i, take=None):
        return self.W[(take or self.main, i)][1]

    def door(self, i):
        return self.W[(DOOR[self.kind], i)][0]

    # ---- captions
    def _chunks(self):
        chunks = []
        for sg in self.segs:
            take = sg["take"]
            ws = TAKES[take]["words"]
            cur = []
            for i in range(sg["i0"], sg["i1"] + 1):
                txt = ws[i]["text"].upper()
                if cur:
                    cand = " ".join(x["text"] for x in cur + [{"text": txt}])
                    prev = ws[i - 1]
                    gap = (ws[i]["start"] - prev["end"]) / sg["tempo"]
                    if len(cur) >= 3 or _cf.getlength(cand) + 12 > CAP_MAXW or prev["text"][-1] in ".,?!:" or gap > 0.45:
                        chunks.append((cur, sg["kind"]))
                        cur = []
                s, e = self.W[(take, i)]
                cur.append({"text": txt, "start": s, "end": e, "take": take})
            if cur:
                chunks.append((cur, sg["kind"]))
        out = []
        for j, (c, kind) in enumerate(chunks):
            t0 = c[0]["start"] - 0.06
            nxt = chunks[j + 1][0][0]["start"] - 0.06 if j + 1 < len(chunks) else 1e9
            out.append({"t0": t0, "t1": min(nxt, c[-1]["end"] + 0.5), "words": c, "kind": kind})
        return out

    def chunk_at(self, t):
        for c in self.chunks:
            if c["t0"] <= t < c["t1"]:
                return c
        return None

    def write_srt(self, path):
        def ts(x):
            ms = int(round(x * 1000))
            return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)
        lines = []
        for sg in self.segs:
            ws = TAKES[sg["take"]]["words"]
            cur = []
            for i in range(sg["i0"], sg["i1"] + 1):
                cur.append(i)
                if ws[i]["text"][-1] in ".?!:" or i == sg["i1"]:
                    txt = " ".join(ws[k]["text"] for k in cur)
                    if sg["kind"] == "door":
                        txt = "— " + txt
                    lines.append((self.W[(sg["take"], cur[0])][0] - 0.05, self.W[(sg["take"], cur[-1])][1] + 0.35, txt))
                    cur = []
        with open(path, "w", encoding="utf-8") as fh:
            for n, (a, b, s) in enumerate(lines, 1):
                if n < len(lines):
                    b = min(b, lines[n][0] - 0.02)
                fh.write("%d\n%s --> %s\n%s\n\n" % (n, ts(a), ts(b), s))


if __name__ == "__main__":
    for k in ("pov", "cls"):
        T = Timeline(k)
        print(k, "duration", T.DURATION, "voice ends", round(T.end_voice, 2), "chunks", len(T.chunks))
        for sg in T.segs:
            print("   %-10s %3d-%3d at %6.2f" % (sg["take"], sg["i0"], sg["i1"], sg["t"]))
