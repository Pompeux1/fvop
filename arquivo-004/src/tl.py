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
    # PARTE 2 (the dark corridor won): the call (flash-forward), the vote, the run into the dark, the title,
    # your voice begging you to come back, the door opening, the torch at 3%, the hum stops, the peeling walls,
    # the steps that keep your rhythm, the figure in the doorway, the X's, NÃO ATENDE, 1%, black, the call, the choice
    "p2": [("p2_a", 0, 16, PRE), ("p2_a", 17, 22, 0.7), ("p2_a", 23, 29, 0.6), ("p2_a", 30, 37, 3.6), ("volta", 0, 4, 0.3),
           ("p2_a", 38, 39, 0.8), ("p2_a", 40, 45, 1.0), ("p2_a", 46, 50, 1.5), ("p2_a", 51, 59, 0.6), ("p2_a", 60, 70, 1.0),
           ("p2_a", 71, 74, 1.5), ("p2_b", 0, 12, 1.2), ("p2_b", 13, 24, 0.8), ("p2_b", 25, 26, 0.8), ("p2_b", 27, 29, 1.1),
           ("p2_b", 30, 35, 1.2), ("p2_b", 36, 52, 1.1), ("p2_b", 53, 60, 1.0), ("p2_b", 61, 66, 1.2), ("p2_b", 67, 73, 0.4),
           ("p2_b", 74, 84, 0.5), ("p2_b", 85, 91, 1.0), ("p2_c", 0, 9, 1.4), ("p2_c", 10, 11, 0.6), ("p2_c", 12, 16, 1.4),
           ("p2_c", 17, 20, 0.5), ("p2_c", 21, 22, 1.2), ("p2_c", 23, 37, 1.0), ("p2_c", 38, 41, 1.6), ("p2_c", 42, 50, 1.0),
           ("p2_c", 51, 66, 1.4), ("p2_c", 67, 87, 1.0)],
    # PARTE 3 (the likes won again: you answer): the vote, the title, the hum on the line, your own shout from Part 1;
    # the call timer runs backwards; you hear yourself do it all again: the room, the X, the lights, the run; you shout
    # what the voice behind the door shouted; he takes the dark, like you; the steps behind his steps; ten seconds;
    # somebody else speaks; the call drops, the whisper, the choice
    "p3": [("p3_a", 0, 1, 1.5), ("p3_a", 2, 4, 0.7), ("p3_a", 5, 13, 4.2), ("p3_a", 14, 16, 1.0), ("p3_a", 17, 20, 0.9),
           ("grito", 0, 3, 0.6), ("p3_a", 21, 24, 1.1), ("p3_a", 25, 34, 0.5), ("p3_a", 35, 42, 0.9),
           ("p3_b", 0, 6, 0.8), ("p3_b", 7, 15, 0.4), ("p3_b", 16, 20, 1.4), ("p3_b", 21, 32, 0.9), ("p3_b", 33, 40, 0.8),
           ("p3_b", 41, 50, 0.9), ("p3_b", 51, 63, 1.5), ("p3_b", 64, 74, 0.7), ("porta_pov", 0, 6, 0.35), ("p3_b", 75, 81, 1.1),
           ("p3_a", 43, 45, 0.9), ("volta", 0, 4, 0.35), ("p3_a", 46, 50, 1.0), ("p3_a", 51, 59, 0.5), ("p3_a", 60, 63, 0.7),
           ("p3_c", 0, 10, 1.4), ("p3_c", 11, 16, 0.8), ("p3_c", 17, 24, 1.1), ("p3_c", 25, 33, 1.3), ("p3_c", 34, 41, 0.9),
           ("p3_c", 42, 43, 1.1), ("p3_c", 44, 53, 0.5), ("obrigado", 0, 8, 0.8), ("p3_a", 64, 69, 0.8),
           ("p3_a", 70, 78, 0.9), ("sussurro", 0, 3, 0.7), ("p3_a", 79, 101, 4.1)],
    # PARTE FINAL: only one gets out. The whisper, the run back to the door, the X's were a tally, the light on its face,
    # your hoodie, your badge, its hand on the handle; the stockroom, 02:41; the phone rings; the hand is not yours
    "p4": [("p4_a", 0, 4, 0.7), ("p4_a", 5, 8, 0.5), ("p4_a", 9, 10, 2.7), ("p4_a", 11, 17, 0.4), ("p4_a", 18, 24, 0.35),
           ("sussurro", 0, 3, 0.5), ("p4_a", 25, 26, 0.6), ("p4_a", 27, 37, 0.9), ("p4_a", 38, 43, 0.3), ("p4_a", 44, 50, 0.7),
           ("p4_a", 51, 59, 0.35), ("p4_a", 60, 65, 0.8), ("p4_a", 66, 70, 0.3), ("p4_a", 71, 75, 0.6), ("p4_a", 76, 83, 0.4),
           ("p4_a", 84, 96, 0.5), ("p4_b", 0, 4, 1.2), ("p4_b", 5, 11, 0.6), ("p4_b", 12, 16, 0.8), ("p4_b", 17, 22, 0.5),
           ("p4_b", 23, 30, 1.1), ("p4_b", 31, 39, 0.4), ("p4_b", 40, 49, 0.6), ("p4_b", 50, 59, 0.6), ("p4_b", 60, 66, 0.8),
           ("p4_b", 67, 76, 0.5), ("so_um", 0, 2, 0.8), ("p4_b", 77, 89, 0.9), ("p4_b", 90, 93, 0.5), ("p4_b", 94, 99, 0.5),
           ("p4_c", 0, 6, 1.9), ("p4_c", 7, 12, 0.4), ("p4_c", 13, 20, 0.6), ("p4_c", 21, 25, 0.35), ("p4_c", 26, 28, 0.6),
           ("p4_c", 29, 32, 1.3), ("p4_c", 33, 37, 0.7), ("p4_c", 38, 39, 0.5), ("grito", 0, 3, 0.8), ("p4_c", 40, 46, 0.8),
           ("p4_c", 47, 58, 0.8), ("p4_c", 59, 61, 1.1), ("p4_c", 62, 65, 0.8), ("p4_c", 66, 66, 1.9), ("p4_c", 67, 76, 0.5)],
}
TEMPO = {"pov": 1.04, "cls": 1.04, "porta_pov": 1.0, "porta_cls": 1.0, "full_a": 1.04, "full_b": 1.04, "full_c": 1.04,
         "grito": 1.0, "p2_a": 1.0, "p2_b": 1.0, "p2_c": 1.0, "volta": 1.0, "p3_a": 1.0, "p3_b": 1.0, "p3_c": 1.0,
         "sussurro": 1.0, "obrigado": 1.0, "p4_a": 1.0, "p4_b": 1.0, "p4_c": 1.0, "so_um": 1.0}
MAIN = {"full": "full_a", "p2": "p2_a", "p3": "p3_a", "p4": "p4_a"}
DOOR = {"pov": "porta_pov", "cls": "porta_cls", "full": "porta_pov", "p2": "volta", "p3": "volta", "p4": "grito"}


def is_char(take):
    return take.startswith("porta") or take in ("grito", "volta", "sussurro", "obrigado", "so_um")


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
    for k in ("pov", "cls", "full", "p2", "p3", "p4"):
        T = Timeline(k)
        print(k, "duration", T.DURATION, "voice ends", round(T.end_voice, 2), "chunks", len(T.chunks))
        for sg in T.segs:
            print("   %-10s %3d-%3d at %6.2f" % (sg["take"], sg["i0"], sg["i1"], sg["t"]))
