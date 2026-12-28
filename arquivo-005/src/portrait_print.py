"""Sepia print of the two portrait renders."""
import os

import numpy as np
from PIL import Image, ImageFilter

import grade

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/tex/")
r = np.random.default_rng(3)
for tag, ev in (("alive", 1.5), ("dead", 1.5)):
    a = grade.load(D + "_p_%s.exr" % tag)
    y = grade.filmic(a * 2 ** ev).dot(np.float32([0.25, 0.55, 0.20]))
    im = Image.fromarray((y * 255).astype(np.uint8)).resize((840, 1161), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.0))
    y = np.asarray(im, np.float32) / 255
    h, w = y.shape
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
    y = 0.09 + 0.80 * y * (1 - 0.55 * np.clip(d - 0.55, 0, 1)) + r.normal(0, 0.018, y.shape)
    c = np.dstack([y ** 0.92 * 1.0, y ** 1.08 * 0.83, y ** 1.35 * 0.60])
    Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(D + "portrait_%s.png" % tag)
