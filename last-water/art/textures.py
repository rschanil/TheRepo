"""Tiling detail textures: a pale albedo that multiplies the painted colour, plus a normal map."""
import numpy as np, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter as G, map_coordinates
OUT = '/tmp/cache/tex/'
import os; os.makedirs(OUT, exist_ok=True)
N = 512
rg = np.random.default_rng(5)
def fbm(fx, fy=None, o=5, sharp=.55):
    fy = fy or fx; s = 0; a = 1; t = 0
    y, x = np.mgrid[0:N, 0:N] / N
    for k in range(o):
        gx, gy = int(fx * 2 ** k), int(fy * 2 ** k)
        if max(gx, gy) > N // 2: break
        g = rg.random((gy, gx)); s = s + a * map_coordinates(g, [y * gy, x * gx], order=3, mode='grid-wrap'); t += a; a *= sharp
    s = s / t; return (s - s.min()) / (s.max() - s.min())
def cells(n):
    p = rg.random((n, 2)); y, x = np.mgrid[0:N, 0:N] / N; d1 = np.full((N, N), 9.); d2 = d1.copy()
    for q in p:
        dx = np.abs(x - q[0]); dy = np.abs(y - q[1]); d = np.hypot(np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy))
        d2 = np.minimum(d2, np.maximum(d, d1)); d1 = np.minimum(d1, d)
    return d1 * np.sqrt(n), (d2 - d1) * np.sqrt(n)
