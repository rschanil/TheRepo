"""Builds the well diorama and writes scene.glb. Run people.py, machines.py and textures.py first."""
import math, pickle, random, sys, time, numpy as np, bpy
T0 = time.time()
from mesh_lib import *
import mesh_lib as ml
import sculpt as sc
from scipy.spatial import Voronoi
from shapely.geometry import Polygon, LineString, Point
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh

DEP = 2.35
PUMP = V((.95, -3.25, 0)); KF = V((-.80, -.60, 0)).normalized()   # pump, and the way the keeper faces
ROAD = [(-6.4, -2.1), (-4.6, -1.35), (-2.9, -.7), (-1.35, .75), (-.35, 2.5), (.15, 4.2), (.45, 6.4)]
road = LineString([tuple(q)[:2] for q in catm([(*p, 0) for p in ROAD], 10)])
rd = lambda x, y: road.distance(Point(x, y))


def edge(a):
    """Half-size of the slab in direction a (rounded square, ragged)."""
    c, s = math.cos(a), math.sin(a)
    r = 1 / ((abs(c) / 5.55) ** 7 + (abs(s) / 5.1) ** 7) ** (1 / 7)
    return r + .16 * nz(c * 2.2, s * 2.2, 3) + .05 * nz(c * 9, s * 9, 1)


def height(x, y, road_=None):
    d = rd(x, y) if road_ is None else road_
    flat = ss(1.9, 3.6, math.hypot(x + .5, y + 2.8))
    h = .16 * nz(x * .45, y * .45, 2) * flat + .035 * nz(x * 1.7, y * 1.7, 5) * (.35 + .65 * flat)
    h += .55 * math.exp(-((x + 3.2) ** 2 + (y - 3.3) ** 2) / 3.2) + .30 * math.exp(-((x + 1.5) ** 2 + (y - 4.6) ** 2) / .5) + .22 * math.exp(-((x - 4.2) ** 2 + (y + 2.2) ** 2) / 1.6) + .35 * math.exp(-((x - 4.6) ** 2 + (y - 4.4) ** 2) / 2.5)
    k = ss(.9, 1.7, d)
    return h * k - .05 * (1 - k)


def ground():
    p = Part('Ground'); n = 190; blood = [V((-.15, .9, 0)), V((.25, -.4, 0)), V((.05, -1.6, 0)), V((.35, -2.5, 0)), V((.45, -3.25, 0))]
    bl = LineString([tuple(q)[:2] for q in catm(blood, 6)])
    base, pale, dark, red = lin('#a98258'), lin('#c9a77a'), lin('#6e5138'), lin('#4a130c')
    ruts = LineString([(-6, -2.5), (-4.6, -1.9), (-3.0, -1.35)])
    vs = []; cs = []
    for i in range(n + 1):
        for j in range(n + 1):
            u, v = 2 * i / n - 1, 2 * j / n - 1; m = max(abs(u), abs(v)); a = math.atan2(v * 5.1, u * 5.55)
            r = edge(a) * m; x, y = r * math.cos(a), r * math.sin(a)
            # soften the square-to-round mapping
            d = rd(x, y); z = height(x, y, d) - .05 * ss(.965, 1, m)
            t = .5 + .5 * nz(x * .8, y * .8, 7); w = ss(.35, .8, .5 + .6 * nz(x * 2.3, y * 2.3, 11))
            c = [base[k] * (1 - t) + pale[k] * t for k in range(3)]; c = [c[k] * (1 - .45 * w) + dark[k] * .45 * w for k in range(3)]
            b = bl.distance(Point(x, y)); q = ss(.02, .10, .20 - b + .16 * nz(x * 5, y * 5, 4) - .05); q = q * (.35 + .65 * ss(-1, -3, y)); pool = ss(.0, .16, .42 - math.hypot(x - .42, (y + 3.38) * 1.1) + .10 * nz(x * 4, y * 4, 9)); q = max(q * .8, pool)
            c = [c[k] * (1 - q) + red[k] * q for k in range(3)]
            wet = ss(0, .25, .55 - math.hypot(x - 1.55, y + 3.45) + .1 * nz(x * 5, y * 5, 2)); c = [k * (1 - .5 * wet) for k in c]
            vs.append(V((x, y, z))); cs.append((*c, 1))
    fs = []; uv = []; w = n + 1
    for i in range(n):
        for j in range(n):
            f = [i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1]; fs.append(f); uv.append([(vs[k].x * .42, vs[k].y * .42) for k in f])
    p.add(vs, fs, uv, 'ground', cs, True)
    return p


