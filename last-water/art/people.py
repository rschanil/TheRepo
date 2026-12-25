"""The four people of the well scene, sculpted standing (the keeper sitting) with a shared bone layout."""
import sys, pickle, numpy as np
from sculpt import *

DUST = '#9c7f5c'


def joints(H=1.75, stoop=0., wide=1.):
    s = H / 1.75
    J = dict(hips=(0, 0, .95), spine=(0, -.0, 1.10), chest=(0, -.02 * stoop, 1.27), neck=(0, -.10 * stoop, 1.475), head=(0, -.15 * stoop - .01, 1.555))
    J = {k: np.array(v, float) for k, v in J.items()}
    dy = J['chest'][1] * 1.6
    for S, x in (('L', 1), ('R', -1)):
        J['arm' + S] = np.array((x * .175 * wide, dy, 1.415)); J['fore' + S] = np.array((x * .285 * wide, dy + .03, 1.165)); J['hand' + S] = np.array((x * .36 * wide, dy - .045, .935))
        J['thigh' + S] = np.array((x * .092, 0, .915)); J['shin' + S] = np.array((x * .118, -.012, .50)); J['foot' + S] = np.array((x * .125, .025, .085)); J['toe' + S] = np.array((x * .15, -.13, .03))
    return {k: v * s for k, v in J.items()}


