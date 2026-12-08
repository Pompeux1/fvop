"""ARQUIVO 001 — O CORPO-SECO: narration placement and semantic caption cues.

Absolute times are video seconds. Narration takes and their word timings come from
audio/narracao/takes.json (ElevenLabs word alignment of the exact delivered takes).
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TAKES = json.load(open(os.path.join(ROOT, "audio/narracao/takes.json"), encoding="utf-8"))["takes"]

# Where each narration take starts on the master timeline (seconds).
NARRATION = [
    {"take": "s01", "start": 1.00},
    {"take": "s02", "start": 11.20},
]

# Semantic caption groups: word-index ranges per take (single-line B3 captions).
CUE_GROUPS = {
    "s01": [(0, 4), (5, 8), (9, 11), (12, 13), (14, 17), (18, 19)],
    "s02": [(0, 3), (4, 5), (6, 8), (9, 13), (14, 17), (18, 20)],
}

# Shot list (absolute seconds).
SHOTS = [
    {"id": "s01a-sem-sinal", "start": 0.00, "end": 1.00},
    {"id": "s01b-arquivo", "start": 1.00, "end": 10.80},
    {"id": "s02a-estrada", "start": 10.80, "end": 13.40},
    {"id": "s02b-cabine", "start": 13.40, "end": 15.60},
    {"id": "s02c-estrada", "start": 15.60, "end": 19.60},
    {"id": "s03-transicao", "start": 19.60, "end": 20.00},
]
DURATION = 20.0


def word_abs(take, i):
    n = next(n for n in NARRATION if n["take"] == take)
    w = TAKES[take]["words"][i]
    return n["start"] + w[1], n["start"] + w[2]


def build_cues():
    cues = []
    for n in NARRATION:
        take = n["take"]
        words = TAKES[take]["words"]
        groups = CUE_GROUPS[take]
        for gi, (a, b) in enumerate(groups):
            text = " ".join(w[0] for w in words[a:b + 1]).upper()
            start = n["start"] + words[a][1] - 0.04
            if gi + 1 < len(groups):
                end = n["start"] + words[groups[gi + 1][0]][1] - 0.06
            else:
                end = n["start"] + words[b][2] + 0.45
            # never hold a caption across a long silence
            end = min(end, n["start"] + words[b][2] + 0.9)
            cues.append({"start": round(start, 3), "end": round(end, 3), "text": text})
    return cues


CUES = build_cues()


def write_srt(path):
    def ts(x):
        ms = int(round(x * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    with open(path, "w", encoding="utf-8") as f:
        for i, c in enumerate(CUES, 1):
            f.write(f"{i}\n{ts(c['start'])} --> {ts(c['end'])}\n{c['text']}\n\n")


if __name__ == "__main__":
    for c in CUES:
        print(c)
