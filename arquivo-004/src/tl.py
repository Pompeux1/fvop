"""BACKROOMS previews: timelines (segments of the narration placed with gaps), word cues, captions, SRT.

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
END_HOLD = 4.2
PRE = 0.9

# (take, first word, last word, gap before)
SEGS = {
    "pov": [("pov", 0, 13, PRE), ("pov", 14, 38, 1.6), ("pov", 39, 77, 0.9), ("pov", 78, 95, 1.1),
            ("pov", 96, 112, 0.45), ("pov", 113, 137, 1.4), ("porta_pov", 0, 6, 0.35), ("pov", 138, 158, 0.5)],
    "cls": [("cls", 0, 4, PRE), ("cls", 5, 23, 0.45), ("cls", 24, 54, 1.6), ("cls", 55, 100, 0.9),
            ("cls", 101, 119, 1.1), ("cls", 120, 135, 0.45), ("cls", 136, 163, 1.4), ("porta_cls", 0, 6, 0.35),
            ("cls", 164, 183, 0.5)],
    # the complete episode (POV): hook, stockroom, the fall, the phone, the shout, the X, the legend, the echo,
    # the second X, the battery, the footprints, the lights, the run, the junction, the voice, the choice
    "full": [("full_a", 0, 10, PRE), ("full_a", 11, 29, 0.5), ("full_a", 30, 47, 2.6), ("full_a", 48, 69, 0.5),
             ("full_a", 70, 76, 0.6), ("full_a", 77, 93, 1.9), ("full_a", 94, 107, 0.9), ("grito", 0, 3, 1.3),
             ("full_b", 0, 9, 1.4), ("full_b", 10, 17, 1.6), ("full_b", 18, 32, 0.6), ("full_b", 33, 47, 1.0),
             ("full_b", 48, 79, 0.5), ("full_b", 80, 88, 1.2), ("full_b", 89, 95, 1.3), ("full_b", 96, 102, 2.0),
             ("full_b", 103, 112, 0.6), ("full_b", 113, 120, 0.5), ("full_c", 0, 6, 1.6), ("full_c", 7, 20, 0.6),
             ("full_c", 21, 37, 1.1), ("full_c", 38, 38, 0.3), ("full_c", 39, 63, 1.4), ("porta_pov", 0, 6, 0.35),
             ("full_c", 64, 70, 1.0), ("full_c", 71, 91, 0.9)],
}
TEMPO = {"pov": 1.04, "cls": 1.04, "porta_pov": 1.0, "porta_cls": 1.0, "full_a": 1.04, "full_b": 1.04, "full_c": 1.04,
         "grito": 1.0}
MAIN = {"full": "full_a"}
DOOR = {"pov": "porta_pov", "cls": "porta_cls", "full": "porta_pov"}


def is_char(take):
    return take.startswith("porta") or take == "grito"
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
    for k in ("pov", "cls", "full"):
        T = Timeline(k)
        print(k, "duration", T.DURATION, "voice ends", round(T.end_voice, 2), "chunks", len(T.chunks))
        for sg in T.segs:
            print("   %-10s %3d-%3d at %6.2f" % (sg["take"], sg["i0"], sg["i1"], sg["t"]))