SHX, SHR = .95, .74
def cliff():
    """The cut edge: strata, buried junk, and the well shaft down to the last of the water."""
    p = Part('Cliff'); N = 900; K = 44; vs = []; cs = []
    bands = [('#8d6a47', 0), ('#7a5638', .16), ('#5b4433', .34), ('#83603f', .52), ('#6d655c', .66), ('#54483f', .82), ('#40352e', 1.01)]
    for i in range(N):
        a = 2 * pi * i / N; r = edge(a); x0, y0 = r * math.cos(a), r * math.sin(a); d = rd(x0, y0); top = height(x0, y0, d) - .05
        for j in range(K + 1):
            t = j / K; z = top * (1 - t) - DEP * t; s = 1 - .055 * t ** 1.5 + .012 * nz(x0 * 1.5, y0 * 1.5, z * 3 + 4) + .018 * nz(x0 * .8, y0 * .8, z * 9) * ss(0, .06, t)
            x, y = x0 * s, y0 * s; wav = t + .05 * nz(x0 * .5, y0 * .5, 3) + .012 * nz(x0 * 3, y0 * 3, z * 2)
            col = lin(next(c for c, q in reversed(bands) if wav >= q or q == 0)); k = .85 + .5 * nz(x * 2, y * 2, z * 7)
            if y0 < 0 and abs(x - SHX) < SHR and z < -.22: y += math.sqrt(SHR ** 2 - (x - SHX) ** 2) * ss(-.22, -.27, z) if 0 else math.sqrt(SHR ** 2 - (x - SHX) ** 2); col = lin('#5d4a3c')
            vs.append(V((x, y, z))); cs.append(tuple(max(.004, col[q] * k) for q in range(3)) + (1,))
    fs = []; uv = []; w = K + 1
    for i in range(N):
        for j in range(K):
            i2 = (i + 1) % N; f = [i * w + j, i * w + j + 1, i2 * w + j + 1, i2 * w + j]; fs.append(f); L = i * 34.0 / N
            uv.append([(L * .45, vs[f[0]].z * .45), (L * .45, vs[f[1]].z * .45), ((L + 34 / N) * .45, vs[f[2]].z * .45), ((L + 34 / N) * .45, vs[f[3]].z * .45)])
    p.add(vs, fs, uv, 'rock', cs, True)
    yf = -edge(math.atan2(-4.9, SHX)) * .985; ye = yf
    b = Part('Shaft')
    for r in range(19):
        z = -.27 - r * .108
        if z < -DEP + .06: break
        for k in range(11):
            a = pi * (k + (.5 if r % 2 else 0)) / 11
            if a > pi: continue
            q = V((SHX + math.cos(a) * (SHR - .05), ye + math.sin(a) * (SHR - .05), z)); m = M.Translation(q) @ M.Rotation(a + pi / 2, 4, 'Z') @ M.Rotation(R.uniform(-.03, .03), 4, 'X')
            box(b, m, (.185, .10 + R.uniform(-.02, .02), .092), 'rock', lin(R.choice(['#8f6a50', '#7c5a46', '#96735a', '#6c5648']), .15) if z > -1.55 else lin('#3f4a48', .2), .012)
    w = Part('Water'); n = 24; z = -1.78; c = V((SHX, ye, z)); vs = [c] + [c + V((math.cos(pi * k / n) * (SHR - .07), math.sin(pi * k / n) * (SHR - .07), 0)) for k in range(n + 1)]
    w.add(vs, [[0, k + 1, k + 2] for k in range(n)], [[(0, 0), (0, 1), (1, 1)]] * n, 'water', (1, 1, 1, 1), False)
    x0, x1 = SHX - SHR + .07, SHX + SHR - .07; w.add([V((x0, ye + .01, -DEP + .02)), V((x1, ye + .01, -DEP + .02)), V((x1, ye + .01, z)), V((x0, ye + .01, z))], [[0, 1, 2, 3]], [[(0, 0), (1, 0), (1, 1), (0, 1)]], 'water', (1, 1, 1, 1), False)
    q = Part('Buried'); yp = PUMP.y
    tube(q, [(SHX, yp, -.1), (SHX, yp, -2.2)], .045, 'metal', lin('#5a4a3e'), 12); [tube(q, [(SHX, yp, z), (SHX, yp, z - .09)], .062, 'metal', lin('#6b4a34'), 12) for z in (-.6, -1.35)]
    def side(x, z, s=-1):  # a point on the front (s=-1) or right-hand face
        a = math.atan2(-5, x) if s < 0 else math.atan2(x, 5.4); r = edge(a) * (1 - .055 * (-z / DEP) ** 1.5); return V((r * math.cos(a), r * math.sin(a), z))
    for x, z, L in ((-3.6, -.75, 1.5), (-1.7, -1.75, 2.2), (3.4, -1.2, 1.8)):  # old mains and cable
        a = side(x, z); tube(q, [a + V((-L / 2, .02, .05)), a + V((0, -.06, 0)), a + V((L / 2, .04, -.06))], .075 if L > 2 else .05, 'metal', lin(R.choice(['#6b3d22', '#54606a'])), 12)
    for i in range(3):
        a = side(-2.9 + .2 * i, -1.2); tube(q, catm([a + V((0, .1, 0)), a + V((-.03, -.12, -.12 - .05 * i)), a + V((.06, -.10, -.40)), a + V((.0, .1, -.55))], 5), .016, 'leather', lin(['#7d2a1c', '#2b4a55', '#c0953a'][i]), 6)
    a = side(-2.5, -1.12); box(q, M.Translation(a + V((0, .12, 0))) @ M.Rotation(.22, 4, 'Y'), (.95, .5, .42), 'metal', lin('#4a4d4b'), .02)
    for i in range(5):
        m = M.Translation(a + V((0, .12, 0))) @ M.Rotation(.22, 4, 'Y'); box(q, m @ M.Translation(V((-.34 + .17 * i, -.255, 0))), (.13, .02, .34), 'metal', lin('#2a2c2c'), .004); box(q, m @ M.Translation(V((-.34 + .17 * i, -.27, .11))), (.03, .012, .03), 'glow', lin('#d8451c') if i == 3 else lin('#1a1a1a'), .004)
    # someone who did not make it to the well
    a = side(3.0, -.62); bone = lin('#cbbb98'); ell(q, a + V((0, -.02, 0)), (.095, .10, .085), 'rock', bone); ell(q, a + V((.03, -.105, .0)), (.022, .02, .022), 'leather', lin('#1a120d')); ell(q, a + V((-.035, -.105, .0)), (.022, .02, .022), 'leather', lin('#1a120d')); box(q, a + V((0, -.075, -.085)), (.09, .06, .035), 'rock', bone, .015)
    for i in range(5): tube(q, [a + V((.2 + i * .06, .03, .07)), a + V((.21 + i * .06, -.06, .0)), a + V((.2 + i * .06, .01, -.09))], .010, 'rock', bone, 6)
    tube(q, [a + V((.6, -.02, .02)), a + V((1.0, -.03, -.05))], .02, 'rock', bone, 8)
    for _ in range(60):
        a = R.uniform(0, 2 * pi); z = R.uniform(-2.2, -.3); r = edge(a) * (1 - .05 * (-z / DEP) ** 1.5); c = V((r * math.cos(a), r * math.sin(a), z))
        if c.y < -3.5 and abs(c.x - SHX) < 1.05: continue
        s = R.uniform(.05, .17); rock(q, c, (s * 1.2, s, s * .8), R.choice(['#8d8a82', '#7d6e5c', '#6b655e']), 2)


def plinth():
    p = Part('Plinth'); n = 160
    prof = [(1.0, -DEP + .03), (1.045, -DEP + .03), (1.06, -DEP + .0), (1.06, -DEP - .10), (1.085, -DEP - .14), (1.10, -DEP - .30), (1.09, -DEP - .36), (0.01, -DEP - .36)]
    def rr(a): c, s = math.cos(a), math.sin(a); return 1 / ((abs(c) / 5.5) ** 7 + (abs(s) / 5.05) ** 7) ** (1 / 7)
    vs = [V((rr(2 * pi * k / n) * q * math.cos(2 * pi * k / n), rr(2 * pi * k / n) * q * math.sin(2 * pi * k / n), z)) for q, z in prof for k in range(n)]; fs = []; uv = []
    for i in range(len(prof) - 1):
        for k in range(n): f = [i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k]; fs.append(f[::-1]); uv.append([(k * .2, i * .12), (k * .2 + .2, i * .12), (k * .2 + .2, i * .12 + .12), (k * .2, i * .12 + .12)])
    p.add(vs, fs, uv, 'wood', lin('#3a2416'), False)


