"""Sculpted machines and the wrecked car. Same kit as the people."""
import sys, pickle
from sculpt import *

def rusty(base, seed=0, amt=.35, up=.0, stripe=None, e=.03, dust=('#9c7f5c', .1, 1.2, .55), f=2.2):
    def g(d, v, N):
        b = np.tile(hexc(base), (len(v), 1))
        if stripe:
            for fn, col in stripe: b[fn(v)] = hexc(col)
        n = noise(v, f, 5, seed) + .5 * noise(v, (f * 4, f * 4, f * .7), 3, seed + 2)
        hollow = np.clip(1 - d(v + N * e) / e, 0, 1); ridge = np.clip(1 + d(v - N * e) / e, 0, 1)
        r = smooth(.55 - amt, .8 - amt, n + .7 * hollow + .5 * ridge)[:, None]
        rust = hexc('#6e3417') * (1 + .5 * noise(v, f * 6, 3, seed + 4))[:, None]; k = smooth(.8, 1.3, n + hollow)[:, None]; rust = rust * (1 - k) + hexc('#2a1610') * k
        b = b * (1 - r) + rust * r
        return paint(d, v, N, b, e, .14, seed + 1, .6, .85, f * 3, dust)
    return g


def shepherd():
    """A dead overseer: a house-sized head, face to -y."""
    L = []
    shell = join(.12, ball((0, .15, .15), (1.62, 1.55, 1.30)), ball((0, -.35, -.25), (1.30, 1.15, 1.0)))
    face = brick((0, -1.62, -.05), (1.06, .42, .56), .22)
    out = cut(.05, shell, face)
    grooves = []
    for z in (.62, -.72): grooves.append(lambda P, z=z: np.abs(P[:, 2] - z - .05 * P[:, 1]) - .016)
    for x in (.62, -.62): grooves.append(lambda P, x=x: np.maximum(np.abs(P[:, 0] - x) - .016, -P[:, 1] * 0 + .62 - P[:, 2]))
    grooves += [lambda P: np.maximum(np.abs(P[:, 1] - .25) - .018, .55 - np.abs(P[:, 0])), lambda P: np.maximum(np.abs(P[:, 0]) - .012, P[:, 1] - .9)]
    skin_ = lambda P: np.abs(shell(P) + .035) - .035
    gr = lambda P: np.minimum.reduce([g(P) for g in grooves])
    plate = lambda P: np.maximum(out(P), -np.maximum(gr(P), -shell(P) - .045))
    hole_c = A(.78, -.35, 1.0)
    hole = lambda P: np.linalg.norm((P - hole_c) * A(1, .9, 1), axis=1) - .56 + .20 * noise(P, 2.6, 3, 8)
    hollow = lambda P: -(np.maximum(-(shell(P) + .07), -9))
    body = lambda P: np.maximum(plate(P), -np.maximum(hole(P), shell(P) * 0 - .5))
    st = [(lambda v: (np.abs(v[:, 2] - .36 - .05 * v[:, 1]) < .13), '#c2602a'), (lambda v: v[:, 2] < -.72 + .05 * v[:, 1], '#59605c'), (lambda v: np.linalg.norm(v - hole_c, axis=1) < .62, '#3b2d25')]
    L.append(Layer('casing', body, ((-1.75, -1.75, -1.35), (1.75, 1.8, 1.55)), .024, 42000, 'paint', rusty('#cfc3a4', 3, .30, stripe=st)))
    # inside the wound: ribs, boards, cable guts
    guts = [ball(hole_c + A(-.18, .12, -.42), (.40, .40, .34))] + [ring(hole_c + A(-.12, .1, -.12), .30 + .07 * i, .022, basis((1, 0, 0), (0, .3 * i, 1))) for i in range(3)]
    rg = np.random.default_rng(4)
    for i in range(9):
        p = hole_c + rg.uniform(-.3, .3, 3) * (1, 1, .4) + (0, 0, -.12); q = p + rg.uniform(-.25, .25, 3) + (0, -.05, .22); r = q + rg.uniform(-.25, .25, 3) + (.12, -.12, -.12)
        guts.append(chain([p, (p + q) / 2 + (0, 0, .06), q, r], .017))
    L.append(Layer('guts', join(.01, *guts), (hole_c - .85, hole_c + .75), .016, 9000, 'metal', rusty('#3c3a38', 5, .15, f=5, dust=None)))
    # face: visor frame, one great lens and four small ones
    f0 = brick((0, -1.18, -.05), (1.02, .07, .52), .05)
    big = A(-.30, -1.28, -.03)
    parts = [f0, cone(big + (0, .05, 0), big + (0, -.10, 0), .40), *[ring(big + (0, -.13 - .03 * i, 0), .37 - .045 * i, .035, basis((1, 0, 0), (0, 0, 1))) for i in range(3)]]
    small = [A(.38, -1.27, .20), A(.72, -1.25, .20), A(.38, -1.27, -.20), A(.72, -1.25, -.20)]
    for s in small: parts += [ring(s + (0, -.04, 0), .115, .030, basis((1, 0, 0), (0, 0, 1)))]
    fr = join(.012, *parts); fr = cut(.012, fr, ball(big + (0, -.24, 0), (.27, .20, .27)))
    L.append(Layer('visor', fr, ((-1.1, -1.7, -.65), (1.1, -1.0, .55)), .014, 15000, 'metal', rusty('#4b4a47', 7, .22, f=4)))
    glass = join(0, ball(big + (0, -.02, 0), (.26, .13, .26)), *[ball(s + (0, -.01, 0), (.105, .055, .105)) for s in small[1:]])
    L.append(Layer('lens', glass, ((-1.1, -1.7, -.65), (1.1, -1.0, .55)), .014, 3000, 'lens', lambda d, v, N: np.tile(hexc('#1c1512'), (len(v), 1))))
    brow = cut(.02, brick((0, -1.40, .60), (1.12, .30, .05), .04, basis((1, 0, 0), (0, 1, -.22))), ball((.66, -1.72, .52), (.22, .16, .3)))
    L.append(Layer('brow', brow, ((-1.25, -1.85, .35), (1.25, -1.0, .85)), .018, 4000, 'paint', rusty('#c2602a', 9, .32, f=3)))
    for x in (1, -1):
        c = A(x * 1.55, .15, .05); p = [cone(c, c + (x * .20, 0, 0), .42), ring(c + (x * .30, 0, 0), .34, .06, basis((0, 1, 0), (0, 0, 1))), cone(c + (x * .2, 0, 0), c + (x * .48, 0, 0), .14, .10)]
        if x < 0: p += [cone(c + (-.35, .1, .3), c + (-.42, .25, 1.25), .035, .02), ball(c + (-.42, .25, 1.25), .06)]
        L.append(Layer(f'ear{x}', join(.02, *p), (c - (.95, .75, .75), c + (.95, .75, 1.45)), .02, 7000, 'metal', rusty('#6b675d', 11 + x, .3, f=4)))
    pickle.dump(dict(name='Shepherd', layers=[dict(name=l.name, mat=l.mat, v=l.v, t=l.t, n=l.n, c=l.c) for l in L]), open('/tmp/cache/Shepherd.pkl', 'wb')); print('shepherd', sum(len(l.t) for l in L))


