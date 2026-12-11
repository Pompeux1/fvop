"""SKINWALKER — timeline: narration placement, shot list and karaoke caption chunks.

All narration is played 5 % faster (ATEMPO, pitch kept) so the piece stays under 3 minutes;
word times from takes.json are scaled accordingly. Scenes cue their events with w(take, i).
"""
import json
import os

from PIL import ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TAKES = json.load(open(os.path.join(ROOT, "audio/narracao/takes.json"), encoding="utf-8"))["takes"]
ATEMPO = 1.05
FPS = 30
CAP_FONT = "/home/user/kaomei/stickman-video-director/skills/directing-stickman-videos/assets/fonts/Anton.ttf"
CAP_SIZE = 74
CAP_MAXW = 880

# (take, gap before it in output seconds, kind). Gaps are measured from the previous take's last word.
ORDER = [
    ("n01", 0.9, "narr"), ("n02", 0.45, "narr"), ("n03", 0.45, "narr"), ("n04", 0.5, "narr"), ("n05", 0.6, "narr"),
    ("n06", 3.4, "narr"),                                    # the gap holds the SKINWALKER title
    ("n07", 0.4, "narr"), ("d07", 0.45, "old"), ("n08", 0.6, "narr"), ("n09", 0.5, "narr"),
    ("d09", 0.45, "mom"), ("n10", 0.5, "narr"),
    ("n11", 0.9, "narr"), ("n12", 0.4, "narr"), ("n13", 0.4, "narr"),
    ("n14", 0.9, "narr"), ("n15", 0.4, "narr"), ("d15", 0.35, "whisper"), ("n16", 0.6, "narr"),
    ("n17", 1.0, "narr"), ("n18", 0.4, "narr"), ("n19", 0.5, "narr"), ("n20", 0.7, "narr"),
]
END_HOLD = 3.4

NARRATION = []
_t = 0.0
for _k, _gap, _kind in ORDER:
    _words = TAKES[_k]["words"]
    first = _words[0]["start"] / ATEMPO
    start = _t + _gap - first                    # so that the first WORD lands after the gap
    NARRATION.append({"take": _k, "start": round(start, 3), "kind": _kind})
    _t = start + _words[-1]["end"] / ATEMPO
DURATION = round(_t + END_HOLD, 2)
START = {it["take"]: it["start"] for it in NARRATION}
KIND = {it["take"]: it["kind"] for it in NARRATION}


def w(take, i):
    """Absolute start of word i of a take."""
    return START[take] + TAKES[take]["words"][i]["start"] / ATEMPO


def we(take, i):
    return START[take] + TAKES[take]["words"][i]["end"] / ATEMPO


def tend(take):
    return we(take, len(TAKES[take]["words"]) - 1)


# ----------------------------------------------------------------------------- shots
TITLE_IN = tend("n05") + 0.35
SHOTS = [
    ("h1-quarto", 0.0, w("n02", 0)),
    ("h2-porta", w("n02", 0), w("n03", 0)),
    ("h3-olhos", w("n03", 0), w("n03", 8)),
    ("h3-fingindo", w("n03", 8), w("n04", 0)),
    ("h4-focinho", w("n04", 0), w("n05", 0)),
    ("h5-pergunta", w("n05", 0), TITLE_IN),
    ("t-titulo", TITLE_IN, w("n06", 0) - 0.1),
    ("b1-rancho", w("n06", 0) - 0.1, w("n07", 0)),
    ("b2-vizinho", w("n07", 0), START["d07"] + 0.05),
    ("b3-aviso", START["d07"] + 0.05, w("n08", 0)),
    ("b4-silencio", w("n08", 0), w("n08", 15)),
    ("b5-janela", w("n08", 15), w("n09", 0)),
    ("b6-voz", w("n09", 0), w("n10", 0)),
    ("b7-telefone", w("n10", 0), w("n11", 0)),
    ("l1-nome", w("n11", 0), w("n12", 0)),
    ("l2-pele", w("n12", 0), w("n13", 0)),
    ("l3-voz-olhar", w("n13", 0), w("n14", 0)),
    ("c1-regras", w("n14", 0), w("n15", 0)),
    ("c2-passos", w("n15", 0), w("n15", 13)),
    ("c3-halito", w("n15", 13), w("n16", 0)),
    ("c4-amanhecer", w("n16", 0), w("n17", 0)),
    ("d1-unhas", w("n17", 0), w("n18", 0)),
    ("d2-pegadas", w("n18", 0), w("n19", 0)),
    ("d3-partida", w("n19", 0), w("n20", 0)),
    ("e1-porta", w("n20", 0), w("n20", 21)),
    ("e2-cama", w("n20", 21), tend("n20") + 0.9),
    ("e3-fim", tend("n20") + 0.9, DURATION + 1),
]
SHOTS = [{"id": a, "start": round(b, 3), "end": round(c, 3)} for a, b, c in SHOTS]


