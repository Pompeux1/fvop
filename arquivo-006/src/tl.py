"""MAE D'AGUA: timelines (segments of the narration placed with gaps), word cues, captions, SRT.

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
END_HOLD = 2.2
PRE = 0.9

GAP1 = 0.1100            # set below: what follows the hours stays exactly where it was
# (take, first word, last word, gap before)
SEGS = {"regras": [
    ("regras", 0, 8, 0.35), ("regras", 9, 17, 0.45),
    ("regras", 18, 23, 2.3), ("regras", 24, 29, 0.35),
    ("regras", 30, 31, 0.7), ("horas", 8, 14, 0.27), ("horas", 15, 18, 0.10), ("regras", 44, 52, GAP1),
    ("regras", 53, 54, 0.65), ("regras", 55, 62, 0.35), ("avo", 0, 6, 0.45), ("avo", 7, 11, 0.20),
    ("regras", 63, 64, 0.7), ("regras", 65, 68, 0.35), ("regras", 69, 71, 0.8), ("regras", 72, 75, 0.30),
    ("regras", 76, 77, 0.65), ("regras", 78, 82, 0.35), ("regras", 83, 87, 0.5),
    ("regras", 88, 89, 0.65), ("regras", 90, 96, 0.35), ("regras", 97, 98, 0.35), ("regras", 99, 103, 0.55), ("regras", 104, 107, 0.45),
    ("regras", 108, 112, 0.7), ("regras", 113, 120, 0.45),
    ("regras", 121, 122, 0.75), ("regras", 123, 127, 0.35), ("mae", 0, 0, 0.55), ("mae", 1, 4, 0.3), ("regras", 128, 129, 0.6),
    ("regras", 130, 132, 0.8), ("regras", 133, 140, 0.65), ("regras", 141, 142, 0.8), ("regras", 143, 144, 0.25)]}
HEADS = {("regras", i): n for n, i in enumerate((30, 53, 63, 76, 88, 121), 1)}      # "Regra um.": shown as a figure, not as a caption
TEMPO = {k: 1.0 for k in ("regras", "avo", "mae", "horas")}
MAIN = {}
DOOR = {"regras": "mae"}


def is_char(take):
    return take in ("avo", "mae")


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
            if (take, sg["i0"]) in HEADS:
                continue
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
    for k in SEGS:
        T = Timeline(k)
        print(k, "duration", T.DURATION, "voice ends", round(T.end_voice, 2), "chunks", len(T.chunks))
        for sg in T.segs:
            print("   %-10s %3d-%3d at %6.2f" % (sg["take"], sg["i0"], sg["i1"], sg["t"]))