def save(name, h, alb, k, tint=None):
    h = h * k; dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)); dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0))
    n = np.dstack([-dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).save(OUT + name + '_n.png')
    a = np.clip(alb, 0, 1); a = np.dstack([a] * 3) if a.ndim == 2 else a
    Image.fromarray((a * 255).astype(np.uint8)).save(OUT + name + '_c.png')
y, x = np.mgrid[0:N, 0:N] / N
f = fbm(6); g = fbm(60, o=3); c1, e1 = cells(900); peb = np.clip(1 - c1 * 1.9, 0, 1) * (fbm(9) > .52)
save('ground', f * .7 + g * .35 + np.sqrt(peb) * .55, .74 + .22 * (f - .5) + .2 * (g - .5) + .22 * np.sqrt(peb) * fbm(30), 5)
c1, e1 = cells(2600); st = np.clip(1 - c1 * 1.6, 0, 1); f = fbm(5)
save('asphalt', st * .5 + f * .4, .68 + .25 * st * rg.random() + .22 * (f - .5) + .12 * (fbm(90, o=2) - .5), 5)
f = fbm(5); p = fbm(28, o=4); pit = np.clip(p - .55, 0, 1) * 2
save('metal', f * .3 - pit * .5 + p * .2, .82 + .2 * (f - .5) - .22 * pit + .08 * (fbm(3, 120) - .5), 3.5)
s = np.clip(fbm(4, 90, 3) - .62, 0, 1) * 2; f = fbm(4)
save('paint', -s * .4 + f * .3 + fbm(70, o=2) * .06, .88 + .14 * (f - .5) - .25 * s, 3)
gr = fbm(3, 70, 4, .7); ln = fbm(2, 14, 3)
save('wood', gr * .8 + ln * .3, .62 + .42 * gr + .15 * (ln - .5), 6)
w = np.sin(x * 2 * np.pi * 64) * np.sin(y * 2 * np.pi * 64); tw = np.sin((x + y) * 2 * np.pi * 48); f = fbm(8)
save('cloth', w * .12 + tw * .10 + f * .8 + fbm(100, o=2) * .2, .80 + .07 * w + .05 * tw + .22 * (f - .5), 2.6)
c1, e1 = cells(1500); f = fbm(6)
save('leather', np.clip(e1 * 2.2, 0, 1) * .25 + f * .5, .80 + .13 * np.clip(e1 * 2, 0, 1) + .22 * (f - .5), 3)
f = fbm(5, o=7, sharp=.62); save('rock', f * 2.2, .60 + .5 * f, 6)
f = fbm(24, o=4); save('skin', f * .4, .93 + .1 * (f - .5), 1.6)

# ---- the billboard: a home-mind advert, forty years of weather, one honest reply
W, H = 1024, 512
im = Image.new('RGB', (W, H), '#e9d9b0'); d = ImageDraw.Draw(im)
cx, cy = 765, 300
for i in range(24):
    a = i / 24 * 6.2832; b = a + 6.2832 / 48
    d.polygon([(cx, cy), (cx + 1400 * np.cos(a), cy + 1400 * np.sin(a)), (cx + 1400 * np.cos(b), cy + 1400 * np.sin(b))], fill='#e2b765')
d.ellipse((cx - 205, cy - 205, cx + 205, cy + 205), fill='#d2652f'); d.ellipse((cx - 180, cy - 180, cx + 180, cy + 180), fill='#f3e8cb')
d.ellipse((cx - 112, cy - 78, cx - 30, cy + 4), fill='#23404a'); d.ellipse((cx + 30, cy - 78, cx + 112, cy + 4), fill='#23404a')
for q in (-88, 54): d.ellipse((cx + q, cy - 64, cx + q + 24, cy - 40), fill='#f3e8cb')
d.arc((cx - 100, cy - 70, cx + 100, cy + 112), 25, 155, fill='#23404a', width=16)
for q in (-150, 104): d.ellipse((cx + q, cy + 14, cx + q + 46, cy + 44), fill='#e79a72')
B = '/usr/share/fonts/truetype/'
def F(n, s): return ImageFont.truetype(B + n, s)
d.text((46, 52), 'Rest now.', font=F('liberation/LiberationSerif-BoldItalic.ttf', 118), fill='#23404a')
d.text((52, 196), 'Kindly will do', font=F('liberation/LiberationSans-Bold.ttf', 60), fill='#b5461f'); d.text((52, 262), 'your thinking.', font=F('liberation/LiberationSans-Bold.ttf', 60), fill='#b5461f')
d.rounded_rectangle((52, 386, 418, 456), 35, fill='#23404a'); d.text((84, 398), 'KINDLY home mind', font=F('liberation/LiberationSans-Bold.ttf', 33), fill='#f3e8cb')
sc = Image.new('L', (W, H), 0); ds = ImageDraw.Draw(sc)
def stroke(pts, w=20):
    ds.line(pts, fill=255, width=w, joint='curve'); [ds.ellipse((p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2), fill=255) for p in pts]
t = Image.new('L', (760, 200), 0); ImageDraw.Draw(t).text((8, 10), "IT DIDN'T ASK", font=F('dejavu/DejaVuSans-Bold.ttf', 88), fill=255, stroke_width=3, stroke_fill=255); t = t.rotate(6, expand=True, resample=3).resize((800, 260)); sc.paste(t, (36, 180), t)
for px, L in ((120, 60), (300, 95), (470, 50), (640, 80)): stroke([(px, 380), (px, 380 + L)], 6)
a = np.asarray(im).astype(np.float32) / 255; s = (np.asarray(sc.filter(ImageFilter.GaussianBlur(1.6))).astype(np.float32) / 255)[..., None]
R1 = np.random.default_rng(9)
def fb(fx, fy, o=5):
    s_ = 0; am = 1; yy, xx = np.mgrid[0:H, 0:W] / (H, W) if 0 else (np.mgrid[0:H, 0:W][0] / H, np.mgrid[0:H, 0:W][1] / W)
    for k in range(o):
        g_ = R1.random((int(fy * 2 ** k) + 2, int(fx * 2 ** k) + 2)); s_ = s_ + am * map_coordinates(g_, [yy * fy * 2 ** k, xx * fx * 2 ** k], order=1); am *= .55
    return (s_ - s_.min()) / (s_.max() - s_.min())
a = a * (1 - s * .9) + np.array([.10, .07, .06]) * s * .9
n = fb(6, 3); st = fb(50, 2); a = a * (.62 + .5 * fb(8, 4))[..., None] * (1 - .35 * np.clip(st - .5, 0, 1) * 2)[..., None]
r = np.clip((n - .60) * 9, 0, 1)[..., None]; a = a * (1 - r) + np.array([.33, .17, .09]) * (.6 + .8 * fb(30, 15))[..., None] * r
yy, xx = np.mgrid[0:H, 0:W]
for hx, hy in ((612, 236), (690, 300), (520, 120), (842, 214), (930, 420), (230, 330)):
    q = np.hypot(xx - hx, yy - hy); m = np.clip(1.5 - q / 8, 0, 1)[..., None]; h = np.clip(1.6 - q / 20, 0, 1)[..., None] * .7; a = a * (1 - h) + np.array([.28, .13, .07]) * h; a = a * (1 - m)
Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(OUT + 'sign_c.png')

im = Image.new('RGB', (512, 192), '#8a7350'); d = ImageDraw.Draw(im); wd = np.asarray(Image.open(OUT + 'wood_c.png').crop((0, 0, 512, 192))).astype(np.float32) / 255
d.text((30, 14), 'WATER.', font=F('liberation/LiberationSans-Bold.ttf', 92), fill='#efe6d0'); d.text((34, 116), 'BE DECENT.', font=F('liberation/LiberationSans-Bold.ttf', 58), fill='#efe6d0')
Image.fromarray((np.asarray(im).astype(np.float32) * (wd * .9 + .15) * (1 - .35 * (np.random.default_rng(2).random((192, 512, 1)) > .75))).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7)).save(OUT + 'board_c.png')
