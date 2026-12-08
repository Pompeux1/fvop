"""ARQUIVO 001 — O CORPO-SECO: narration/dialogue placement, shots and semantic caption cues.

Absolute times are video seconds. Takes and word timings: audio/narracao/takes.json
(ElevenLabs alignment of the exact delivered takes, one documented correction for s01).
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TAKES = json.load(open(os.path.join(ROOT, "audio/narracao/takes.json"), encoding="utf-8"))["takes"]

# take, start (s), kind: narr = narrator, cs = Corpo-Seco, drv = driver, radio = Corpo-Seco through the radio
NARRATION = [
    {"take": "s01", "start": 1.00, "kind": "narr"},
    {"take": "s02", "start": 11.20, "kind": "narr"},
    {"take": "s03", "start": 20.10, "kind": "narr"},
    {"take": "s04", "start": 30.90, "kind": "narr"},
    {"take": "s05", "start": 45.40, "kind": "narr"},
    {"take": "s06", "start": 56.20, "kind": "narr"},
    {"take": "s07", "start": 69.20, "kind": "narr"},
    {"take": "d08a", "start": 84.40, "kind": "cs"},
    {"take": "d08b", "start": 88.20, "kind": "drv"},
    {"take": "d08c", "start": 91.20, "kind": "cs"},
    {"take": "s09", "start": 95.40, "kind": "narr"},
    {"take": "s10", "start": 107.90, "kind": "narr"},
    {"take": "r11", "start": 120.80, "kind": "radio"},
    {"take": "s11", "start": 126.40, "kind": "narr"},
]

# Approved preview caption groups are kept exactly; later takes are grouped automatically
# at spoken/punctuation boundaries within the single-line width.
CUE_GROUPS = {
    "s01": [(0, 4), (5, 8), (9, 11), (12, 13), (14, 17), (18, 19)],
    "s02": [(0, 3), (4, 5), (6, 8), (9, 13), (14, 17), (18, 20)],
    "s03": [(0, 2), (3, 5), (6, 7), (8, 11), (12, 12), (13, 15), (16, 19), (20, 22)],
    "s04": [(0, 1), (2, 3), (4, 7), (8, 10), (11, 12), (13, 16), (17, 18), (19, 21), (22, 25)],
    "s05": [(0, 1), (2, 4), (5, 8), (9, 11), (12, 13), (14, 16), (17, 20)],
    "s06": [(0, 2), (3, 4), (5, 7), (8, 9), (10, 13), (14, 15), (16, 20), (21, 22), (23, 25)],
    "s07": [(0, 3), (4, 5), (6, 8), (9, 11), (12, 13), (14, 16), (17, 20), (21, 22)],
    "d08a": [(0, 0), (1, 3)],
    "d08b": [(0, 4)],
    "d08c": [(0, 1), (2, 5)],
    "s09": [(0, 1), (2, 3), (4, 6), (7, 8), (9, 12), (13, 14), (15, 18), (19, 20), (21, 22)],
    "s10": [(0, 2), (3, 3), (4, 7), (8, 12), (13, 17), (18, 23)],
    "r11": [(0, 0), (1, 1), (2, 2)],
    "s11": [(0, 3), (4, 5), (6, 8), (9, 11), (12, 14), (15, 18)],
}

SHOTS = [
    {"id": "s01a-sem-sinal", "start": 0.00, "end": 1.00},
    {"id": "s01b-arquivo", "start": 1.00, "end": 10.80},
    {"id": "s02a-estrada", "start": 10.80, "end": 13.40},
    {"id": "s02b-cabine", "start": 13.40, "end": 15.60},
    {"id": "s02c-estrada", "start": 15.60, "end": 19.60},
    {"id": "s03a-quarto", "start": 19.60, "end": 28.40},
    {"id": "s03b-rede", "start": 28.40, "end": 30.30},
    {"id": "s04-abandono", "start": 30.30, "end": 44.20},
    {"id": "s05a-levanta", "start": 44.20, "end": 47.80},
    {"id": "s05b-figura", "start": 47.80, "end": 55.40},
    {"id": "s06-protocolo", "start": 55.40, "end": 68.60},
    {"id": "s07a-cabine", "start": 68.60, "end": 71.40},
    {"id": "s07b-acostamento", "start": 71.40, "end": 77.20},
    {"id": "s07c-janela", "start": 77.20, "end": 81.40},
    {"id": "s08a-rosto", "start": 81.40, "end": 82.60},
    {"id": "s08b-vidro", "start": 82.60, "end": 83.70},
    {"id": "s08c-banco", "start": 83.70, "end": 95.00},
    {"id": "s09a-banco", "start": 95.00, "end": 103.40},
    {"id": "s09b-radio", "start": 103.40, "end": 106.40},
    {"id": "s09c-silencio", "start": 106.40, "end": 107.40},
    {"id": "s10a-banco", "start": 107.40, "end": 113.80},
    {"id": "s10b-vidro", "start": 113.80, "end": 117.60},
    {"id": "s11a-amanhecer", "start": 117.60, "end": 120.40},
    {"id": "s11b-radio", "start": 120.40, "end": 125.90},
    {"id": "s11c-silhueta", "start": 125.90, "end": 134.90},
    {"id": "s11d-encerrado", "start": 134.90, "end": 139.50},
]
DURATION = 139.5
FPS = 30


def item(take):
    return next(n for n in NARRATION if n["take"] == take)


def word_abs(take, i):
    n = item(take)
    w = TAKES[take]["words"][i]
    return n["start"] + w[1], n["start"] + w[2]


def _auto_groups(words, max_px=840, size=54):
    from PIL import ImageFont
    f = ImageFont.truetype("/home/user/kaomei/stickman-video-director/skills/directing-stickman-videos/assets/fonts/NotoSans.ttf", size)
    f.set_variation_by_axes([600, 100])
    groups, a = [], 0
    for i in range(len(words)):
        txt = " ".join(w[0] for w in words[a:i + 1]).upper()
        if f.getlength(txt) > max_px and i > a:
            groups.append((a, i - 1))
            a = i
            continue
        end_punct = words[i][0][-1] in ".,:?!" or words[i][0].endswith("...")
        n_words = i - a + 1
        if end_punct and (n_words >= 2 or i == len(words) - 1) and i + 1 < len(words):
            # break at punctuation unless the remainder would be a lone short word
            groups.append((a, i))
            a = i + 1
    if a < len(words):
        groups.append((a, len(words) - 1))
    return groups


def build_cues():
    cues = []
    for n in NARRATION:
        take = n["take"]
        words = TAKES[take]["words"]
        groups = CUE_GROUPS.get(take) or _auto_groups(words)
        for gi, (a, b) in enumerate(groups):
            text = " ".join(w[0] for w in words[a:b + 1]).upper()
            if n["kind"] in ("cs", "drv") and gi == 0:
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
    for c in CUES:
        print(f"{c['start']:7.2f} {c['end']:7.2f}  {c['text']}")
