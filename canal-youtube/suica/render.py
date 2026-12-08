"""Amostra: gancho do video 'Quanto custa viver na Suica?'.
Uso: python3 render.py narracao.mp3 saida.mp4
"""
import json, math, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

AUDIO, OUT = sys.argv[1], sys.argv[2]
PREVIEW = len(sys.argv) > 3  # renderiza so alguns frames em PNG
W, H, FPS = 1920, 1080, 30

F = "/usr/share/fonts/opentype/inter/"
def font(w, s): return ImageFont.truetype(F + f"Inter-{w}.otf", s)
def dfont(w, s): return ImageFont.truetype(F + f"InterDisplay-{w}.otf", s)

BG1, BG2 = (14, 18, 28), (24, 30, 46)
WHITE, GREY, DIM = (245, 246, 250), (150, 158, 176), (70, 78, 98)
RED, GREEN, GOLD = (220, 48, 40), (64, 190, 120), (240, 190, 70)

SENTENCES = [
    "Na Suíça, metade dos trabalhadores ganha mais de 7 mil francos por mês.",
    "Convertendo, isso dá cerca de 45 mil reais.",
    "É quase 28 vezes o salário mínimo do Brasil.",
    "Parece que todo mundo lá é rico.",
    "Mas o aluguel de um apartamento pequeno passa de 9 mil reais.",
    "O plano de saúde, obrigatório, custa quase 3 mil reais por pessoa.",
    "E um passe de ônibus em Zurique sai por mais de 500 reais por mês.",
    "Então… quanto sobra de verdade no fim do mês?",
    "Neste vídeo, a gente faz a conta de um mês inteiro na Suíça, item por item, com dados oficiais do governo suíço.",
    "E no final, eu mostro por que converter salário para reais é a pior forma de comparar dois países.",
]

# ---------- tempo: palavras com tempo exato (ElevenLabs) ----------
import os
WORDS = json.load(open(os.path.join(os.path.dirname(AUDIO), "words.json")))
def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "json", path], capture_output=True, text=True).stdout
    return float(json.loads(out)["format"]["duration"])
DUR = duration(AUDIO)
# agrupa as palavras por frase, na ordem
SW, k = [], 0
for sent in SENTENCES:
    n = len(sent.split())
    SW.append(WORDS[k:k + n]); k += n
assert k == len(WORDS), (k, len(WORDS))
starts = [max(0.0, ws[0][1] - 0.15) for ws in SW]
starts[0] = 0.0
SEG = list(zip(starts, starts[1:] + [DUR + 0.8]))
# ---------- utilidades de animacao ----------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, t): return a + (b - a) * t
def mix(c1, c2, t): return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))
def brl(v): return f"{v:,.0f}".replace(",", ".")

def background():
    img = Image.new("RGB", (W, H), BG1)
    d = ImageDraw.Draw(img)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=mix(BG2, BG1, y / H))
    # grade sutil
    for x in range(0, W, 120):
        d.line([(x, 0), (x, H)], fill=(22, 27, 40))
    for y in range(0, H, 120):
        d.line([(0, y), (W, y)], fill=(22, 27, 40))
    return img
BG = background()

def text(d, xy, s, f, fill, anchor="mm", alpha=1.0):
    if alpha <= 0: return
    d.text(xy, s, font=f, fill=mix(BG1, fill, alpha), anchor=anchor)

