"""Painted colour basemap (v3): Natural Earth II land colour + terrain hillshade + bathymetric ocean + coastal glow.
Outputs Web-Mercator images matching the v1/v2 layout: build/color_z4.png (4096x4096) and build/color_d7.png (detail z7)."""
import numpy as np, math, sys
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
S = '/tmp/claude-0/s/360893055023/scratchpad'
SRC = Image.open(f'{S}/data/ne2/NE2_HR_LC_SR_W.tif')  # 21600x10800 equirect

def merc_lat(yg, Wg):
    return np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * yg / Wg))))

def ne2_to_merc(Z, ox, oy, W, H):
    """Sample NE2 into a Mercator window: global zoom Z (256*2^Z px), offset ox,oy, size WxH."""
    Wg = 256 * 2 ** Z
    lon0 = ox / Wg * 360 - 180; lon1 = (ox + W) / Wg * 360 - 180
    lat_top = merc_lat(oy, Wg); lat_bot = merc_lat(oy + H, Wg)
    sx0 = (lon0 + 180) / 360 * 21600; sx1 = (lon1 + 180) / 360 * 21600
    sy0 = max(0, (90 - lat_top) / 180 * 10800 - 2); sy1 = min(10800, (90 - lat_bot) / 180 * 10800 + 2)
    nrow = int(math.ceil(sy1 - sy0))
    # horizontal: crop + resize width to W; keep source rows
    strip = SRC.resize((W, nrow), Image.LANCZOS if W < (sx1 - sx0) else Image.BICUBIC, box=(sx0, sy0, sx1, sy0 + nrow))
    a = np.asarray(strip).astype(np.float32)
    lat = merc_lat(oy + np.arange(H) + 0.5, Wg)
    sy = (90 - lat) / 180 * 10800 - sy0 - 0.5
    i0 = np.clip(np.floor(sy).astype(int), 0, nrow - 1); i1 = np.clip(i0 + 1, 0, nrow - 1)
    f = np.clip(sy - np.floor(sy), 0, 1)[:, None, None]
    return a[i0] * (1 - f) + a[i1] * f

def hillshade(elev, Z, oy, ex):
    H = elev.shape[0]; Wg = 256 * 2 ** Z
    lat = merc_lat(oy + np.arange(H) + 0.5, Wg)
    px_m = 40075016 / Wg * np.cos(np.radians(lat))
    gy, gx = np.gradient(elev)
    gx = gx / px_m[:, None] * ex; gy = gy / px_m[:, None] * ex
    az, alt = math.radians(315), math.radians(40)
    slope = np.arctan(np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)
    hs = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    return np.clip(hs, 0, 1) - np.sin(alt)  # 0 = flat

def grade_land(c):
    c = c / 255.0
    g = c.mean(axis=2, keepdims=True)
    c = g + (c - g) * 1.45                      # saturation
    c = np.clip(c, 0, 1) ** 1.75                # deeper, richer tones
    c = c * np.array([1.02, 0.97, 0.80])        # olive/forest instead of neon
    return np.clip(c, 0, 1)

def paint(color, elev, mask, Z, oy, ex_land, glow_px):
    hs = hillshade(np.clip(elev, 0, None), Z, oy, ex_land)
    land = grade_land(color) * np.clip(1 + 1.5 * hs, 0.35, 1.45)[..., None]
    land *= np.clip(0.9 + 0.12 * np.clip(elev / 3000, 0, 1), 0, 1.1)[..., None]
    d = np.clip(-elev / 5500, 0, 1)
    shelf = np.array([0.20, 0.55, 0.70]); mid = np.array([0.06, 0.27, 0.45]); deep = np.array([0.02, 0.10, 0.22])
    t = np.sqrt(d)[..., None]
    ocean = np.where(t < 0.35, shelf + (mid - shelf) * (t / 0.35), mid + (deep - mid) * ((t - 0.35) / 0.65))
    hso = hillshade(np.clip(-elev, 0, None) * -1, Z, oy, ex_land * 0.35)  # seabed relief, gentle
    ocean = ocean * np.clip(1 + 0.6 * hso, 0.7, 1.25)[..., None]
    m = mask[..., None]
    # coastal glow (outside land)
    glow = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(glow_px))).astype(np.float32) / 255
    g2 = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(glow_px * 0.3))).astype(np.float32) / 255
    ocean = ocean + (np.clip(glow * 1.6, 0, 1) * 0.22 + np.clip(g2 * 2, 0, 1) * 0.20)[..., None] * np.array([0.35, 0.85, 1.0])
    out = land * m + np.clip(ocean, 0, 1) * (1 - m)
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)

def tiles_elev(Z, xs, ys, tiledir):
    T = 256; e = np.zeros((len(ys) * T, len(xs) * T), np.float32)
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            a = np.asarray(Image.open(f'{tiledir}/{Z}-{x}-{y}.png').convert('RGB')).astype(np.float32)
            e[j*T:(j+1)*T, i*T:(i+1)*T] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    return e

if __name__ == '__main__':
    which = sys.argv[1]
    if which == 'z4':
        elev = np.load(f'{S}/build/elev.npy')
        mask = np.asarray(Image.open(f'{S}/build/landmask.png')).astype(np.float32) / 255
        col = ne2_to_merc(4, 0, 0, 4096, 4096)
        Image.fromarray(paint(col, elev, mask, 4, 0, 14.0, 6)).save(f'{S}/build/color_z4.png')
    else:
        xs, ys = list(range(71, 89)), list(range(34, 48))
        elev = tiles_elev(7, xs, ys, f'{S}/data/tiles7')
        mask = np.asarray(Image.open(f'{S}/build/detail7_mask.png')).astype(np.float32) / 255
        col = ne2_to_merc(7, 71 * 256, 34 * 256, len(xs) * 256, len(ys) * 256)
        Image.fromarray(paint(col, elev, mask, 7, 34 * 256, 7.0, 22)).save(f'{S}/build/color_d7.png')
    print('ok', which)
