"""Gera landmask3.png e detail7_mask3.png: máscara de terra sem mares interiores e lagos (Cáspio etc.)."""
import numpy as np
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
S = '/tmp/claude-0/s/360893055023/scratchpad'
for src, old, dst in (('color_z4', 'landmask', 'landmask3'), ('color_d7', 'detail7_mask', 'detail7_mask3')):
    c = np.asarray(Image.open(f'{S}/build/{src}.png').convert('RGB')).astype(np.int16)
    o = np.asarray(Image.open(f'{S}/build/{old}.png').convert('L')).astype(np.float32) / 255
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    water = ((b - r) > 45) & (b >= g - 12)
    m = np.where(water, 0.0, 1.0).astype(np.float32) * o
    Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(0.8)).save(f'{S}/build/{dst}.png')