def swiss_cross(d, cx, cy, size, a):
    if a <= 0: return
    r = size // 2
    d.rounded_rectangle([cx - r, cy - r, cx + r, cy + r], radius=size // 8, fill=mix(BG1, RED, a))
    t, l = size // 5, size * 0.62 / 2
    d.rectangle([cx - t / 2, cy - l, cx + t / 2, cy + l], fill=mix(RED, WHITE, a))
    d.rectangle([cx - l, cy - t / 2, cx + l, cy + t / 2], fill=mix(RED, WHITE, a))

def cap_lines(words, f, maxw, d):
    lines, cur = [], []
    for w in words:
        trial = " ".join(cur + [w])
        if cur and d.textlength(trial, font=f) > maxw:
            lines.append(cur); cur = [w]
        else:
            cur.append(w)
    if cur: lines.append(cur)
    return lines

def captions(d, i, local, seglen):
    f = font("SemiBold", 40)
    ws = SW[i]
    t = SEG[i][0] + local
    words = [w[0] for w in ws]
    lines = cap_lines(words, f, 1500, d)
    idx, n = [], 0
    for ln in lines:
        idx.append(list(range(n, n + len(ln)))); n += len(ln)
    said = sum(1 for w in ws if w[1] <= t)
    cur = max([li for li, ix in enumerate(idx) if ix[0] < max(said, 1)] or [0])
    start = (cur // 2) * 2
    show = list(range(start, min(start + 2, len(lines))))
    y0 = 975 - 30 * (len(show) - 1)
    bw = max(d.textlength(" ".join(lines[l]), font=f) for l in show) + 60
    d.rounded_rectangle([W / 2 - bw / 2, y0 - 38, W / 2 + bw / 2, y0 + 60 * (len(show) - 1) + 38],
                        radius=18, fill=(8, 10, 16))
    for r, li in enumerate(show):
        x = W / 2 - d.textlength(" ".join(lines[li]), font=f) / 2
        y = y0 + r * 60
        for wi, w in zip(idx[li], lines[li]):
            col = WHITE if ws[wi][1] <= t else GREY
            if ws[wi][1] <= t <= ws[wi][2] + 0.05: col = GOLD
            d.text((x, y), w, font=f, fill=col, anchor="lm")
            x += d.textlength(w + " ", font=f)

def source(d, s):
    text(d, (60, 1050), s, font("Regular", 22), DIM, anchor="ls")

# ---------- cenas ----------
def scene(i, t, L, d, img):
    k = t  # segundos desde o inicio da frase
    if i == 0:
        swiss_cross(d, W / 2, 230, int(120 * ease(k / 0.5)), ease(k / 0.5))
        text(d, (W / 2, 360), "SALÁRIO MEDIANO NA SUÍÇA", font("SemiBold", 34), GREY, alpha=ease((k - .2) / .4))
        v = 7024 * ease((k - 0.3) / 2.2)
        text(d, (W / 2, 500), f"CHF {brl(v)}", dfont("Bold", 170), WHITE, alpha=ease((k - .3) / .3))
        text(d, (W / 2, 630), "por mês, bruto, tempo integral (2024)", font("Regular", 34), GREY, alpha=ease((k - 1) / .5))
        source(d, "Fonte: Escritório Federal de Estatística da Suíça (BFS), pesquisa de salários 2024")
    elif i == 1:
        p = ease(k / 0.7)
        text(d, (lerp(W / 2, 560, p), 420), "CHF 7.024", dfont("Bold", lerp(170, 110, p)), mix(WHITE, GREY, p))
        ax = ease((k - .5) / .5)
        if ax > 0:
            d.line([(860, 420), (860 + 200 * ax, 420)], fill=GOLD, width=8)
            if ax > .95: d.polygon([(1060, 400), (1100, 420), (1060, 440)], fill=GOLD)
        v = 44954 * ease((k - .8) / 1.6)
        text(d, (1450, 420), f"R$ {brl(v)}", dfont("Bold", 120), GOLD, alpha=ease((k - .8) / .3))
        text(d, (W / 2, 600), "câmbio usado: CHF 1 = R$ 6,40", font("Regular", 32), GREY, alpha=ease((k - 1.2) / .5))
        source(d, "Câmbio de referência: jun/2026. Atualize para a cotação do dia de publicação.")
    elif i == 2:
        text(d, (W / 2, 150), "R$ 44.954  =  27,7 salários mínimos do Brasil", font("Bold", 52), WHITE, alpha=ease(k / .4))
        n, cols, sz, gap = 28, 14, 92, 18
        x0 = W / 2 - (cols * sz + (cols - 1) * gap) / 2
        for j in range(n):
            a = ease((k - 0.4 - j * 0.07) / 0.25)
            if a <= 0: continue
            r, c = divmod(j, cols)
            x, y = x0 + c * (sz + gap), 300 + r * (sz + 70)
            fillc = GREEN if j < 27 else mix(BG1, GREEN, 0.7)
            hgt = sz * (1 if j < 27 else 0.7)
            d.rounded_rectangle([x, y + (sz - hgt), x + sz, y + sz], radius=12, fill=mix(BG1, fillc, a))
            text(d, (x + sz / 2, y + sz + 28), "R$ 1.621", font("Medium", 18), GREY, alpha=a)
        text(d, (W / 2, 720), "cada bloco = 1 salário mínimo (R$ 1.621, 2026)", font("Regular", 30), GREY, alpha=ease((k - 1.5) / .5))
        source(d, "Fontes: BFS 2024 · Decreto nº 12.797/2025")
    elif i == 3:
        s = lerp(1.15, 1.0, ease(k / .6))
        text(d, (W / 2, 470), "Todo mundo é rico?", dfont("Bold", int(140 * s)), WHITE, alpha=ease(k / .4))
        text(d, (W / 2, 620), "Agora olhe o outro lado da conta.", font("Regular", 40), GREY, alpha=ease((k - .6) / .5))
    elif i in (4, 5, 6):
        items = [("Aluguel · 3 cômodos (média de Vaud)", 9453, "CHF 1.477"),
                 ("Plano de saúde obrigatório · adulto", 2978, "CHF 465"),
                 ("Passe mensal de transporte · Zurique", 563, "CHF 88")]
        text(d, (160, 150), "CUSTOS FIXOS POR MÊS", font("SemiBold", 34), GREY, anchor="lm")
        maxv = 9453
        for j, (lab, v, chf) in enumerate(items):
            start = SEG[4 + j][0] - SEG[4][0]
            kk = (k + (SEG[i][0] - SEG[4][0])) - start
            if kk < 0: continue
            a = ease(kk / .4)
            y = 300 + j * 230
            active = (4 + j) == i
            text(d, (160, y), lab, font("Medium", 40), WHITE if active else GREY, anchor="lm", alpha=a)
            bw = 1150 * (v / maxv) * ease((kk - .2) / 1.0)
            col = RED if active else mix(BG1, RED, 0.45)
            d.rounded_rectangle([160, y + 40, 160 + max(bw, 8), y + 110], radius=10, fill=mix(BG1, col, a))
            text(d, (160 + max(bw, 8) + 30, y + 75), f"R$ {brl(v * ease((kk - .2) / 1.0))}",
                 dfont("Bold", 56), WHITE if active else GREY, anchor="lm", alpha=a)
            text(d, (160 + max(bw, 8) + 30, y + 125), chf, font("Regular", 26), DIM, anchor="lm", alpha=a)
        source(d, "Fontes: Statistique Vaud (aluguel 2024) · BAG (prêmio médio 2026) · ZVV (passe zonas 1–2)")
    elif i == 7:
        a = ease(k / .5)
        text(d, (W / 2, 400), "R$ 44.954", dfont("Bold", 90), GREY, alpha=a)
        text(d, (W / 2, 490), "− aluguel − saúde − transporte − impostos − mercado …", font("Regular", 38), RED, alpha=ease((k - .4) / .5))
        text(d, (W / 2, 640), "Quanto sobra?", dfont("Bold", int(lerp(110, 140, ease((k - .8) / .6)))), GOLD, alpha=ease((k - .8) / .4))
    elif i == 8:
        text(d, (W / 2, 150), "O MÊS INTEIRO, ITEM POR ITEM", font("SemiBold", 36), GREY, alpha=ease(k / .4))
        items = ["Salário", "Descontos e impostos", "Aluguel", "Plano de saúde", "Mercado", "Transporte"]
        for j, it in enumerate(items):
            a = ease((k - 0.5 - j * (L - 1.5) / 7) / .3)
            if a <= 0: continue
            c, r = divmod(j, 3)
            x, y = 395 + c * 640, 330 + r * 140
            d.rounded_rectangle([x - 30, y - 45, x + 520, y + 45], radius=16, fill=mix(BG1, (30, 38, 58), a))
            d.ellipse([x - 5, y - 20, x + 35, y + 20], fill=mix(BG1, GREEN, a))
            d.line([(x + 6, y), (x + 14, y + 9), (x + 26, y - 9)], fill=mix(BG1, BG1, a), width=5)
            text(d, (x + 60, y), it, font("SemiBold", 40), WHITE, anchor="lm", alpha=a)
        text(d, (W / 2, 800), "com dados oficiais do governo suíço", font("Regular", 34), GREY, alpha=ease((k - 2) / .5))
    elif i == 9:
        a = ease(k / .4)
        text(d, (W / 2, 380), "R$ 45 mil por mês", dfont("Bold", 120), WHITE, alpha=a)
        st = ease((k - 1.2) / .6)
        if st > 0:
            tw = d.textlength("R$ 45 mil por mês", font=dfont("Bold", 120))
            d.line([(W / 2 - tw / 2 - 20, 385), (W / 2 - tw / 2 - 20 + (tw + 40) * st, 375)], fill=RED, width=14)
        text(d, (W / 2, 560), "converter para reais engana", font("SemiBold", 54), GOLD, alpha=ease((k - 2) / .5))
        text(d, (W / 2, 640), "o certo é comparar quanto do salário vai para cada coisa", font("Regular", 36), GREY, alpha=ease((k - 2.6) / .5))

def frame(t):
    img = BG.copy()
    d = ImageDraw.Draw(img)
    i = max(j for j, (a, b) in enumerate(SEG) if t >= a) if t >= 0 else 0
    a, b = SEG[i]
    local = t - a
    # fade de transicao entre cenas
    scene(i, local, b - a, d, img)
    if i in (4, 5, 6) and i > 4:
        pass  # cenas 4-6 sao uma cena continua
    elif local < 0.25 and i > 0:
        img = Image.blend(Image.new("RGB", (W, H), BG1), img, ease(local / .25))
        d = ImageDraw.Draw(img)
    captions(d, i, local, b - a)
    # marca do canal (placeholder) no canto
    text(d, (W - 60, 60), "QUANTO CUSTA VIVER?", font("Bold", 24), DIM, anchor="rm")
    return img

total_frames = int(math.ceil((DUR + 0.6) * FPS))
if PREVIEW:
    for j, (a, b) in enumerate(SEG):
        frame(a + (b - a) * 0.8).save(f"{OUT}_{j}.png")
    sys.exit()

ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error",
                       "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-i", AUDIO, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                       "-c:a", "aac", "-b:a", "192k", "-af", "apad", "-shortest", "-movflags", "+faststart", OUT],
                      stdin=subprocess.PIPE)
for n in range(total_frames):
    ff.stdin.write(frame(n / FPS).tobytes())
ff.stdin.close(); ff.wait()
print("ok", OUT, total_frames, "frames", file=sys.stderr)