def claw():
    """Its hand, still reaching."""
    L = []
    wrist = A(.18, 0, 1.55); el = A(-.35, .1, -.3)
    d = (wrist - el) / np.linalg.norm(wrist - el)
    arm = [cone(el, el + d * 1.25, .24, .20), cone(el + d * 1.2, wrist, .11, .10), *[ring(el + d * (.55 + .22 * i), .235 - .01 * i, .03, basis((1, 0, 0), (0, 1, 0)) if 0 else np.stack([np.cross(d, (0, 1, 0)), np.cross(d, np.cross(d, (0, 1, 0))), d]).astype(np.float32)) for i in range(4)]]
    for a in (0, 2.1, 4.2): arm.append(cone(el + d * 1.05 + A(np.cos(a), np.sin(a), 0) * .15, wrist + A(np.cos(a), np.sin(a), 0) * .09, .032))
    L.append(Layer('arm', join(.012, *arm), ((-1., -.7, -.5), (.9, .8, 1.9)), .016, 11000, 'metal', rusty('#77705f', 21, .34, f=4)))
    palm = wrist + d * .16; hs = [ball(palm, (.26, .24, .17))]
    joints_ = []
    for i, a in enumerate((-2.5, -.55, .55, 1.9)):
        o = A(np.cos(a), np.sin(a), 0); p0 = palm + o * .20; p1 = p0 + o * .25 + d * .30; p2 = p1 + o * (.03 if i != 1 else .2) + d * .36; p3 = p2 - o * .20 + d * (.26 if i != 1 else .02)
        hs += [cone(p0, p1, .070, .058), cone(p1, p2, .056, .046), cone(p2, p3, .046, .014)]; joints_ += [ball(p1, .083), ball(p2, .066)]
    L.append(Layer('hand', join(.012, *hs, *joints_), ((-.9, -.9, 1.2), (1.3, .9, 2.9)), .014, 14000, 'paint', rusty('#cfc3a4', 23, .36, f=5)))
    pickle.dump(dict(name='Claw', layers=[dict(name=l.name, mat=l.mat, v=l.v, t=l.t, n=l.n, c=l.c) for l in L]), open('/tmp/cache/Claw.pkl', 'wb')); print('claw')


