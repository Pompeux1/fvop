"""ARQUIVO 002 — O CURUPIRA: narration/dialogue placement, shots and caption cues.

Absolute times are video seconds. Takes and word timings: audio/narracao/takes.json
(ElevenLabs alignment of the delivered takes; direction tags removed).
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TAKES = json.load(open(os.path.join(ROOT, "audio/narracao/takes.json"), encoding="utf-8"))["takes"]

# narr = narrator, h1/h2 = hunters, cur = Curupira (whisper)
NARRATION = [
    {"take": "s01", "start": 1.00, "kind": "narr"},
    {"take": "s02", "start": 11.00, "kind": "narr"},
    {"take": "s03", "start": 22.40, "kind": "narr"},
    {"take": "s04", "start": 32.80, "kind": "narr"},
    {"take": "s05", "start": 45.40, "kind": "narr"},
    {"take": "s06", "start": 55.80, "kind": "narr"},
    {"take": "s07", "start": 63.40, "kind": "narr"},
    {"take": "d08a", "start": 70.60, "kind": "h1"},
    {"take": "d08b", "start": 73.40, "kind": "h2"},
    {"take": "d08c", "start": 77.60, "kind": "cur"},
    {"take": "s09", "start": 81.20, "kind": "narr"},
    {"take": "s10", "start": 94.60, "kind": "narr"},
    {"take": "s11", "start": 107.00, "kind": "narr"},
]

# caption groups (word index ranges, inclusive) — phrase-led, single line
CUE_GROUPS = {
    "s01": [(0, 4), (5, 9), (10, 11), (12, 16), (17, 20), (21, 22)],
    "s02": [(0, 4), (5, 9), (10, 14), (15, 17), (18, 20), (21, 24), (25, 26)],
    "s03": [(0, 0), (1, 3), (4, 5), (6, 11), (12, 16), (17, 18), (19, 21)],
    "s04": [(0, 3), (4, 7), (8, 13), (14, 17), (18, 21), (22, 23), (24, 28)],
    "s05": [(0, 1), (2, 4), (5, 7), (8, 11), (12, 13), (14, 17), (18, 21)],
    "s06": [(0, 1), (2, 3), (4, 6), (7, 9), (10, 14)],
    "s07": [(0, 2), (3, 6), (7, 9), (10, 13)],
    "d08a": [(0, 5)],
    "d08b": [(0, 0), (1, 6)],
    "d08c": [(0, 1), (2, 3)],
    "s09": [(0, 3), (4, 5), (6, 9), (10, 12), (13, 16), (17, 19), (20, 21), (22, 23), (24, 26)],
    "s10": [(0, 3), (4, 6), (7, 10), (11, 14), (15, 17), (18, 20), (21, 24), (25, 27)],
    "s11": [(0, 2), (3, 5), (6, 8), (9, 13), (14, 15), (16, 19), (20, 24)],
}
# spoken numbers shown as figures in the captions
TEXT_FIX = {("s02", 0): "EM 1560,"}

SHOTS = [
    {"id": "a01-sem-sinal", "start": 0.00, "end": 1.00},
    {"id": "a01-pegadas", "start": 1.00, "end": 10.80},
    {"id": "a02-carta", "start": 10.80, "end": 22.00},
    {"id": "a03-ficha", "start": 22.00, "end": 27.60},
    {"id": "a03-rastro", "start": 27.60, "end": 32.40},
    {"id": "a04-caca", "start": 32.40, "end": 37.80},
    {"id": "a04-circulos", "start": 37.80, "end": 44.60},
    {"id": "a05-entrada", "start": 44.60, "end": 55.40},
    {"id": "a06-barro", "start": 55.40, "end": 63.00},
    {"id": "a07-arvore", "start": 63.00, "end": 70.40},
    {"id": "a08-dialogo", "start": 70.40, "end": 80.60},
    {"id": "a09-assobio", "start": 80.60, "end": 87.40},
    {"id": "a09-calcanhar", "start": 87.40, "end": 93.40},
    {"id": "a09-silencio", "start": 93.40, "end": 94.40},
    {"id": "a10-volta", "start": 94.40, "end": 100.40},
    {"id": "a10-sobrevivente", "start": 100.40, "end": 106.40},
    {"id": "a11-desaparecidos", "start": 106.40, "end": 110.20},
    {"id": "a11-oferenda", "start": 110.20, "end": 117.60},
    {"id": "a12-encerrado", "start": 117.60, "end": 123.00},
]
DURATION = 123.0
FPS = 30


def item(take):
    return next(n for n in NARRATION if n["take"] == take)


def word_abs(take, i):
    n = item(take)
    w = TAKES[take]["words"][i]
    return n["start"] + w[1], n["start"] + w[2]


def build_cues():
    cues = []
    for n in NARRATION:
        take = n["take"]
        words = TAKES[take]["words"]
        groups = CUE_GROUPS[take]
        for gi, (a, b) in enumerate(groups):
            ws = [w[0] for w in words[a:b + 1]]
            if (take, a) in TEXT_FIX:
                text = TEXT_FIX[(take, a)]
            else:
                text = " ".join(ws).upper()
            if n["kind"] != "narr" and gi == 0:
                text = "— " + text
            start = n["start"] + words[a][1] - 0.04
            if gi + 1 < len(groups):
                end = n["start"] + words[groups[gi + 1][0]][1] - 0.06
            else:
                end = n["start"] + words[b][2] + 0.45
            end = min(end, n["start"] + words[b][2] + 0.9)
            cues.append({"start": round(start, 3), "end": round(end, 3), "text": text, "kind": n["kind"]})
    cues.sort(key=lambda c: c["start"])
    for i in range(len(cues) - 1):
        cues[i]["end"] = min(cues[i]["end"], cues[i + 1]["start"] - 0.02)
    return cues


CUES = build_cues()


def write_srt(path, t0=0.0, t1=None):
    def ts(x):
        ms = int(round(x * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    with open(path, "w", encoding="utf-8") as f:
        i = 0
        for c in CUES:
            if t1 is not None and c["start"] >= t1:
                continue
            i += 1
            f.write(f"{i}\n{ts(c['start'] - t0)} --> {ts(min(c['end'], t1 or 1e9) - t0)}\n{c['text']}\n\n")


if __name__ == "__main__":
    from PIL import ImageFont
    f = ImageFont.truetype("/home/user/kaomei/stickman-video-director/skills/directing-stickman-videos/assets/fonts/NotoSans.ttf", 54)
    f.set_variation_by_axes([600, 100])
    for c in CUES:
        w = f.getlength(c["text"])
        print(f"{c['start']:7.2f} {c['end']:7.2f} {int(w):4d}{' !!' if w > 880 else ''}  {c['text']}")