def shot_at(t):
    for s in SHOTS:
        if s["start"] <= t < s["end"]:
            return s
    return SHOTS[-1]


# ----------------------------------------------------------------------------- captions (karaoke chunks)
_cf = ImageFont.truetype(CAP_FONT, CAP_SIZE)


def cap_width(s):
    return _cf.getlength(s) + 2 * 6


def build_chunks():
    chunks = []
    for it in NARRATION:
        take = it["take"]
        words = TAKES[take]["words"]
        cur = []
        for i, wd in enumerate(words):
            txt = wd["text"].upper()
            if cur:
                cand = " ".join(x["text"] for x in cur + [{"text": txt}])
                prev = words[i - 1]
                gap = (wd["start"] - prev["end"]) / ATEMPO
                if len(cur) >= 3 or cap_width(cand) > CAP_MAXW or prev["text"][-1] in ".,?!:" or gap > 0.45:
                    chunks.append(cur)
                    cur = []
            cur.append({"text": txt, "start": w(take, i), "end": we(take, i), "take": take})
        if cur:
            chunks.append(cur)
    out = []
    for j, c in enumerate(chunks):
        t0 = c[0]["start"] - 0.06
        nxt = chunks[j + 1][0]["start"] - 0.06 if j + 1 < len(chunks) else 1e9
        t1 = min(nxt, c[-1]["end"] + 0.5)
        out.append({"t0": t0, "t1": t1, "words": c, "kind": KIND[c[0]["take"]]})
    return out


CHUNKS = build_chunks()


def chunk_at(t):
    for c in CHUNKS:
        if c["t0"] <= t < c["t1"]:
            return c
    return None


def write_srt(path):
    def ts(x):
        ms = int(round(x * 1000))
        return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)

    # sentence-level cues are friendlier in an .srt than 3-word chunks
    lines = []
    for it in NARRATION:
        take = it["take"]
        words = TAKES[take]["words"]
        cur = []
        for i, wd in enumerate(words):
            cur.append(i)
            if wd["text"][-1] in ".?!" or i == len(words) - 1 or len(cur) >= 9 and wd["text"][-1] == ",":
                txt = " ".join(words[k]["text"] for k in cur)
                if it["kind"] != "narr":
                    txt = "— " + txt
                lines.append((w(take, cur[0]) - 0.05, we(take, cur[-1]) + 0.35, txt))
                cur = []
    with open(path, "w", encoding="utf-8") as fh:
        for n, (a, b, s) in enumerate(lines, 1):
            if n < len(lines):
                b = min(b, lines[n][0] - 0.02)
            fh.write("%d\n%s --> %s\n%s\n\n" % (n, ts(a), ts(b), s))


if __name__ == "__main__":
    for it in NARRATION:
        print(it["take"], "%.2f" % it["start"], "end %.2f" % tend(it["take"]))
    print("DURATION", DURATION)
    for s in SHOTS:
        print("%-16s %7.2f %7.2f  (%.2f)" % (s["id"], s["start"], s["end"], s["end"] - s["start"]))
    print(len(CHUNKS), "chunks; widest", max(cap_width(" ".join(x["text"] for x in c["words"])) for c in CHUNKS))
