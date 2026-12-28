"""From linear EXR to a graded frame: halation and bloom from the real highlights, filmic curve, vignette, grain."""
import numpy as np
import OpenEXR
from PIL import Image, ImageFilter


def load(path):
    with OpenEXR.File(path) as f:
        ch = f.channels()
        if "RGB" in ch:
            return np.asarray(ch["RGB"].pixels, np.float32)
        return np.dstack([np.asarray(ch[c].pixels, np.float32) for c in "RGB"])


def _blur(a, r):
    """Wide gaussian on a small copy, channel by channel in float."""
    k = max(1, int(r / 3))
    h, w = a.shape[:2]
    out = []
    for c in range(3):
        im = Image.fromarray(a[..., c]).resize((max(8, w // k), max(8, h // k)), Image.BOX)
        x = np.asarray(im, np.float32)
        s = r / k
        n = int(s * 3) + 1
        g = np.exp(-0.5 * (np.arange(-n, n + 1) / s) ** 2)
        g /= g.sum()
        x = np.pad(x, n, mode="edge")
        x = np.apply_along_axis(lambda v: np.convolve(v, g, "valid"), 0, x)
        x = np.apply_along_axis(lambda v: np.convolve(v, g, "valid"), 1, x)
        out.append(np.asarray(Image.fromarray(x.astype(np.float32)).resize((w, h), Image.BICUBIC)))
    return np.dstack(out)


def filmic(x):
    """ACES-like shoulder and toe (Narkowicz), then display gamma."""
    x = np.maximum(x, 0)
    y = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)
    return np.clip(y, 0, 1) ** (1 / 2.2)


def develop(a, ev=0.0, bloom=0.10, tint=((0.94, 1.0, 1.05), (1.03, 1.0, 0.95)), sat=0.92, vig=0.42, grain=0.022, seed=0, size=(1080, 1920)):
    """a: linear rgb. tint: (shadows, highlights) multipliers. Returns a PIL image at size."""
    a = np.minimum(a * 2.0 ** ev, 60.0)
    hi = np.maximum(a - 0.9, 0) / (1 + np.maximum(a - 0.9, 0) * 0.12)
    s = a.shape[1] / 1080
    gl = 0.6 * _blur(hi, 14 * s) + 0.35 * _blur(hi, 60 * s) + 0.25 * _blur(hi, 190 * s) * np.array([0.9, 1.0, 1.05], np.float32)
    ha = _blur(hi, 7 * s) * np.array([1.0, 0.28, 0.10], np.float32)           # red halo of film around the lamps
    a = a + bloom * 4 * gl + bloom * 0.7 * ha
    y = filmic(a)
    l = y.mean(-1, keepdims=True)
    y = l + (y - l) * sat
    lo, hi_ = np.array(tint[0], np.float32), np.array(tint[1], np.float32)
    y = y * (lo * (1 - l) + hi_ * l)
    im = Image.fromarray((np.clip(y, 0, 1) * 255 + 0.5).astype(np.uint8))
    if size and im.size != tuple(size):
        im = im.resize(size, Image.LANCZOS)
        im = im.filter(ImageFilter.UnsharpMask(1.6, 45, 2))
    y = np.asarray(im, np.float32) / 255
    h, w = y.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = ((xx / w - 0.5) * 1.15) ** 2 + ((yy / h - 0.48) * 1.25) ** 2
    y = y * (1 - vig * np.clip(d * 2.1, 0, 1) ** 1.25)[..., None]
    if grain:
        r = np.random.default_rng(seed)
        g = r.normal(0, 1, (h // 2 + 1, w // 2 + 1)).astype(np.float32)
        g = np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC)) * 0.8 + r.normal(0, 0.55, (h, w)).astype(np.float32)
        lum = y.mean(-1)
        y = y + (g * grain * (0.35 + 1.3 * np.sqrt(np.clip(lum, 0, 1)) * (1 - lum * 0.7)))[..., None]
    return Image.fromarray((np.clip(y, 0, 1) * 255 + 0.5).astype(np.uint8))