BONES = ['hips', 'spine', 'chest', 'neck', 'head', 'armL', 'foreL', 'handL', 'armR', 'foreR', 'handR', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR']
PARENT = dict(spine='hips', chest='spine', neck='chest', head='neck', armL='chest', foreL='armL', handL='foreL', armR='chest', foreR='armR', handR='foreR', thighL='hips', shinL='thighL', footL='shinL', thighR='hips', shinR='thighR', footR='shinR')


def weights(v, J, only=None):
    W = np.zeros((len(v), len(BONES)), np.float32)
    if only:
        W[:, BONES.index(only)] = 1
        return W
    seg = dict(hips=(J['hips'], J['spine'], .13), spine=(J['spine'], J['chest'], .12), chest=(J['chest'], J['neck'], .15), neck=(J['neck'], J['head'], .06))
    for S in 'LR':
        seg['arm' + S] = (J['arm' + S], J['fore' + S], .055); seg['fore' + S] = (J['fore' + S], J['hand' + S], .05)
        seg['thigh' + S] = (J['thigh' + S], J['shin' + S], .08); seg['shin' + S] = (J['shin' + S], J['foot' + S], .06); seg['foot' + S] = (J['foot' + S], J['toe' + S], .05)
    D = np.full((len(v), len(BONES)), 9., np.float32)
    for b, (p, q, r) in seg.items(): D[:, BONES.index(b)] = cone(p, q, r)(v)
    W = np.exp(-(D - D.min(1, keepdims=True)) / .022)
    W[np.arange(len(v))[:, None], np.argsort(W, 1)[:, :-4]] = 0
    return W / W.sum(1, keepdims=True)


# ---- body pieces
def hand(J, S, curl=.55, scale=1., palm=None, fwd=None):
    x = 1 if S == 'L' else -1
    w = J['hand' + S]; d = w - J['fore' + S]; d = d / np.linalg.norm(d)
    n = np.array(palm if palm is not None else (-x, 0, -.1), float); n -= d * (d @ n); n /= np.linalg.norm(n)
    t = np.array(fwd if fwd is not None else (0, -1, 0), float); t -= d * (d @ t) + n * (n @ t); t /= np.linalg.norm(t)
    k = scale
    parts = [cone(w - d * .03 * k, w + d * .012 * k, .023 * k, .026 * k), brick(w + d * .05 * k, (.045 * k, .037 * k, .0155 * k), .014 * k, np.stack([d, t, n]).astype(np.float32))]
    for i, (o, L) in enumerate(((.03, .040), (.010, .045), (-.011, .042), (-.030, .033))):
        a = w + d * .09 * k + t * o * k
        c = curl * (1 + .12 * i)
        r = .0088 * k
        for j in range(3):
            q = a + (d * np.cos(c * (j + .35)) + n * np.sin(c * (j + .35))) * L * k * (.78 ** j)
            parts.append(cone(a, q, r, r * .92)); a = q; r *= .92
    a = w + d * .02 * k + t * .028 * k + n * .008 * k
    q = a + (d * .6 + t * .65 + n * .35) * .042 * k
    parts += [cone(a, q, .0135 * k, .011 * k), cone(q, q + (d * .9 + t * .1 + n * .5) * .034 * k, .0108 * k, .009 * k)]
    return join(.009 * k, *parts)


def handbox(J, S, k=1.):
    w = J['hand' + S]; return w - .17 * k, w + .17 * k


def skin(c, dirt=.5, ruddy=.25):
    def g(f, v, N):
        b = np.tile(hexc(c), (len(v), 1))
        b[:, 0] *= 1 + ruddy * .4 * noise(v, 30, 2, 3)
        o = paint(f, v, N, b, .006, .10, 1, .30, .7, 40)
        w = dirt * smooth(.0, .8, noise(v, 14, 4, 9))[:, None] * .55
        return o * (1 - w) + hexc('#4a3626') * w
    return g


def boot(J, S, h=.24, r=.062, sole=.02):
    a, t = J['foot' + S], J['toe' + S]; k = J['shin' + S]
    up = (k - a) / np.linalg.norm(k - a); fw = t - a; fw = fw - up * (fw @ up) * .98; fw /= np.linalg.norm(fw)
    B = np.stack([fw, np.cross(up, fw), up]).astype(np.float32)
    ground = a - up * .085
    u = join(.03, cone(a - up * .02, a + up * h, r * .86, r * 1.05), cone(ground + up * .055 - fw * .02, ground + up * .048 + fw * .12, .052, .042), ball(ground + up * .045 + fw * .15, .046))
    u = bump(u, lambda P: .0035 * noise(P, (18, 18, 46), 2, 4) - .006 * np.exp(-((((P - a) @ up) - h * .99) / .016) ** 2))
    lace = join(0, *[cone(a + up * (.02 + i * .03) + fw * (.052 + .002 * i) + np.cross(up, fw) * .028 * s, a + up * (.045 + i * .03) + fw * (.05 + .002 * i) - np.cross(up, fw) * .028 * s, .0042) for i in range(int(h / .03) - 1) for s in (1, -1)])
    base = brick(ground + up * .012 + fw * .055, (.135, .05, .013), .012, B)
    heel = brick(ground + up * .014 - fw * .045, (.036, .046, .017), .008, B)
    return join(.006, u, lace), join(0, base, heel)


def foot(J, S):
    a, t = J['foot' + S], J['toe' + S]; k = J['shin' + S]
    up = (k - a) / np.linalg.norm(k - a); fw = t - a; fw -= up * (fw @ up) * .98; fw /= np.linalg.norm(fw)
    sd = np.cross(up, fw) * (1 if S == 'R' else -1)
    g = a - up * .085
    p = [cone(a + up * .16, a - up * .01, .034, .030), ball(g + up * .032 - fw * .03, (.03, .03, .03)), cone(g + up * .045, g + up * .025 + fw * .10, .034, .024), cone(g + up * .022 + fw * .10 + sd * .018, g + up * .022 + fw * .105 - sd * .026, .022, .017)]
    for i, (o, L, r) in enumerate(((.026, .05, .0125), (.008, .048, .0095), (-.008, .042, .009), (-.022, .034, .0085), (-.034, .026, .008))):
        p.append(cone(g + up * .02 + fw * .11 + sd * o, g + up * .012 + fw * (.115 + L) + sd * o * 1.05, r, r * .95))
    return join(.012, *p)


def trousers(J, r=(.092, .072, .064), low=.0, seed=1):
    p = [ball(J['hips'] + (0, .012, -.015), (.15, .115, .12))]
    for S in 'LR':
        a = J['foot' + S] + (J['shin' + S] - J['foot' + S]) * low
        p += [cone(J['thigh' + S], J['shin' + S], r[0], r[1]), cone(J['shin' + S], a, r[1], r[2])]
    f = join(.035, *p)
    kn = [J['shinL'], J['shinR']]; an = [J['footL'], J['footR']]
    def fold(P):
        w = sum(np.exp(-((P - k) ** 2).sum(1) / .012) for k in kn) + .9 * sum(np.exp(-((P - k - (0, 0, .07)) ** 2).sum(1) / .016) for k in an) + .35
        return w * .0085 * noise(P, (9, 9, 34), 2, seed) + .004 * noise(P, 10, 3, seed + 3)
    return bump(f, fold)


def torso(J, w=1., depth=1., sleeve=(.066, .055, .048), long=0., seed=2, open_front=False, sleeves=True, cuff=.9, sh=.078):
    c, h, n = J['chest'], J['hips'], J['neck']
    p = [ball(c + (0, .012, .035), (.165 * w, .118 * depth, .175)), ball(J['spine'] + (0, .005, 0), (.145 * w, .108 * depth, .17)), ball(h + (0, .008, .03), (.155 * w, .118 * depth, .10)), cone(n + (-.045, .015, -.04), n + (.045, .015, -.04), .062)]
    for S in 'LR':
        a, e, d = J['arm' + S], J['fore' + S], J['hand' + S]
        p.append(ball(a + (-.02 if a[0] > 0 else .02, .005, -.012), sh))
        if sleeves: p += [cone(a, e, sleeve[0] + .008, sleeve[1]), cone(e, e + (d - e) * cuff, sleeve[1], sleeve[2])]
    f = join(.04, *p)
    if long:
        z0, z1 = h[2] + .10, h[2] - long; cy = h[1] + .008
        def skirt(P):
            t = np.clip((z0 - P[:, 2]) / (z0 - z1), 0, 1)
            a = np.arctan2(P[:, 0], P[:, 1] - cy)
            R = .148 * w + (.27 * long + .01) * t + t * (.017 * np.sin(a * 7 + 3 * noise(P, 3, 2, seed)) + .008 * np.sin(a * 15 + 1.))
            q = np.hypot(P[:, 0], (P[:, 1] - cy) / .86) - R
            d = np.abs(q + .012) - .012
            d = np.maximum(d, P[:, 2] - z0)
            d = np.maximum(d, z1 + .025 * noise(P, 9, 2, seed + 5) - P[:, 2]) * .8
            if open_front: d = np.maximum(d, .075 * smooth(.05, 1, t) - np.where(P[:, 1] < cy, np.abs(P[:, 0]), 9))
            return d
        f = join(.022, f, skirt)
    el = [J['foreL'], J['foreR']]; ar = [J['armL'], J['armR']]
    def fold(P):
        w_ = sum(np.exp(-((P - k) ** 2).sum(1) / .009) for k in el) + .6 * sum(np.exp(-((P - k) ** 2).sum(1) / .012) for k in ar)
        return (.4 + w_) * .0095 * noise(P, (13, 13, 26), 2, seed) + .005 * noise(P, (5, 5, 14), 3, seed + 2)
    return bump(f, fold)


def scarf(n, R=.082, r=.026, turns=3, seed=0, drop=None, tilt=-.25):
    rng = np.random.default_rng(seed); p = []
    for i in range(turns):
        B = basis((1, rng.uniform(-.1, .1), rng.uniform(-.2, .2)), (0, 1, tilt + rng.uniform(-.15, .15)))
        p.append(ring(n + (0, -.004, -.025 + .021 * i), R * (1.06 - .06 * i), r * rng.uniform(.85, 1.1), B, (1, .95)))
    if drop: p += [chain([n + np.array(q) for q in d], [r * .9, r * 1.1, r * 1.0, r * .85][:len(d)]) for d in drop]
    return bump(join(.007, *p), lambda P: .0045 * noise(P, (40, 40, 22), 2, seed) + .0016 * np.sin(P[:, 2] * 420 + 6 * noise(P, 9, 2, 1)))


def strap(J, r=.158, w=.022, side=1, seed=0):
    """Band across the chest and back, following the coat surface."""
    c = J['chest'] + (0, .012, -.02); nrm = np.array((side * .72, 0, .69)); nrm /= np.linalg.norm(nrm)
    return lambda body: (lambda P: np.maximum(np.abs(body(P) - .004) - .006, np.abs((P - c) @ nrm.astype(np.float32)) - w))


def belt(J, body, dz=.055, w=.024):
    z = J['hips'][2] + dz
    return lambda P: np.maximum(np.abs(body(P) - .004) - .008, np.abs(P[:, 2] - z - .03 * P[:, 1]) - w) + .3 * np.maximum(0, np.abs(P[:, 0]) - .21)


# ---- heads: local frame, face to -y, origin between the ears
def head(age=.3, gaunt=.3, nose=1., jaw=1., brow=1., smile=0., mouth_open=0., eye=1.):
    p = [ball((0, .018, .035), (.074, .092, .082)), ball((0, -.03, .0), (.062, .062, .078)), cone((-.028 * jaw, -.045, -.068), (.028 * jaw, -.045, -.068), .030 * (1 - .1 * gaunt)), ball((0, -.074, -.088), (.021, .016, .017))]
    for x in (1, -1):
        p += [cone((x * .054 * jaw, .0, -.038), (x * .030 * jaw, -.05, -.078), .021), ball((x * .047, -.057, -.012), (.022, .02, .016 + .003 * gaunt))]
    p.append(cone((0, .025, -.05), (0, .035, -.15), .050 - .004 * gaunt, .056))
    f = join(.024, *p)
    f = join(.012, f, cone((-.040, -.077, .030), (.040, -.077, .030), .0125 * brow), cone((0, -.088, .012), (0, -.082, .034), .011))
    socks = [ball((x * .0315, -.093, .010), (.022, .017, .0145)) for x in (1, -1)]
    cheeks = [ball((x * .068, -.075, -.045), (.020, .030 * (.6 + gaunt), .026)) for x in (1, -1)]
    f = cut(.013, f, *socks)
    if gaunt > .05: f = cut(.024, f, *[bump(c, lambda P: np.full(len(P), .012 * (1 - gaunt), np.float32)) for c in cheeks])
    f = join(.008, f, cone((0, -.088, .020), (0, -.106 - .006 * nose, -.018), .0085, .0105 * nose), ball((0, -.108 - .005 * nose, -.022), (.0125 * nose, .0115, .0105)), *[ball((x * .0125 * nose, -.097, -.025), (.0085, .010, .008)) for x in (1, -1)])
    f = cut(.004, f, *[ball((x * .0065, -.104, -.0325), (.0036, .006, .004)) for x in (1, -1)])
    # eyelids wrap the eyeballs, leaving a slit
    lids = []
    for x in (1, -1):
        c = np.array((x * .0315, -.0745, .009))
        lids += [cut(.0015, ball(c, .0152), lambda P, c=c: np.maximum(np.abs(P[:, 2] - c[2] + .0008 + 9 * (P[:, 0] - c[0]) ** 2 * .9) - .0047 * eye, P[:, 1] - c[1] + .004))]
        lids.append(cone(c + (-.013, -.0085, -.0095), c + (.013, -.0065, -.0105), .0035 + .0022 * age))
    f = join(.005, f, *lids)
    s = smile * .010
    f = join(.007, f, cone((-.021, -.0850, -.0505 + s), (0, -.0950, -.0478), .0038, .0056), cone((.021, -.0850, -.0505 + s), (0, -.0950, -.0478), .0038, .0056), cone((-.011, -.0868, -.0592 + s * .5), (.011, -.0868, -.0592 + s * .5), .0060), ball((0, -.070, -.052), (.034, .020, .020)))
    m = .0014 + .006 * mouth_open
    f = cut(.0022, f, chain([(-.025, -.087, -.0545 + s * 1.3), (-.011, -.099, -.0540), (.011, -.099, -.0540), (.025, -.087, -.0545 + s * 1.3)], [m * .8, m, m, m * .8]))
    ears = []
    for x in (1, -1):
        B = basis((0, 1, .15), (.0, -.15, 1)); c = np.array((x * .0765, .012, .006))
        ears.append(cut(.004, ball(c, (.0085, .019, .030)), ball(c + (x * .008, -.003, .001), (.006, .010, .019))))
    f = join(.005, f, *ears)
    def wr(P):
        fr = (P[:, 1] < -.02)
        a = .0011 * np.sin(P[:, 2] * 620 + 3 * noise(P, 22, 2, 2)) * smooth(.045, .055, P[:, 2]) * smooth(.095, .085, P[:, 2])
        crow = sum(np.exp(-((P - (x * .056, -.062, .008)) ** 2).sum(1) / .00016) for x in (1, -1)) * .0012 * np.sin(np.arctan2(P[:, 2] - .008, np.abs(P[:, 0]) - .045) * 9)
        lab = sum(np.exp(-(cone((x * .017, -.098, -.024), (x * .034, -.078, -.056), .0)(P) / .0042) ** 2) for x in (1, -1)) * .0032
        return fr * age * (a + crow + lab) + .0009 * noise(P, 60, 2, 5)
    return bump(f, wr)


def face(c, stubble=0., dirt=.4, crease=.8, brows='#2b2019', lips='#8a4a3c', bar=0., brow_z=.034):
    def g(f, v, N):
        b = np.tile(hexc(c), (len(v), 1))
        def tint(p, r, col, k):
            w = (k * np.exp(-(((v - A(*p)) / r) ** 2).sum(1)))[:, None]; b[:] = b * (1 - w) + b * hexc(col) * 2.2 * w
        for x in (1, -1):
            tint((x * .045, -.07, -.018), .024, '#d06a50', .22); tint((x * .08, .012, .006), .024, '#d06a50', .3); tint((x * .032, -.085, .004), .017, '#8a6070', .7)
        tint((0, -.112, -.02), .014, '#e0705a', .25)
        o = paint(f, v, N, b, .0035, .06, 1, .22, crease, 60)
        m = (np.exp(-(cone((-.019, -.093, -.054), (.019, -.093, -.054), .001)(v) / .0065) ** 2) * .75)[:, None]
        o = o * (1 - m) + hexc(lips) * m
        for x in (1, -1):
            w = np.exp(-(cone((x * .014, -.092, brow_z - .001), (x * .050, -.078, brow_z + .003), .001)(v) / .0048) ** 2) * (.65 + .35 * noise(v, (300, 60, 90), 2, 1))
            w = np.clip(w * 1.1, 0, .92)[:, None]; o = o * (1 - w) + hexc(brows) * w
        if stubble:
            w = stubble * smooth(-.028, -.05, v[:, 2]) * smooth(.02, -.01, v[:, 1]) * smooth(-.125, -.10, v[:, 2]) * (.7 + .3 * noise(v, 260, 1, 4))
            w = np.clip(w, 0, .8)[:, None]; o = o * (1 - w) + hexc(brows) * .8 * w
        w = (dirt * smooth(.15, .95, noise(v, 17, 4, 12)) * .7)[:, None]
        o = o * (1 - w) + hexc('#3f2e20') * w
        return np.clip(o, .002, 1)
    return g


def eyes(iris):
    f = join(0, *[ball((x * .0315, -.0745, .009), .0138) for x in (1, -1)])
    def col(f_, v, N):
        c = np.tile(hexc('#cfc4b4'), (len(v), 1))
        for x in (1, -1):
            d = np.hypot(v[:, 0] - x * .0315, v[:, 2] - .0085); front = v[:, 1] < -.078
            c[front & (d < .0062)] = hexc(iris); c[front & (d < .0030)] = .004
        return c
    return f, col


def hair_streak(f, k=.006, fr=(170, 60, 25), seed=0):
    return bump(f, lambda P: k * noise(P, fr, 2, seed))


class Person:
    def __init__(s, name, J): s.name, s.J, s.L = name, J, []
    def add(s, name, f, box, h, tris, mat, colour, bone=None, tag='body'):
        s.L.append(Layer(name, f, box, h, tris, mat, colour, bone, tag))
    def head(s, *a, B=None, k=1., **kw):
        """Layers written in head space, moved onto the head joint."""
        s.L.append(Layer(*a, **kw, bone='head')); l = s.L[-1]
        if B is not None: l.v, l.n = l.v @ B, l.n @ B
        l.v = l.v * k + (s.J['head'] + (0, -.012, .095)).astype(np.float32)
    def save(s):
        out = [dict(name=l.name, mat=l.mat, tag=l.tag, v=l.v, t=l.t, n=l.n, c=l.c, w=weights(l.v, s.J, l.bone)) for l in s.L]
        pickle.dump(dict(name=s.name, J=s.J, layers=out), open(f'/tmp/cache/{s.name}.pkl', 'wb'))
        print(s.name, sum(len(l.t) for l in s.L), 'tris', flush=True)


HB = ((-.13, -.15, -.16), (.13, .15, .16))
def pt(col, **k):
    a = dict(dust=(DUST, .05, .7, .75)); a.update(k)
    return lambda f, v, N: paint(f, v, N, col, **a)


def feet(P, J, col, sole='#1d1713', h=.24, r=.062, tag='body', pad=.0):
    for S in 'LR':
        u, b = boot(J, S, h, r); c = (J['foot' + S] + J['toe' + S]) / 2
        P.add('boot' + S, u, (c - .24, c + .24 + np.array((0, 0, h))), .005, 5000, 'leather', pt(col, dust=(DUST, .0, .22, .6), dry=.8), tag=tag)
        P.add('sole' + S, b, (c - .24, c + .24), .005, 700, 'leather', pt(sole, dust=(DUST, .0, .1, .5)), 'foot' + S, tag=tag)


def hob():
    J = joints(1.70, 1.25, .95); P = Person('Hob', J)
    P.add('trousers', trousers(J, (.085, .068, .062), .15), ((-.3, -.25, .05), (.3, .25, 1.15)), .008, 8000, 'cloth', pt('#4b4238'))
    feet(P, J, '#46382c', h=.20)
    cap_ = torso(J, .98, 1.05, (.066, .058, .056), .42, 3, True, cuff=.86)
    def coat(f, v, N):
        b = np.tile(hexc('#7a5f3c'), (len(v), 1))
        patch = np.zeros(len(v), bool)
        for c, r, col in (((.12, -.12, .70), .062, '#5a6a68'), ((-.17, -.10, 1.02), .05, '#8a4b35'), ((.23, -.1, 1.12), .05, '#4c4a3a')):
            q = np.abs(v - A(*c)); m = (q[:, 0] < r) & (q[:, 2] < r * 1.1) & (q[:, 1] < .13); b[m] = hexc(col); patch |= m
        seam = np.abs(np.abs(v[:, 0]) - .022) < .006
        b[seam & (v[:, 1] < -.02) & (v[:, 2] > .8)] *= .45
        return paint(f, v, N, b, .014, .26, 4, .5, .8, 8, dust=(DUST, .35, .95, .6))
    P.add('coat', cap_, ((-.5, -.42, .45), (.5, .35, 1.6)), .007, 26000, 'cloth', coat)
    P.add('strap', strap(J, side=-1)(cap_), ((-.3, -.4, .9), (.3, .3, 1.55)), .006, 1600, 'leather', pt('#33241a'))
    bag = J['hips'] + (.20, .05, .02)
    P.add('bag', join(.02, brick(bag, (.045, .10, .085), .025), brick(bag + (.012, 0, .035), (.045, .105, .055), .02)), (bag - .16, bag + .16), .006, 1500, 'cloth', pt('#5b5f45'), 'hips')
    n = J['neck'] + (0, -.02, .015)
    P.add('scarf', scarf(n, .080, .027, 3, 4, [[(.03, -.09, -.03), (.05, -.135, -.12), (.06, -.15, -.24), (.07, -.145, -.34)]]), (n - .42, n + .2), .006, 5000, 'cloth', pt('#7d2f26', dust=(DUST, .5, 1.1, .2)), 'chest')
    for S in 'LR':
        P.add('hand' + S, hand(J, S, .75), handbox(J, S), .004, 2400, 'skin', skin('#a9775a', .5), 'hand' + S)
        w = J['hand' + S]; d = w - J['fore' + S]; d /= np.linalg.norm(d)
        P.add('glove' + S, bump(join(.01, cone(w - d * .06, w + d * .03, .034, .034), cone(w + d * .03, w + d * .07, .034, .036)), lambda Q: .002 * np.sin(Q[:, 2] * 500)), handbox(J, S), .005, 700, 'cloth', pt('#3b3a36'), 'hand' + S)
    f = head(.95, .8, 1.25, .95, 1.1)
    P.head('face', f, HB, .0028, 9000, 'skin', face('#b88c6c', 0, .35, .8, '#b9b0a4'))
    e, c = eyes('#4c6a78'); P.head('eyes', e, HB, .0025, 1200, 'eye', c)
    beard = join(.02, cone((-.062, -.005, -.045), (-.030, -.062, -.085), .020, .030), cone((.062, -.005, -.045), (.030, -.062, -.085), .020, .030), cone((0, -.078, -.082), (.004, -.090, -.150), .034, .016), cone((-.020, -.074, -.080), (-.014, -.085, -.135), .028, .014), cone((.020, -.074, -.080), (.020, -.085, -.140), .028, .014))
    beard = cut(.006, beard, ball((0, -.106, -.054), (.025, .018, .0085)))
    mo = join(.005, *[chain([(x * .003, -.106, -.036), (x * .018, -.103, -.041), (x * .034, -.088, -.060)], [.007, .0085, .005]) for x in (1, -1)])
    P.head('beard', hair_streak(join(.004, beard, mo), .0075, (170, 90, 28), 2), HB, .003, 6000, 'hair', pt('#b8aea0', e=.006, dust=None, cav=.85))
    P.head('sidehair', hair_streak(cut(.005, ball((0, .035, .015), (.086, .080, .072)), brick((0, -.10, 0), (.2, .085, .2))), .007, (150, 150, 30), 3), HB, .004, 1500, 'hair', pt('#a59c90', e=.006, dust=None))
    cap = join(.012, cut(.004, ball((0, .020, .055), (.090, .106, .088)), brick((0, 0, -.03), (.2, .2, .075))), ring((0, .016, .052), .090, .0165, None, (.96, 1.12)), ball((0, .03, .143), (.016, .016, .012)))
    P.head('cap', bump(cap, lambda Q: .0018 * np.sin(np.arctan2(Q[:, 0], Q[:, 1]) * 46)), ((-.13, -.15, -.03), (.13, .16, .18)), .0032, 7500, 'cloth', pt('#3f4a4c', e=.007, dust=None))
    P.save()


def bex():
    J = joints(1.76, .15, .98); P = Person('Bex', J)
    P.add('trousers', trousers(J, (.092, .070, .056), .3, 5), ((-.3, -.25, .05), (.3, .25, 1.15)), .008, 9000, 'cloth', pt('#3d4236'))
    feet(P, J, '#2a211b', h=.30, r=.066)
    body = torso(J, .90, .92, (.054, .046, .042), .0, 9, sh=.060)
    def jk(f, v, N):
        b = np.tile(hexc('#4a2d22'), (len(v), 1))
        b[v[:, 2] < J['hips'][2] + .02] = hexc('#3a241c')
        return paint(f, v, N, b, .012, .3, 4, 1.1, .8, 8, dust=(DUST, .3, 1.1, .35))
    P.add('jacket', body, ((-.5, -.3, .85), (.5, .3, 1.6)), .006, 17000, 'leather', jk)
    P.add('zip', lambda Q: np.maximum(np.maximum(np.abs(body(Q) - .003) - .006, np.abs(Q[:, 0] - .014) - .006), Q[:, 1]), ((-.04, -.25, .9), (.07, 0, 1.5)), .004, 900, 'metal', pt('#a89a80', dust=None), 'chest')
    col = J['neck'] + (0, .005, -.035)
    P.add('collar', join(.01, cut(.01, ring(col, .085, .022, basis((1, 0, 0), (0, 1, -.3)), (1, .95)), brick(col + (0, -.11, 0), (.03, .05, .06)))), (col - .16, col + .16), .005, 1500, 'leather', pt('#3a241b', dry=1.1, dust=None), 'chest')
    P.add('neck', scarf(J['neck'] + (0, -.004, .01), .070, .018, 2, 7, [[(0, -.075, -.01), (.0, -.105, -.06), (.01, -.10, -.10)]]), (J['neck'] - .2, J['neck'] + .2), .005, 2500, 'cloth', pt('#a08a5c', dust=None), 'neck')
    P.add('belt', join(0, belt(J, body, .03, .024), brick(J['hips'] + (0, -.125, .028), (.03, .012, .024), .004)), ((-.24, -.2, .85), (.24, .2, 1.1)), .005, 2200, 'leather', pt('#1f1813', dry=1.), 'hips')
    h = J['hips'] + (-.185, -.01, -.09)
    P.add('holster', join(.01, brick(h, (.018, .042, .085), .014), brick(h + (.005, 0, .09), (.012, .025, .04), .008)), (h - .18, h + .18), .005, 900, 'leather', pt('#2b1d15', dry=1.), 'thighR')
    P.add('grip', join(.004, brick(h + (0, .035, .10), (.012, .017, .034), .006, basis((1, 0, 0), (0, 1, -.35))), brick(h + (0, -.005, .092), (.013, .045, .016), .004)), (h - .18, h + .18), .004, 500, 'metal', pt('#4a4a4c', dust=None), 'thighR', tag='gunin')
    for i, dx in enumerate((.1, .15)):
        q = J['hips'] + (dx, -.105 + i * .02, -.01); P.add(f'pouch{i}', brick(q, (.026, .024, .038), .010), (q - .07, q + .07), .005, 350, 'leather', pt('#4d3a26'), 'hips')
    # shoulder plate cut from machine casing
    a = J['armL'] + (.028, 0, .012); B = basis((.86, 0, .5), (0, 1, 0))
    for i in range(3):
        c = a + (.022 * i, 0, -.048 * i)
        sh = cut(.004, ball(c, (.090 - .006 * i, .098 - .006 * i, .082)), ball(c + (-.010, 0, -.012), (.086 - .006 * i, .094 - .006 * i, .080)), brick(c + (-.11, 0, 0), (.09, .2, .2)), brick(c + (0, 0, -.095), (.2, .2, .075)))
        def pc(f, v, N, i=i):
            b = np.tile(hexc('#c9c2ae' if i else '#c46a2c'), (len(v), 1)); r = smooth(.1, .5, noise(v, 22, 4, 3 + i)); b = b * (1 - r[:, None]) + hexc('#5a2e18') * r[:, None]
            return paint(f, v, N, b, .008, .15, 2, .9, .7, 20)
        P.add(f'plate{i}', sh, (c - .16, c + .16), .005, 900, 'metal', pc, 'armL')
    for S in 'LR':
        P.add('hand' + S, hand(J, S, .6 if S == 'L' else .85, .96), handbox(J, S), .004, 2400, 'skin', skin('#8c5a3e', .5), 'hand' + S)
        w = J['hand' + S]; d = w - J['fore' + S]; L = np.linalg.norm(d); d /= L
        P.add('wrap' + S, bump(cone(w - d * .15, w + d * .012, .050, .031), lambda Q, w=w, d=d: -.0035 * np.abs(np.sin(((Q - w) @ d) * 130 + 2 * Q[:, 0] * 30))), (w - .22, w + .22), .005, 1300, 'cloth', pt('#9b8c70', dust=None), 'fore' + S)
    P.head('face', head(.12, .42, .80, .80, .62, eye=1.12), HB, .0028, 9000, 'skin', face('#9a6a4a', 0, .30, .55, '#17100c', '#7a3f34'))
    e, c = eyes('#3a5a34'); P.head('eyes', e, HB, .0025, 1200, 'eye', c)
    scalp = cut(.004, ball((0, .022, .038), (.0785, .0965, .0865)), brick((0, -.112, .0), (.2, .055, .062)), brick((0, 0, -.09), (.2, .2, .075)), *[ball((x * .08, .008, .004), (.02, .024, .034)) for x in (1, -1)])
    P.head('buzz', hair_streak(scalp, .0014, 220, 3), HB, .003, 3500, 'hair', pt('#1c1411', e=.006, dust=None, dry=.7))
    locks = []; rg = np.random.default_rng(3)
    for i in range(46):
        t = i / 45; y = -.066 + .165 * t; z = .040 + .0865 * np.sqrt(max(0, 1 - ((y - .022) / .098) ** 2)); x = rg.uniform(-.020, .032); sw = rg.uniform(.02, .055)
        locks.append(chain([(x, y, z - .012), (x + sw * .5, y - .012 + .03 * t, z + .022), (x + sw * 1.15, y - .018 + .06 * t, z + .012 - .01 * rg.random()), (x + sw * 1.6, y - .014 + .07 * t, z - .022)], [.014, .012, .009, .003]))
    P.head('hair', hair_streak(join(.004, *locks), .003, (160, 60, 60), 6), ((-.13, -.17, 0), (.18, .22, .2)), .003, 6500, 'hair', pt('#231712', e=.006, dust=None, dry=.9))
    P.save()


def pim():
    J = joints(1.56, .1, .92); P = Person('Pim', J)
    P.add('trousers', trousers(J, (.090, .078, .076), .42, 8), ((-.3, -.25, .1), (.3, .25, 1.05)), .007, 5500, 'cloth', pt('#6b5a42'))
    for S in 'LR':
        c = (J['foot' + S] + J['toe' + S]) / 2
        P.add('foot' + S, foot(J, S), (c - .22, c + .26), .004, 3000, 'skin', skin('#a06a48', 1.), tag='bare')
        k = J['foot' + S] + (J['shin' + S] - J['foot' + S]) * .43
        P.add('cuff' + S, bump(ring(k, .072, .015), lambda Q: .004 * noise(Q, 40, 2)), (k - .12, k + .12), .006, 700, 'cloth', pt('#5a4a36'), 'shin' + S)
    t = J['footR'] + np.array((-.012, -.10, -.05)); P.add('bandage', bump(ball(t, (.044, .036, .036)), lambda Q: -.003 * np.abs(np.sin(Q[:, 1] * 220 + Q[:, 0] * 60))), (t - .1, t + .1), .004, 700, 'cloth', lambda f, v, N: paint(f, v, N, np.where((noise(v, 24, 2, 4) > .35)[:, None], hexc('#7a3022'), hexc('#a8987c')), .008), 'footR', tag='bare')
    # the dead man's boots, a size too big; hidden until they are taken
    feet(P, J, '#6e2f1a', h=.22, r=.066, tag='boots')
    body = torso(J, .94, 1.0, (.060, .058, .054), .13, 12, sh=.062)
    def hd(f, v, N):
        b = np.tile(hexc('#3f7a76'), (len(v), 1)); b[np.abs(v[:, 2] - J['chest'][2] - .02 + .0) < .035] = hexc('#b9954a')
        q = np.abs(v - A(.1, -.12, .93)); b[(q[:, 0] < .045) & (q[:, 2] < .05) & (q[:, 1] < .1)] = hexc('#7a4f35')
        return paint(f, v, N, b, .012, .22, 4, .5, .8, 8, dust=(DUST, .5, 1.1, .45))
    P.add('hoodie', body, ((-.5, -.35, .65), (.5, .35, 1.45)), .006, 22000, 'cloth', hd)
    n = J['neck']; hood = join(.02, ring(n + (0, .015, -.02), .082, .028, basis((1, 0, 0), (0, 1, .55)), (1.05, 1)), ball(n + (0, .105, -.035), (.085, .055, .075)))
    P.add('hood', bump(hood, lambda Q: .006 * noise(Q, (14, 14, 26), 2, 4)), (n - .24, n + .24), .006, 3000, 'cloth', pt('#35706c', dust=None), 'chest')
    P.add('strings', join(0, *[chain([n + (x * .03, -.088, -.03), n + (x * .034, -.106, -.09), n + (x * .036, -.112, -.15)], .0045) for x in (1, -1)]), (n - .22, n + .12), .004, 400, 'cloth', pt('#d8cbb0', dust=None), 'chest')
    k = J['chest'] + (0, .185, -.02)
    pk = join(.02, brick(k, (.115, .065, .15), .04), brick(k + (0, .06, -.045), (.08, .03, .07), .02))
    P.add('pack', bump(pk, lambda Q: .005 * noise(Q, 12, 3, 5)), (k - .24, k + .24), .007, 2600, 'cloth', pt('#7a4a2c'), 'chest')
    P.add('roll', bump(cone(k + (-.15, .0, .185), k + (.15, .0, .185), .052), lambda Q: .004 * noise(Q, (30, 14, 14), 2, 1)), (k - .24, k + .30), .007, 1200, 'cloth', pt('#8d8468'), 'chest')
    P.add('aerial', join(0, cone(k + (.10, .03, .1), k + (.13, .05, .62), .005, .003), ball(k + (.13, .05, .62), .010), brick(k + (.10, .05, .08), (.03, .025, .05), .008)), (k - (.05, .1, .1), k + (.25, .15, .68)), .004, 900, 'metal', pt('#8d8a80', dust=None), 'chest')
    P.add('straps', join(0, *[(lambda Q, x=x: np.maximum(np.abs(body(Q) - .004) - .007, np.abs(Q[:, 0] - x * .085) - .016) + np.maximum(0, J['chest'][2] - .12 - Q[:, 2])) for x in (1, -1)]), ((-.2, -.3, .9), (.2, .3, 1.4)), .006, 1500, 'leather', pt('#3a2a1c', dust=None), 'chest')
    for S in 'LR': P.add('hand' + S, hand(J, S, .5, .9), handbox(J, S), .004, 2400, 'skin', skin('#a8734f', .6), 'hand' + S)
    P.head('face', head(.0, .0, .62, .70, .32, .8, eye=1.22), HB, .0028, 9000, 'skin', face('#b98662', 0, .30, .42, '#2c1a10', '#99523f'), k=1.03)
    e, c = eyes('#5a3a1c'); P.head('eyes', e, HB, .0025, 1200, 'eye', c, k=1.03)
    rg = np.random.default_rng(8); lk = [cut(.004, ball((0, .024, .042), (.083, .098, .090)), brick((0, -.13, -.02), (.2, .075, .085)), brick((0, 0, -.12), (.2, .2, .09)))]
    for i in range(120):
        a, b = rg.uniform(0, 6.28), rg.uniform(.0, 1.25)
        d = np.array((np.sin(b) * np.cos(a), np.sin(b) * np.sin(a), np.cos(b)))
        p = np.array((0, .024, .042)) + d * (.080, .095, .088)
        if p[1] < -.055 and p[2] < .072: continue
        g = np.array((d[0] * .5 + rg.uniform(-.5, .5), d[1] * .5 + rg.uniform(-.45, .3), -.35)); L = rg.uniform(.028, .05)
        lk.append(chain([p - d * .01, p + d * .017 + g * L * .5, p + d * .012 + g * L * 1.35], [.012, .010, .002]))
    P.head('hair', hair_streak(join(.004, *lk), .003, 90, 6), ((-.15, -.17, -.09), (.15, .19, .19)), .0032, 7500, 'hair', pt('#4a2c18', e=.006, dust=None, dry=.9), k=1.03)
    gB = basis((1, 0, 0), (0, .97, .25)); g0 = np.array((0, .02, .078))
    P.head('gband', ring(g0, .092, .009, gB, (.95, 1.1)), ((-.14, -.16, 0), (.14, .18, .16)), .0035, 1300, 'leather', pt('#2a1f18', dust=None), k=1.03)
    gl = join(.003, *[join(0, cone((x * .034, -.082, .060), (x * .036, -.108, .064), .026, .0245)) for x in (1, -1)], cone((-.01, -.09, .062), (.01, -.09, .062), .007))
    gl = cut(.001, gl, *[cone((x * .0365, -.1, .0632), (x * .038, -.15, .070), .0195) for x in (1, -1)])
    P.head('gog', gl, ((-.1, -.16, .02), (.1, -.03, .11)), .003, 2600, 'metal', pt('#8a5a2c', dust=None, e=.005), k=1.03)
    P.head('glens', join(0, *[ball((x * .0362, -.112, .0645), (.020, .013, .020)) for x in (1, -1)]), ((-.1, -.16, .02), (.1, -.03, .11)), .003, 700, 'glass', lambda f, v, N: np.tile(hexc('#c98a2a'), (len(v), 1)), k=1.03)
    P.save()


def keeper():
    # sitting with his back to the pump, one knee up, facing -y
    J = dict(hips=(0, 0, .13), spine=(.0, .045, .27), chest=(.0, .075, .44), neck=(.0, .055, .645), head=(.005, .03, .715),
             armL=(.180, .055, .585), foreL=(.265, -.02, .345), handL=(.085, -.150, .285), armR=(-.180, .06, .585), foreR=(-.300, .09, .345), handR=(-.34, -.10, .155),
             thighL=(.095, -.03, .125), shinL=(.165, -.41, .39), footL=(.170, -.545, .085), toeL=(.20, -.70, .03),
             thighR=(-.095, -.03, .12), shinR=(-.185, -.45, .115), footR=(-.235, -.86, .075), toeR=(-.285, -.90, .22))
    J = {k: np.array(v, float) for k, v in J.items()}; P = Person('Keeper', J)
    P.add('trousers', trousers(J, (.096, .074, .060), .36, 15), ((-.42, -.95, -.02), (.40, .20, .55)), .007, 12000, 'cloth', lambda f, v, N: paint(f, v, N, '#50483c', .012, .25, 1, .5, .8, 9, dust=(DUST, .0, .25, .6)))
    for S in 'LR':
        u, b = boot(J, S, .21, .069); c = (J['foot' + S] + J['toe' + S]) / 2
        P.add('boot' + S, u, (c - .30, c + .30), .005, 3400, 'leather', lambda f, v, N: paint(f, v, N, '#6e2f1a', .010, .25, 2, 1., .8, 14, dust=(DUST, .0, .2, .4)), tag='boots')
        P.add('sole' + S, b, (c - .30, c + .30), .005, 800, 'leather', lambda f, v, N: paint(f, v, N, '#2a1d15', .01), 'foot' + S, tag='boots')
        P.add('foot' + S, foot(J, S), (c - .26, c + .26), .004, 3000, 'skin', skin('#b58a6c', .5), 'foot' + S, tag='bare')
    body = torso(J, 1.12, 1.12, (.070, .060, .050), .0, 21)
    wound = A(.03, -.045, .30)
    def shirt(f, v, N):
        b = np.tile(hexc('#a89a7c'), (len(v), 1)); st = np.sin(v[:, 0] * 150) > .55; b[st] = b[st] * .72
        o = paint(f, v, N, b, .012, .2, 4, .4, .8, 9)
        d = np.linalg.norm((v - wound) * A(1, .8, .75), axis=1) + .045 * noise(v, 14, 4, 2); w = (1 - smooth(.075, .15, d))[:, None]
        return o * (1 - w) + hexc('#4a0d08') * (1 + .3 * noise(v, 20, 2, 2))[:, None] * w
    P.add('shirt', body, ((-.45, -.32, .0), (.45, .35, .80)), .006, 20000, 'cloth', shirt)
    vest = lambda Q: np.maximum(np.maximum(np.abs(body(Q) - .006) - .010, np.abs(Q[:, 0]) - .165), .052 + .10 * smooth(.35, .6, Q[:, 2]) * 0 - np.where(Q[:, 1] < .04, np.abs(Q[:, 0]) + .10 * (.62 - Q[:, 2]) * 0, 9))
    P.add('vest', vest, ((-.25, -.25, .1), (.25, .3, .70)), .006, 5000, 'leather', lambda f, v, N: paint(f, v, N, '#3f3a2c', .010, .25, 6, .8, .8, 9, dust=(DUST, .0, .3, .4)))
    kx = A(.155, -.115, .10); P.add('keys', join(0, ring(kx, .032, .004, basis((0, 1, 0), (0, 0, 1))), *[cone(kx + A(.004, .01 * i - .015, -.03), kx + A(.012, .02 * i - .03, -.085), .005) for i in range(4)]), (kx - .12, kx + .1), .004, 1200, 'metal', lambda f, v, N: paint(f, v, N, '#8f7a4a', .006), 'hips')
    P.add('handL', hand(J, 'L', .35, 1.05, palm=(0, .9, -.1), fwd=(0, 0, 1)), handbox(J, 'L'), .004, 2600, 'skin', lambda f, v, N: (lambda o, w: o * (1 - w) + hexc('#5a100a') * w)(skin('#b58a6c', .4)(f, v, N), smooth(-.2, .5, noise(v, 26, 3, 5))[:, None] * .85), 'handL')
    P.add('handR', hand(J, 'R', .45, 1.05, palm=(0, 0, 1), fwd=(-1, 0, 0)), handbox(J, 'R'), .004, 2600, 'skin', skin('#b58a6c', .5), 'handR')
    P.head('face', head(.75, .55, 1.15, 1.08, 1.15, mouth_open=.35), HB, .0028, 9000, 'skin', face('#c09a80', .45, .35, .8, '#5a4634', '#9a7466'))
    e, c = eyes('#5a6a50'); P.head('eyes', e, HB, .0025, 1200, 'eye', c)
    mo = join(.006, *[chain([(x * .002, -.108, -.036), (x * .018, -.107, -.040), (x * .036, -.092, -.056), (x * .044, -.080, -.082)], [.0095, .0115, .009, .004]) for x in (1, -1)])
    P.head('mous', hair_streak(mo, .0045, (150, 90, 40), 4), HB, .0028, 2600, 'hair', pt('#6e5642', e=.006, dust=None))
    P.head('hairk', hair_streak(cut(.005, ball((0, .030, .022), (.085, .090, .082)), brick((0, -.105, 0), (.2, .085, .2)), brick((0, 0, .11), (.2, .2, .06))), .007, (150, 150, 30), 3), HB, .004, 1600, 'hair', pt('#5f4a38', e=.006, dust=None))
    def brim(Q):
        r = np.hypot(Q[:, 0], (Q[:, 1] - .015) * .95); z = .062 + .030 * smooth(.09, .19, np.abs(Q[:, 0])) - .010 * smooth(.08, .19, -Q[:, 1]) + .006 * noise(Q, 12, 2, 3)
        return np.maximum(np.abs(Q[:, 2] - z) - .0045, r - .185 + .006 * noise(Q, 20, 2, 6)) * .8
    crown = join(.02, cone((0, .018, .070), (0, .018, .125), .086, .078)); crown = cut(.02, crown, ball((0, .0, .235), (.03, .10, .055)), ball((.07, -.07, .2), .045), ball((-.07, -.07, .2), .045), brick((0, 0, -.04), (.2, .2, .105)))
    hat = join(.008, crown, brim)
    def hc(f, v, N):
        b = np.tile(hexc('#7a6448'), (len(v), 1)); b[(v[:, 2] > .070) & (v[:, 2] < .094) & (np.hypot(v[:, 0], v[:, 1] - .018) < .1)] = hexc('#2e2119')
        return paint(f, v, N, b, .010, .25, 5, .9, .8, 14, dust=('#a88c68', -.3, -.2, .3))
    P.head('hat', hat, ((-.21, -.2, .02), (.21, .22, .24)), .0045, 8000, 'leather', hc, B=basis((1, 0, .06), (0, 1, .0)))
    P.save()


if __name__ == '__main__':
    import os; os.makedirs('/tmp/cache', exist_ok=True); globals()[sys.argv[1]]()