def car():
    """A round little city car, long out of patience. Nose to +x."""
    low = join(.10, brick((0, 0, .52), (1.72, .74, .26), .20), ball((1.05, 0, .60), (.80, .70, .30)), ball((-1.10, 0, .62), (.78, .70, .34)))
    top = ball((-.15, 0, .82), (1.08, .66, .62))
    f = join(.10, low, top)
    for x in (1.10, -1.12): f = join(.04, f, *[ball((x, s * .62, .46), (.46, .20, .38)) for s in (1, -1)])
    shell = lambda P: np.maximum(f(P), -(f(P) + .05))
    win = [lambda P: np.maximum(np.maximum(.86 - P[:, 2] + .0 * P[:, 0], P[:, 2] - 1.28), np.maximum(np.abs(np.abs(P[:, 0] + .15) - .36) - .30, .30 - np.abs(P[:, 1]))),
           lambda P: np.maximum(np.maximum(.88 - P[:, 2], P[:, 2] - 1.28 + .2 * np.abs(P[:, 1])), np.maximum(np.abs(P[:, 1]) - .47, .55 - np.abs(P[:, 0] + .15)))]
    seam = lambda P: np.maximum(np.minimum(np.abs(P[:, 0] + .13) - .010, np.minimum(np.abs(P[:, 0] - .55) - .010, np.abs(P[:, 0] + .82) - .010)), np.maximum(.35 - P[:, 2], np.maximum(P[:, 2] - .9, .4 - np.abs(P[:, 1]))))
    g = cut(.012, shell, *win); g = cut(.0, g, seam, *[ball((x, s * .80, .30), (.33, .22, .33)) for x in (1.10, -1.12) for s in (1, -1)])
    g = cut(.01, g, lambda P: np.linalg.norm(P - A(1.2, -.2, .95), axis=1) - .22 + .12 * noise(P, 5, 2, 2))
    L = [Layer('shell', g, ((-2.0, -.95, .1), (2.0, .95, 1.55)), .019, 26000, 'paint', rusty('#5f8f86', 31, .42, f=2.6, dust=('#9c7f5c', .2, 1.0, .7)))]
    tr = [cone((1.80, -.55, .40), (1.80, .55, .40), .05), cone((-1.82, -.55, .42), (-1.82, .55, .42), .05), *[ring((1.62, s * .46, .66), .12, .025, basis((0, 1, 0), (.25, 0, 1))) for s in (1, -1)], brick((-.1, 0, .38), (1.4, .62, .05), .02), *[brick((-.45, s * .32, .68), (.08, .24, .30), .05, basis((1, 0, .25), (0, 1, 0))) for s in (1, -1)], ring((.42, .32, .82), .15, .013, basis((0, 1, 0), (.6, 0, 1)))]
    L.append(Layer('trim', join(0, *tr), ((-2.0, -.95, .1), (2.0, .95, 1.3)), .016, 9000, 'metal', rusty('#55504a', 33, .35, f=5)))
    ty = [cut(.02, bump(cone((x, s * .60, .30), (x, s * .70, .30), .27), lambda P: P[:, 0] * 0), cone((x, s * .8, .30), (x, s * 1.3, .30), .15)) for x, s in ((1.10, -1), (-1.12, 1), (-1.12, -1))]
    L.append(Layer('tyre', join(0, *ty), ((-1.7, -1.1, -.02), (1.6, 1.1, .75)), .018, 3500, 'leather', lambda f, v, N: paint(f, v, N, '#241f1b', .02, .2, 3, .5, .8, 9, dust=('#9c7f5c', .1, .6, .6))))
    pickle.dump(dict(name='Car', layers=[dict(name=l.name, mat=l.mat, v=l.v, t=l.t, n=l.n, c=l.c) for l in L]), open('/tmp/cache/Car.pkl', 'wb')); print('car')


def crow():
    b = join(.02, ball((0, 0, .11), (.055, .115, .058)), ball((0, -.115, .165), (.036, .042, .036)), cone((0, .08, .10), (0, .21, .075), .034, .014)); b = join(.004, b, cone((0, -.14, .163), (0, -.198, .152), .014, .003), *[cone((s * .02, .01, .07), (s * .022, -.005, .0), .006) for s in (1, -1)])
    col = lambda f, v, N: paint(f, v, N, '#15151b', .008, .3, 1, .7, .7, 30)
    L = [Layer('body', b, ((-.1, -.24, -.02), (.1, .26, .24)), .005, 1800, 'leather', col)]
    for s, n in ((1, 'L'), (-1, 'R')):
        w = join(.004, ball((s * .15, .01, .13), (.14, .075, .010)), *[cone((s * (.18 + .03 * i), .02, .13), (s * (.25 + .035 * i), .13 - .035 * i, .125), .015, .005) for i in range(5)])
        L.append(Layer('wing' + n, w, ((-.45, -.15, .08), (.45, .2, .18)), .005, 900, 'leather', col))
    pickle.dump(dict(name='Crow', layers=[dict(name=l.name, mat=l.mat, v=l.v, t=l.t, n=l.n, c=l.c) for l in L]), open('/tmp/cache/Crow.pkl', 'wb')); print('crow')


if __name__ == '__main__': globals()[sys.argv[1]]()