def roadway():
    p = Part('Road'); q = Part('Paint'); rng = np.random.default_rng(3); area = road.buffer(1.12)
    pts = rng.uniform((-7, -5), (3, 8), (520, 2)); pts = np.array([a for a in pts if road.distance(Point(a)) < 2.4]); vor = Voronoi(pts)
    slab = Polygon([(edge(2 * pi * k / 200) * .985 * math.cos(2 * pi * k / 200), edge(2 * pi * k / 200) * .985 * math.sin(2 * pi * k / 200)) for k in range(200)])
    L = road.length; dashes = [Polygon(LineString([road.interpolate(s + .1 * i) for i in range(9)]).buffer(.055, cap_style=2)) for s in np.arange(.4, L, 1.5)]
    for i, ri in enumerate(vor.point_region):
        reg = vor.regions[ri]
        if -1 in reg or not reg: continue
        c = Polygon(vor.vertices[reg]).intersection(area).intersection(slab)
        if c.is_empty or c.geom_type != 'Polygon' or c.area < .02: continue
        d = road.distance(c.centroid); 
        if R.random() < max(0, (d - .55)) * .9: continue
        c = c.buffer(-.016 - R.random() * .012, join_style=2)
        if c.is_empty or c.geom_type != 'Polygon': continue
        o = V((c.centroid.x, c.centroid.y, 0)); k = .035 + .05 * max(0, d - .5); sl = (R.uniform(-k, k), R.uniform(-k, k)); z0 = R.uniform(-.006, .012)
        zf = lambda x, y, dz=0: V((x, y, z0 + sl[0] * (x - o.x) + sl[1] * (y - o.y) + dz))
        P = list(c.exterior.coords)[:-1]
        if Polygon(P).exterior.is_ccw is False: P = P[::-1]
        g = lin(R.choice(['#5a544e', '#625a50', '#4f4a47']), .12); du = lin('#9c7f5c')
        inner = Polygon(P).buffer(-.018, join_style=2); IP = list(inner.exterior.coords)[:-1] if inner.geom_type == 'Polygon' and not inner.is_empty else []
        if len(IP) != len(P): IP = [((x - o.x) * .95 + o.x, (y - o.y) * .95 + o.y) for x, y in P]
        else:
            if Polygon(IP).exterior.is_ccw is False: IP = IP[::-1]
            j = min(range(len(IP)), key=lambda j: math.dist(IP[j], P[0])); IP = IP[j:] + IP[:j]
        n = len(P); vs = [zf(x, y) for x, y in IP] + [zf(x, y, -.016) for x, y in P] + [zf(x, y, -.13) for x, y in P]; e = tuple(g[a] * .5 + du[a] * .5 for a in range(3)) + (1,); cs = [g] * n + [e] * (2 * n)
        fs = [list(range(n))] + [[a * n + n + i, a * n + n + (i + 1) % n, a * n + (i + 1) % n, a * n + i] for a in range(2) for i in range(n)]
        p.add(vs, fs, [[(vs[i].x * .5, vs[i].y * .5 + vs[i].z) for i in f] for f in fs], 'asphalt', cs, False)
        for ds in dashes:
            m = ds.intersection(inner)
            if m.is_empty or m.geom_type != 'Polygon' or m.area < .004: continue
            X = list(m.exterior.coords)[:-1]; X = X if m.exterior.is_ccw else X[::-1]
            vs = [zf(x, y, .003) for x, y in X]; q.add(vs, [list(range(len(X)))], [[(v.x, v.y) for v in vs]], 'asphalt', lin('#cdb98c', .15), False)


def pump():
    p = Part('Pump', PUMP); c = PUMP; red, iron = lin('#8c3524'), lin('#54504a')
    lathe(p, c, [(.62, -.05), (.62, .015), (.58, .04), (.0, .045)], 'rock', lin('#8f8577'), 28, False)
    lathe(p, c, [(.21, .04), (.21, .075), (.12, .09), (.10, .13), (.098, .70), (.125, .72), (.125, .76), (.112, .78), (.112, 1.02), (.135, 1.03), (.135, 1.07), (.10, 1.09), (.075, 1.16), (.03, 1.19), (.0, 1.195)], 'paint', red, 22)
    for k in range(6): a = k * pi / 3; lathe(p, c + V((.17 * math.cos(a), .17 * math.sin(a), .07)), [(.018, 0), (.018, .022), (0, .024)], 'metal', iron, 6, False)
    s = V((.86, -.42, 0)).normalized(); tube(p, catm([c + V((0, 0, .90)) + s * .08, c + V((0, 0, .93)) + s * .22, c + V((0, 0, .90)) + s * .33, c + V((0, 0, .80)) + s * .37], 5), [.052] * 6 + [.046] * 10, 'paint', red, 14); lathe(p, c + s * .37 + V((0, 0, .77)), [(.052, 0), (.058, .012), (.052, .04)], 'metal', iron, 14)
    h = Part('Handle', c + V((0, 0, 1.13)) - s * .05); b = -s
    box(p, frame(c + V((0, 0, 1.06)) + b * .06, c + V((0, 0, 1.24)) + b * .10, s), (.20, .03, .07), 'metal', iron)
    tube(h, catm([c + V((0, 0, 1.20)) + s * .10, c + V((0, 0, 1.21)) + b * .10, c + V((0, 0, 1.12)) + b * .40, c + V((0, 0, .86)) + b * .72, c + V((0, 0, .80)) + b * .84], 5), [.022] * 14 + [.026] * 7, 'metal', lin('#6a625a'), 10)
    # bucket and trough under the spout
    k = c + s * .40 + V((0, 0, .02)); q = Part('Bucket'); lathe(q, k, [(.0, .01), (.105, .01), (.135, .24), (.143, .245), (.137, .25), (.125, .235), (.10, .03), (0, .03)], 'metal', lin('#8b8a84'), 20); tube(q, [k + V((.135 * math.cos(a), .02, .24 - .06 * math.sin(a))) + V((0, .13 * math.sin(a), 0)) for a in np.linspace(0, pi, 12)], .005, 'metal', iron, 6)
    for a, b_, sz in (((1.55, -2.35), .5, .30), ((1.25, -2.15), .3, .28), ((1.72, -2.05), 0, .3), ((1.48, -2.22), .4, .28)):  # sandbags
        z = height(*a) + (.08 if b_ != .4 else .22); ell(q, (a[0], a[1], z), (sz, .16, .095), 'cloth', lin('#9a8258', .12), M.Rotation(b_, 3, 'Z'), 14, 8)


def shack():
    p = Part('Shack'); O = M.Translation(V((3.05, -.55, 0))) @ M.Rotation(.38, 4, 'Z'); W_, D_, H_ = 2.1, 1.6, 2.05
    P = lambda x, y, z: O @ V((x, y, z))
    for x in (-1, 1):
        for y in (-1, 1): plank(p, P(x * W_ / 2, y * D_ / 2, -.2), P(x * W_ / 2, y * D_ / 2, H_ + (.0 if y > 0 else .28)), .10, .10, 'wood', wood())
    def wall(a, b, gap=0, z1=H_, z2=H_):
        a, b = V((*a, 0)), V((*b, 0)); L = (b - a).length; x = 0; up = (b - a).cross(V((0, 0, 1)))
        while x < L - .03:
            w = R.uniform(.13, .22); t = (x + w / 2) / L
            if t > 1: break
            q = a.lerp(b, t); zt = z1 + (z2 - z1) * t
            if R.random() > gap: plank(p, O @ (q + V((0, 0, R.uniform(-.1, .05)))), O @ (q + V((R.uniform(-.02, .02), 0, zt - R.uniform(0, .10)))), w - .012, .025, 'wood', wood(.28), up=O.to_3x3() @ up)
            x += w
    wall((-W_ / 2, D_ / 2), (W_ / 2, D_ / 2), .04); wall((W_ / 2, -D_ / 2), (W_ / 2, D_ / 2), .06, H_ + .25, H_); wall((-W_ / 2, D_ / 2), (-W_ / 2, -D_ / 2), .22, H_, H_ + .25); wall((.10, -D_ / 2), (W_ / 2, -D_ / 2), .05, H_ + .2, H_ + .2)
    for k, z in ((-1, .35), (-1, 1.5)): plank(p, P(.12, -D_ / 2 - .03, z), P(W_ / 2, -D_ / 2 - .03, z + .02), .09, .03, 'wood', wood())
    r = Part('Roof'); n = 5
    for i in range(n):  # corrugated sheets, no two from the same place
        x0 = -W_ / 2 - .22 + i * (W_ + .44) / n; w = (W_ + .44) / n + .10; dz = .02 * (i % 2); sk = R.uniform(-.05, .05); c0 = lin(R.choice(['#7d4a2c', '#8f8b80', '#6e7a76', '#94532c', '#a39a86']), .1)
        def fn(u, v, x0=x0, w=w, dz=dz, sk=sk): x = x0 + u * w + sk * v; y = -D_ / 2 - .42 + v * (D_ + .75); return P(x, y, H_ + .35 - .28 * (y + D_ / 2) / D_ + dz + .022 * math.sin(u * w * 78) - .04 * v * v * (i == 3))
        def col(u, v, q, c0=c0): k = ss(.2, .7, .5 + .6 * nz(q.x * 2, q.y * 2, 3) + .25 * v - .1); u_ = lin('#6e3417'); m = .8 + .5 * nz(q.x * 7, q.y * 7, 1); return tuple((c0[a] * (1 - k) + u_[a] * k) * m for a in range(3)) + (1,)
        grid(r, fn, 40, 10, 'metal', col, (.6, 1.4)); r.add([v - V((0, 0, .008)) for v in r.v[-41 * 11:]], [[a - (len(r.v) - 0) + 41 * 11 if 0 else a for a in f[::-1]] for f in [[i_ * 11 + j, (i_ + 1) * 11 + j, (i_ + 1) * 11 + j + 1, i_ * 11 + j + 1] for i_ in range(40) for j in range(10)]], [[(0, 0), (.02, 0), (.02, .02), (0, .02)]] * 400, 'metal', lin('#4a3324'), True)
    for x, y in ((-.7, .3), (.5, -.2)): lathe(r, M.Translation(P(x, y, H_ + .30 - .28 * (y + D_ / 2) / D_)), [(.17, 0), (.21, .05), (.20, .13), (.16, .16), (.12, .13), (.11, .05)], 'leather', lin('#241f1b'), 20)
    # a life inside: cot, shelf, cups, a lamp still burning
    q = Part('Inside'); plank(q, P(.6, .45, .38), P(-.75, .45, .38), .62, .05, 'wood'); box(q, O @ M.Translation(V((-.05, .45, .46))), (1.3, .58, .12), 'cloth', lin('#6d5f4a'), .05); box(q, O @ M.Translation(V((.42, .45, .55))), (.32, .44, .11), 'cloth', lin('#b0a183'), .05)
    plank(q, P(-.95, .72, 1.25), P(.7, .72, 1.25), .22, .03, 'wood')
    for i in range(7): lathe(q, M.Translation(P(-.8 + i * .22, .70, 1.265)), [(0, 0), (.04 + .01 * (i % 2), 0), (.045, .10 + .03 * (i % 3)), (0, .10 + .03 * (i % 3))], 'metal', lin(R.choice(['#9a4a30', '#8d8a82', '#c9b88a', '#4d6a68']), .1), 12)
    s = Part('Board'); m = O @ M.Translation(V((.60, -D_ / 2 - .075, 1.42))) @ M.Rotation(-.05, 4, 'Y'); w, h = .46, .175; s.add([m @ V(q_) for q_ in ((-w, -.02, -h), (w, -.02, -h), (w, -.02, h), (-w, -.02, h))], [[0, 1, 2, 3]], [[(0, 0), (1, 0), (1, 1), (0, 1)]], 'board', (1, 1, 1, 1), False); box(p, m, (w * 2, .03, h * 2), 'wood', wood(), .008)
    lamp(P(-.62, -D_ / 2 - .30, H_ - .02), 'LampShack')
    c = P(-.75, -1.35, 0); ch = Part('Chair'); mm = M.Translation(c) @ M.Rotation(.9, 4, 'Z')
    for x, y in ((-.2, -.2), (.2, -.2), (-.2, .2), (.2, .2)): plank(ch, mm @ V((x, y, -.03)), mm @ V((x * .95, y * .95, .45 if y < 0 else .95)), .04, .04, 'wood')
    box(ch, mm @ M.Translation(V((0, 0, .45))), (.46, .46, .035), 'wood', wood()); [plank(ch, mm @ V((-.2, .19, z)), mm @ V((.2, .19, z)), .07, .02, 'wood', up=mm.to_3x3() @ V((0, 1, 0))) for z in (.65, .85)]; lathe(ch, mm @ M.Translation(V((.05, -.05, .467))), [(0, 0), (.04, 0), (.045, .09), (.038, .09), (.035, .01), (0, .01)], 'metal', lin('#c9c2b0'), 14)
    d = Part('Drums')
    for (x, y), cc, t in (((4.35, .35), '#44626a', 0), ((4.75, -.25), '#8d4a26', 0), ((4.05, -1.55), '#7d7a3a', 1)):
        m = M.Translation(V((x, y, height(x, y) - .03))) @ (M.Translation(V((0, 0, .27))) @ M.Rotation(1.5, 4, 'X') @ M.Translation(V((0, 0, -.42))) if t else M()); prof = [(0, .02), (.27, .0), (.285, .015), (.28, .03), (.28, .27), (.292, .285), (.28, .30), (.28, .56), (.292, .575), (.28, .59), (.28, .84), (.288, .855), (.275, .87), (.265, .85), (0, .845)]
        lathe(d, m, prof, 'paint', lin(cc, .1), 28)


def lamp(c, name):
    p = Part(name, c); c = V(c) - V((0, 0, .30)); k = lin('#3d3a35')
    lathe(p, c, [(0, 0), (.062, 0), (.066, .03), (.05, .045), (.04, .05)], 'metal', k, 14); lathe(p, c, [(.046, .17), (.06, .18), (.045, .21), (.02, .235), (0, .24)], 'metal', k, 14)
    for a in range(4): t = a * pi / 2; tube(p, [c + V((.055 * math.cos(t), .055 * math.sin(t), .03)), c + V((.055 * math.cos(t), .055 * math.sin(t), .19))], .004, 'metal', k, 5, False)
    ell(p, c + V((0, 0, .11)), (.030, .030, .055), 'lampglow', lin('#ffb45a')); tube(p, [c + V((0, 0, .235)), c + V((0, 0, .30))], .004, 'metal', k, 5)


def billboard():
    p = Part('Billboard'); O = M.Translation(V((3.15, 3.55, 0))) @ M.Rotation(-.20, 4, 'Z') @ M.Rotation(.055, 4, 'Y'); W_, H_, Z = 4.1, 2.05, 1.75; P = lambda x, y, z: O @ V((x, y, z))
    for x in (-1.45, 0, 1.45): plank(p, P(x, .16, -.4), P(x, .16, Z + H_ + .1), .13, .13, 'wood', lin('#6b5540', .2)); plank(p, P(x, .16, 1.6), P(x, 1.2, -.3), .09, .09, 'wood', lin('#6b5540', .2))
    for z in (.1, 1.0, 1.95): plank(p, P(-W_ / 2, .07, Z + z), P(W_ / 2, .07, Z + z), .10, .05, 'wood', wood())
    s = Part('Sign')
    n = 6
    for i in range(n):  # sheet panels, a few sprung
        x0, x1 = -W_ / 2 + i * W_ / n, -W_ / 2 + (i + 1) * W_ / n; curl = {2: .10, 5: .55}.get(i, .0)
        def fn(u, v, x0=x0, x1=x1, curl=curl, i=i): z = Z + v * H_; k = max(0, (1 - v) - (.35 if i == 5 else .6)) if curl else 0; return P(x0 + u * (x1 - x0) + .006, -.0 - curl * k * k * 4 + .008 * math.sin(v * 9 + i), z + curl * k * .35)
        a = len(s.v); grid(s, fn, 4, 14, 'sign', (1, 1, 1, 1), (1, 1)); s.uv[-56:] = [[((x0 + W_ / 2 + (q // 15) / 4 * (x1 - x0)) / W_, (q % 15) / 14) for q in (k - a for k in f)] for f in s.f[-56:]]
        b = len(p.v); grid(p, lambda u, v: fn(1 - u, v) + O.to_3x3() @ V((0, .012, 0)), 2, 14, 'metal', lin('#6d4a34'), (.5, 1))
    for a, b in (((-W_ / 2, Z), (W_ / 2, Z)), ((-W_ / 2, Z + H_), (W_ / 2, Z + H_))): plank(p, P(a[0], -.02, a[1]), P(b[0], -.02, b[1]), .09, .06, 'metal', lin('#5d564c'))
    for x in (-1.4, 0, 1.4): tube(p, catm([P(x, 0, Z - .02), P(x, -.45, Z - .16), P(x, -.62, Z + .0)], 4), .018, 'metal', lin('#4a453e'), 6); lathe(p, M.Translation(P(x, -.62, Z)) @ M.Rotation(-.6, 4, 'X'), [(.03, -.03), (.10, .09), (.09, .09), (.0, .0)], 'metal', lin('#5a6a66'), 12)
    q = Part('Pylon'); B = M.Translation(V((4.75, 4.35, -.1))) @ M.Rotation(.16, 4, 'Y') @ M.Rotation(.10, 4, 'X') @ M.Rotation(.4, 4, 'Z'); st = lin('#6d6a62'); HH = 6.6
    w = lambda z: .55 * (1 - z / HH) + .12; C = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; at = lambda k, z: B @ V((C[k][0] * w(z), C[k][1] * w(z), z)); zs = np.linspace(0, HH, 9)
    for k in range(4):
        plank(q, at(k, 0), at(k, HH), .055, .055, 'metal', st)
        for i in range(8): plank(q, at(k, zs[i]), at((k + 1) % 4, zs[i + 1]), .03, .02, 'metal', st); plank(q, at((k + 1) % 4, zs[i]), at(k, zs[i + 1]), .03, .02, 'metal', lin('#74492e'))
    for z, L in ((4.7, 1.5), (5.9, 1.15)):
        for s_ in (1, -1):
            if z < 5 and s_ > 0: L *= .55
            plank(q, B @ V((0, .1, z)), B @ V((s_ * L, 0, z - .05)), .05, .05, 'metal', st); plank(q, B @ V((0, .0, z + .35)), B @ V((s_ * L, 0, z - .03)), .03, .03, 'metal', st); e = B @ V((s_ * L, 0, z - .05)); lathe(q, e - V((0, 0, .24)), [(.0, 0), (.05, .02), (.03, .06), (.05, .09), (.03, .13), (.05, .16), (.02, .23)], 'paint', lin('#7a9a90'), 10)
            if s_ < 0: g = (e.x - 2.3 - z * .2, e.y + .55, .3); rope(q, e - V((0, 0, .24)), (g[0], g[1], height(g[0], min(4.9, g[1])) if 0 else 1.2 + z * .25), .9, .012, 18, lin('#2a2623'), 'leather') if z < 5 else None


def cart():
    """Built around its axle at the origin, shafts to +x; the viewer places it."""
    p = Part('Cart'); w = lin('#7d6040'); Z = .62
    for i in range(6): plank(p, (-.88, -.52 + i * .208, Z), (.88, -.52 + i * .208, Z), .20, .035, 'wood', wood(.25), up=(0, 0, 1))
    for y in (-.62, .62): plank(p, (-.92, y, Z - .06), (1.0, y, Z - .06), .10, .07, 'wood', wood()); plank(p, (-.90, y, Z + .20), (.90, y, Z + .20), .09, .025, 'wood', wood(.3), up=(0, 1, 0)); [plank(p, (x, y, Z - .05), (x, y, Z + .27), .06, .04, 'wood') for x in (-.86, 0, .86)]
    for x in (-.90, .90): plank(p, (x, -.62, Z + .14), (x, .62, Z + .14), .13, .025, 'wood', wood(.3), up=(1, 0, 0))
    for y in (-.50, .50): tube(p, catm([(.8, y, Z - .08), (1.4, y * .95, Z - .06), (2.15, y * .8, Z + .16)], 5), .032, 'wood', w, 10); wrap(p, (2.02, y * .82, Z + .115), .036, (1, 0, .3), 5)
    tube(p, [(2.0, -.42, Z + .11), (2.0, .42, Z + .11)], .026, 'wood', w, 10); plank(p, (1.25, .30, Z - .10), (1.32, .30, .02), .05, .05, 'wood')
    tube(p, [(0, -.82, .42), (0, .82, .42)], .035, 'metal', lin('#4a443d'), 10); [box(p, (0, y, .52), (.14, .08, .16), 'wood', w) for y in (-.5, .5)]
    # bedrolls, pot, a rag doll tied where Hob can see it
    for y, c in ((-.33, '#5d6a52'), (.02, '#8d5a3a'), (.36, '#6b6a78')): tube(p, [(-1.06, y - .15, Z + .06), (-1.06, y + .15, Z + .06)], .09, 'cloth', lin(c), 14)
    rope(p, (-1.0, -.55, Z + .22), (-1.0, .55, Z + .22), -.02, .012)
    lathe(p, M.Translation(V((.35, -.74, .60))) @ M.Rotation(1.45, 4, 'X'), [(0, 0), (.11, .0), (.125, .02), (.125, .12), (.135, .125), (.115, .125), (.112, .02), (0, .015)], 'metal', lin('#3f3c38'), 18)
    d = V((1.02, -.40, Z + .16)); ell(p, d + V((0, 0, .11)), (.045, .04, .048), 'cloth', lin('#d8b98e')); ell(p, d, (.045, .035, .075), 'cloth', lin('#a8423a')); [tube(p, [d + V((0, s * .03, .04)), d + V((.03, s * .10, .0))], .013, 'cloth', lin('#d8b98e'), 6) for s in (1, -1)]; [tube(p, [d + V((0, s * .02, -.05)), d + V((.02, s * .03, -.15))], .014, 'cloth', lin('#4d5a6a'), 6) for s in (1, -1)]; ell(p, d + V((-.01, 0, .13)), (.05, .046, .04), 'hair', lin('#5a3018'))
    lamp((1.42, .50, Z - .04), 'LampCart')
    for s, n in ((1, 'WheelL'), (-1, 'WheelR')):
        q = Part(n, (0, s * .74, .42)); c = V((0, s * .74, .42)); m = M.Translation(c) @ M.Rotation(pi / 2, 4, 'X')
        lathe(q, m, [(.365, -.03), (.418, -.032), (.424, -.02), (.424, .02), (.418, .032), (.365, .03), (.365, -.03)], 'metal', lin('#5a4030'), 40); lathe(q, m, [(0, -.07), (.055, -.07), (.075, -.03), (.075, .03), (.055, .07), (0, .07)], 'wood', w, 14)
        for k in range(10): a = k * pi / 5; plank(q, c + V((math.cos(a) * .06, 0, math.sin(a) * .06)), c + V((math.cos(a) * .38, 0, math.sin(a) * .38)), .036, .03, 'wood', wood(.2), up=(0, 1, 0))


def scatter():
    p = Part('Rocks'); g = Part('Grass'); keep = [((-1.2, -2.7), 1.7), ((.6, -3.3), .9), ((-2.9, -.8), 1.5), ((3.05, -.6), 1.35), ((2.0, -2.6), .6)]
    ok = lambda x, y, m=0: all(math.hypot(x - a[0], y - a[1]) > r + m for a, r in keep) and math.hypot(x, y) < edge(math.atan2(y, x)) * .97
    n = 0
    while n < 130:
        x, y = R.uniform(-5.4, 5.4), R.uniform(-5, 5)
        if not ok(x, y) or rd(x, y) < 1.1: continue
        n += 1; s = R.choice([.04, .05, .06, .08, .12, .26 if n % 6 == 0 else .1]); rock(p, (x, y, height(x, y) + s * .15), (s * R.uniform(.9, 1.5), s, s * R.uniform(.5, .8)), R.choice(['#9b8468', '#8d8372', '#a48a66']), 3 if s > .2 else 1)
    for x, y, s in ((-4.9, -3.6, .42), (-4.4, -4.0, .25), (4.9, 1.6, .38), (-1.7, 3.6, .3), (2.2, 4.6, .35), (-5.0, 1.4, .33)): rock(p, (x, y, height(x, y) + s * .2), (s * 1.3, s, s * .8), '#8f7a60', 4)
    n = 0
    while n < 250:
        x, y = R.uniform(-5.4, 5.4), R.uniform(-5, 5); d = rd(x, y)
        if not ok(x, y, -.5 if n % 7 == 0 else 0) or d < .75 or nz(x * .6, y * .6, 20) < (-.05 if d > 1.4 else -.35): continue
        n += 1; z = height(x, y); H = R.uniform(.12, .34)
        for _ in range(R.randint(6, 13)):
            a = R.uniform(0, 2 * pi); e = R.uniform(.15, .75); c = lin(R.choice(['#b89b5c', '#a3854a', '#c9b074', '#8d7a48']), .15); blade(g, (x + R.uniform(-.05, .05), y + R.uniform(-.05, .05), z - .02), (math.cos(a) * e, math.sin(a) * e, 1), H * R.uniform(.6, 1.2), .014, tuple(k * .45 for k in c[:3]) + (1,), .35, 3, 'grass', c)
    t = Part('Tree')
    def limb(a, d, L, r, k):
        pts = [a]; q = a
        for i in range(5): d = (d + V((R.uniform(-.22, .22), R.uniform(-.22, .22), R.uniform(-.06, .16)))).normalized(); q = q + d * L / 5; pts.append(q)
        tube(t, pts, [r * (1 - .10 * i) for i in range(6)], 'wood', lin('#6d5c4c', .15), 9 if k < 2 else 5)
        if k < 4:
            for _ in range(3 if k else 4): limb(pts[R.randint(2, 5)], (d + V((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-.1, .7)))).normalized(), L * R.uniform(.5, .72), r * .52, k + 1)
    limb(V((-4.85, -.35 + .9, height(-4.85, .55) - .1)), V((.12, -.05, 1)), 1.5, .13, 0)
    j = Part('Junk')
    for x, y, r in ((-.15, -4.15, 0), (2.4, -3.9, 1.2), (-2.4, -4.0, .4), (2.6, -1.95, 2), (2.35, -1.8, .2), (-3.9, -3.2, .8)):
        z = height(x, y); m = M.Translation(V((x, y, z + .045))) @ M.Rotation(r, 4, 'Z') @ M.Rotation(1.5, 4, 'X'); lathe(j, m, [(0, -.06), (.043, -.06), (.045, -.055), (.043, .055), (.045, .06), (.038, .058), (.036, -.05), (0, -.05)], 'metal', lin(R.choice(['#9a4a30', '#b0a68c', '#7a6a4a'])), 14)
    for x, y, a in ((-3.6, -3.9, .3), (-3.35, -3.75, 1.2)): c = V((x, y, height(x, y) + .11)); lathe(j, M.Translation(c) @ M.Rotation(a * .3, 4, 'X'), [(.20, -.1), (.31, -.09), (.34, -.03), (.34, .03), (.31, .09), (.20, .1), (.18, .0), (.2, -.1)], 'leather', lin('#2a2521'), 26)
    # tins laid out like a table that nobody came back to
    for k in range(9): a = V((-2.2 - .27 * k * .5, -3.55 - .2 * (k % 3), 0))
    fence = [(4.9, -4.1), (5.1, -3.1), (5.25, -1.0)]
    for x, y in fence: plank(j, (x, y, height(x, y) - .2), (x + R.uniform(-.1, .1), y, height(x, y) + .95), .08, .08, 'wood', lin('#6d5c4c'))
    for z in (.45, .8): rope(j, (4.9, -4.1, z), (5.1, -3.1, z + .05), .06, .006, 8, lin('#5a4030'), 'metal')


# ---- sculpted pieces join the same scene
objs = []   # (name, material, v, t, n, colour, origin, group)
def load(name, m=M(), only=None, prefix=None):
    d = pickle.load(open(f'/tmp/cache/{name}.pkl', 'rb')); A_ = np.array(m, np.float32)
    for l in d['layers']:
        objs.append(dict(name=(prefix or name) + '_' + l['name'], mat=l['mat'], v=l['v'] @ A_[:3, :3].T + A_[:3, 3], t=l['t'], n=l['n'] @ A_[:3, :3].T, c=l['c'], w=l.get('w'), tag=l.get('tag'), who=name if 'J' in d else None))
    return d


def small():
    """Jug and the little machine."""
    A = sc.A
    j = sc.join(.02, sc.brick((0, 0, .145), (.098, .098, .135), .035), sc.cone((0, 0, .27), (0, 0, .30), .05, .032)); j = sc.bump(j, lambda P: .003 * np.sin(P[:, 2] * 105) * (P[:, 2] < .23))
    L = [sc.Layer('Jug', j, ((-.13, -.13, -.02), (.13, .13, .36)), .008, 520, 'jug', lambda f, v, N: np.tile(sc.hexc('#ffffff'), (len(v), 1)) * (.75 + .25 * sc.smooth(.0, .25, v[:, 2]))[:, None])]
    cap = sc.join(.0, sc.cone((0, 0, .315), (0, 0, .345), .032), sc.ring((0, .0, .30), .062, .011, sc.basis((0, 1, 0), (0, 0, 1)), (1, .8))); L.append(sc.Layer('JugCap', cap, ((-.13, -.13, .2), (.13, .13, .40)), .007, 260, 'leather', lambda f, v, N: np.tile(sc.hexc('#c2602a'), (len(v), 1))))
    from machines import rusty
    b = sc.cut(.01, sc.brick((0, .02, .36), (.135, .17, .10), .045), lambda P: np.maximum(np.abs(P[:, 2] - .37) - .006, .02 - np.abs(P[:, 0])), *[sc.brick((x * .14, .02 + .05 * k, .32), (.02, .012, .035), .006) for x in (1, -1) for k in (-1, 0, 1)])
    L.append(sc.Layer('Bot_body', b, ((-.2, -.25, .2), (.2, .26, .5)), .007, 6000, 'paint', rusty('#d0c4a5', 51, .30, stripe=[(lambda v: np.abs(v[:, 1] - .09) < .03, '#c2602a')], f=9, e=.01, dust=('#9c7f5c', .2, .5, .5))))
    hd = sc.join(.012, sc.brick((0, -.215, .53), (.075, .065, .06), .03), sc.cone((0, -.27, .53), (0, -.305, .53), .062, .066), sc.cone((0, -.14, .42), (0, -.20, .50), .028), *[sc.cone((x * .05, -.19, .58), (x * .085, -.17, .70), .006, .004) for x in (1,)], sc.ball((.085, -.17, .70), .011)); hd = sc.cut(.004, hd, sc.ball((0, -.335, .53), (.052, .04, .052)))
    L.append(sc.Layer('Bot_head', hd, ((-.15, -.38, .36), (.15, -.08, .74)), .006, 5000, 'metal', rusty('#7d7768', 53, .28, f=12, e=.008, dust=None)))
    L.append(sc.Layer('Bot_eye', sc.ball((0, -.300, .53), (.048, .020, .048)), ((-.07, -.34, .47), (.07, -.27, .6)), .006, 500, 'boteye', lambda f, v, N: np.tile(sc.hexc('#ffffff'), (len(v), 1))))
    n = np.array((0, -.155, .455)); s = sc.bump(sc.join(.005, sc.ring(n, .050, .020, sc.basis((1, 0, 0), (0, 1, -.8))), sc.ring(n + (0, .008, .02), .048, .018, sc.basis((1, 0, .1), (0, 1, -.7))), sc.chain([n + (.04, -.03, -.02), n + (.07, -.05, -.10), n + (.075, -.045, -.19)], [.017, .020, .014])), lambda P: .003 * sc.noise(P, 40, 2, 1)); L.append(sc.Layer('Bot_scarf', s, (n - .24, n + .15), .005, 2600, 'cloth', lambda f, v, N: sc.paint(f, v, N, '#b8862e', .006)))
    for i, (x, y) in enumerate(((1, -1), (-1, -1), (1, 1), (-1, 1))):
        h = np.array((x * .125, .02 + y * .12, .31)); k = h + (x * .13, y * .07, .06); e = k + (x * .05, y * .03, -.20); f = np.array((e[0] + x * .015, e[1], .014))
        lg = sc.join(.004, sc.ball(h, .036), sc.cone(h, k, .017, .014), sc.ball(k, .026), sc.cone(k, e, .015, .011), sc.ball(e, .017), sc.cone(e, f, .011, .009), sc.ball(f, (.026, .026, .014)))
        L.append(sc.Layer(f'Bot_leg{i}', lg, (np.minimum(h, f) - .08, np.maximum(h, k) + .08), .0055, 1500, 'metal', rusty('#4f4c47', 60 + i, .3, f=12, e=.008, dust=('#9c7f5c', .0, .15, .6)))); L[-1].o = h
    for l in L: objs.append(dict(name=l.name, mat=l.mat, v=l.v, t=l.t, n=l.n, c=l.c, w=None, tag=None, who=None, o=getattr(l, 'o', np.array((0, -.14, .42)) if l.name in ('Bot_head', 'Bot_eye') else None)))


def occlude(args):
    """Fraction of sky each point can see."""
    T, P, N, far = args; rays = 40
    s = rs.EmbreeScene(); TriangleMesh(s, np.ascontiguousarray(T, np.float32)); g = np.random.default_rng(1); acc = np.zeros(len(P), np.float32)
    t = np.where(np.abs(N[:, 2:]) < .9, np.array([[0, 0, 1.]]), np.array([[1., 0, 0]])); t = np.cross(t, N); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); b = np.cross(N, t)
    O = (P + N * .014).astype(np.float32); F = np.full(len(P), far, np.float32)
    for k in range(rays):
        u = (k + .5) / rays; a = k * 2.39996 + g.random(len(P)) * .5; r = math.sqrt(u)
        d = (t * (r * np.cos(a))[:, None] + b * (r * np.sin(a))[:, None] + N * math.sqrt(1 - u)).astype(np.float32); acc += s.run(O, d, dists=F, query='OCCLUDED') == -1
    return acc / rays


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ground(); cliff(); plinth(); roadway(); pump(); shack(); billboard(); cart(); scatter()
    print('built', time.time() - T0, flush=True)
    for p in Part.all:
        T = []; mi = []; UV = []; idx = []
        for f, u, m in zip(p.f, p.uv, p.m):
            for i in range(1, len(f) - 1): T.append((f[0], f[i], f[i + 1])); UV.append((u[0], u[i], u[i + 1])); mi.append(m)
        v = np.array([tuple(q) for q in p.v], np.float32); T = np.array(T); g = np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]); n = np.zeros_like(v); [np.add.at(n, T[:, i], g) for i in range(3)]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        objs.append(dict(name=p.n, part=p, v=v, t=T, n=n, c=np.array(p.c, np.float32)[:, :3], o=np.array(p.o), w=None, who=None))
    SH = M.Translation(V((-3.15, 3.2, .62))) @ M.Rotation(.52, 4, 'Z') @ M.Rotation(-.16, 4, 'X') @ M.Rotation(.20, 4, 'Y')
    load('Shepherd', SH); load('Claw', M.Translation(V((-1.45, 4.45, .32))) @ M.Rotation(.5, 4, 'Z')); load('Car', M.Translation(V((4.15, -2.75, -.10))) @ M.Rotation(2.55, 4, 'Z') @ M.Rotation(.12, 4, 'X') @ M.Rotation(.07, 4, 'Y')); load('Crow'); small()
    J = {n: load(n)['J'] for n in ('Hob', 'Bex', 'Pim', 'Keeper')}
    movers = ('Cart', 'WheelL', 'WheelR', 'LampCart', 'Jug', 'Bot', 'Crow')
    def group(o):
        if o['who']: return o['who']
        for m in movers:
            if o['name'].startswith(m): return 'Cart' if m in ('WheelL', 'WheelR', 'LampCart') else m
        return 'static'
    G = {}
    for o in objs: G.setdefault(group(o), []).append(o)
    jobs = []; put = []
    for k, os_ in G.items():
        T = np.concatenate([o['v'][o['t']] for o in os_ if o.get('tag') != 'boots' and o['name'] not in ('Water', 'Grass')]); far = 1.3 if k == 'static' else .35
        ob = [o for o in os_ if o['name'] not in ('Water', 'Sign', 'Board')]; P = np.concatenate([o['v'] for o in ob]); N = np.concatenate([o['n'] for o in ob]); n = 4 if k == 'static' else 1
        jobs += [(T, P[i::n], N[i::n], far) for i in range(n)]; put.append((k, ob, len(P), n)); print(k, sum(len(o['t']) for o in os_), flush=True)
    from multiprocessing import get_context
    with get_context('fork').Pool(4) as pool: res = pool.map(occlude, jobs, chunksize=1)
    i = 0
    for k, ob, L, n in put:
        a = np.empty(L, np.float32)
        for q in range(n): a[q::n] = res[i]; i += 1
        lo = .30 if k == 'static' else .45; z = 0
        for o in ob: w = a[z:z + len(o['v'])]; z += len(w); o['c'] = o['c'] * (lo + (1 - lo) * np.clip(w * 1.12, 0, 1))[:, None]
    print('light baked', time.time() - T0, flush=True)
    mats = {}
    def mat(n): return mats.setdefault(n, bpy.data.materials.new(n)) if n not in mats else mats[n]
    arm = {}
    from people import BONES, PARENT
    for n, j in J.items():
        ad = bpy.data.armatures.new(n); ao = bpy.data.objects.new(n, ad); bpy.context.collection.objects.link(ao); bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
        for b in BONES: e = ad.edit_bones.new(f'{n}_{b}'); e.head = V(j[b]); e.tail = V(j[b]) + V((0, .08, 0)); e.roll = 0
        for b, q in PARENT.items(): ad.edit_bones[f'{n}_{b}'].parent = ad.edit_bones[f'{n}_{q}']
        bpy.ops.object.mode_set(mode='OBJECT'); arm[n] = ao
    # join the pieces that share an owner and a material, so the phone draws fewer things
    B = {}
    for o in objs:
        if o.get('part'): B[o['name']] = [o]
        else:
            k = o['name']
            if o['who']: k = f"{o['who']}_{o['mat']}_{o['tag'] or 'body'}"
            elif o['name'].split('_')[0] in ('Shepherd', 'Claw', 'Car'): k = f"{o['name'].split('_')[0]}_{o['mat']}"
            B.setdefault(k, []).append(o)
    scale = dict(cloth=3.2, leather=6.5, metal=1.6, paint=1.1, skin=5, hair=6, rock=.5)
    for name, os_ in B.items():
        o0 = os_[0]; me = bpy.data.meshes.new(name)
        if o0.get('part'):
            p = o0['part']; org = p.o; me.from_pydata([tuple(q - org) for q in p.v], [], p.f)
            for k in p.mats: me.materials.append(mat(k))
            me.polygons.foreach_set('material_index', p.m); me.polygons.foreach_set('use_smooth', p.sm); me.uv_layers.new(name='UV').data.foreach_set('uv', [c for f in p.uv for q in f for c in q]); col = o0['c']; org = np.array(p.o)
        else:
            org = np.array(o0['o']) if o0.get('o') is not None else np.zeros(3); v = np.concatenate([o['v'] for o in os_]) - org; off = np.cumsum([0] + [len(o['v']) for o in os_]); t = np.concatenate([o['t'] + off[i] for i, o in enumerate(os_)]); n = np.concatenate([o['n'] for o in os_]); col = np.concatenate([o['c'] for o in os_])
            me.from_pydata(v.tolist(), [], t.tolist()); me.materials.append(mat(o0['mat'])); me.polygons.foreach_set('use_smooth', [True] * len(t))
            g = np.abs(n[t].sum(1)); ax = g.argmax(1); P = v[t] * scale.get(o0['mat'], 1); uv = np.where((ax == 0)[:, None, None], P[..., [1, 2]], np.where((ax == 1)[:, None, None], P[..., [0, 2]], P[..., [0, 1]])); me.uv_layers.new(name='UV').data.foreach_set('uv', uv.astype(np.float32).ravel()); me.update(); me.normals_split_custom_set_from_vertices(n.tolist())
        me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[np.clip(col, 0, 1), np.ones(len(col))].astype(np.float32).ravel()); me.color_attributes.active_color_index = 0; me.color_attributes.render_color_index = 0
        ob = bpy.data.objects.new(name, me); ob.location = V(org); bpy.context.collection.objects.link(ob)
        if o0['who']:
            W = np.concatenate([o['w'] for o in os_])
            for i, b in enumerate(BONES):
                vg = ob.vertex_groups.new(name=f"{o0['who']}_{b}")
                q = np.nonzero(W[:, i] > .004)[0]; w = np.round(W[q, i], 2)
                for x in np.unique(w): vg.add(q[w == x].tolist(), float(x), 'REPLACE')
            ob.parent = arm[o0['who']]; md = ob.modifiers.new('a', 'ARMATURE'); md.object = arm[o0['who']]
    print('tris', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'objects', len(bpy.data.objects))
    bpy.ops.export_scene.gltf(filepath='/tmp/cache/scene.glb', export_format='GLB', export_yup=True, export_animations=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_materials='EXPORT', export_normals=True, export_skins=True, export_apply=False)
    if len(sys.argv) > 1: bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1], compress=True)
main()
