"""Small signed-distance sculpting kit. A Layer is one garment or body part: distance function in, painted triangles out."""
import numpy as np
from skimage.measure import marching_cubes
from scipy.ndimage import map_coordinates
import fast_simplification as fs

A = lambda *v: np.array(v, dtype=np.float32)
_L = np.random.default_rng(11).random((32, 32, 32)).astype(np.float32)


def noise(P, f=1.0, o=3, seed=0):
    """Fractal value noise, about -1..1. f may be a number or one frequency per axis."""
    s, a, t = 0, 1, 0
    for k in range(o):
        q = P * f * 2 ** k + seed * 7.31 + k * 3.7
        i = np.floor(q)
        u = q - i
        u = u * u * (3 - 2 * u)
        s = s + a * map_coordinates(_L, ((i + u) % 32).T, order=1, mode='grid-wrap')
        t += a
        a *= .5
    return (s / t - .5) * 2.6


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def hexc(h):
    h = h.lstrip('#')
    return np.array([(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)], np.float32)


# ---- distance primitives
def ball(c, r):
    c, r = A(*c), np.broadcast_to(np.array(r, np.float32), (3,))
    def f(P):
        q = P - c
        k0 = np.linalg.norm(q / r, axis=1)
        k1 = np.linalg.norm(q / (r * r), axis=1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
    return f


def cone(a, b, ra, rb=None):
    """Capsule whose radius runs from ra to rb."""
    a, b = A(*a), A(*b)
    rb = ra if rb is None else rb
    d = b - a
    L = float(d @ d) or 1e-9
    def f(P):
        t = np.clip((P - a) @ d / L, 0, 1)
        return np.linalg.norm(P - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)
    return f


def basis(x, y=None):
    x = np.array(x, float); x /= np.linalg.norm(x)
    y = np.array(y if y is not None else ((0, 0, 1) if abs(x[2]) < .9 else (0, 1, 0)), float)
    y -= x * (x @ y); y /= np.linalg.norm(y)
    return np.stack([x, y, np.cross(x, y)]).astype(np.float32)


def brick(c, half, r=.01, B=None):
    c, h = A(*c), A(*half) - r
    def f(P):
        q = P - c
        if B is not None: q = q @ B.T
        q = np.abs(q) - h
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return f


def ring(c, R, r, B=None, sq=(1, 1)):
    """Torus around local z, stretched by sq in local x and y."""
    c = A(*c)
    def f(P):
        q = P - c
        if B is not None: q = q @ B.T
        x = np.hypot(q[:, 0] / sq[0], q[:, 1] / sq[1]) - R
        return np.hypot(x, q[:, 2]) - r
    return f


def chain(pts, r):
    r = r if isinstance(r, (list, tuple)) else [r] * len(pts)
    return join(.0, *[cone(pts[i], pts[i + 1], r[i], r[i + 1]) for i in range(len(pts) - 1)])


def join(k, *fs_):
    def f(P):
        d = fs_[0](P)
        for g in fs_[1:]:
            e = g(P)
            if k:
                h = np.clip(.5 + .5 * (d - e) / k, 0, 1)
                d = d * (1 - h) + e * h - k * h * (1 - h)
            else: d = np.minimum(d, e)
        return d
    return f


def cut(k, f0, *fs_):
    def f(P):
        d = f0(P)
        for g in fs_:
            e = -g(P)
            if k:
                h = np.clip(.5 - .5 * (d - e) / k, 0, 1)
                d = d * (1 - h) + e * h + k * h * (1 - h)
            else: d = np.maximum(d, e)
        return d
    return f


def bump(f0, g):
    return lambda P: f0(P) + g(P)


# ---- meshing and paint
def mesh(f, lo, hi, h, tris):
    lo, hi = A(*lo), A(*hi)
    S = 6
    n = np.ceil((hi - lo) / h / S).astype(int) * S + 1
    ax = [lo[i] + np.arange(n[i]) * h for i in range(3)]
    cg = np.stack(np.meshgrid(*[a[::S] for a in ax], indexing='ij'), -1).reshape(-1, 3).astype(np.float32)
    cn = [len(a[::S]) for a in ax]
    cd = f(cg).reshape(cn).astype(np.float32)
    D = np.repeat(np.repeat(np.repeat(cd, S, 0), S, 1), S, 2)[:n[0], :n[1], :n[2]].copy()
    near = np.abs(D) < h * S * 2.2
    idx = np.nonzero(near)
    P = np.stack([ax[i][idx[i]] for i in range(3)], 1).astype(np.float32)
    out = np.empty(len(P), np.float32)
    for i in range(0, len(P), 400000): out[i:i + 400000] = f(P[i:i + 400000])
    D[idx] = out
    v, t, _, _ = marching_cubes(D, 0, spacing=(h,) * 3)
    v = (v + lo).astype(np.float32)
    t = t[:, ::-1].astype(np.int32)
    if len(t) > tris: v, t = fs.simplify(v, t, 1 - tris / len(t), agg=4)
    e = h * .8
    N = np.stack([f(v + e * A(*(np.eye(3)[i]))) - f(v - e * A(*(np.eye(3)[i]))) for i in range(3)], 1)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    # outward winding
    g = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    if (g * N[t[:, 0]]).sum() < 0: t = t[:, ::-1]
    return v, t, N


def paint(f, v, N, base, e=.012, mott=.22, seed=0, dry=.55, cav=.75, f0=9, dust=None):
    """Miniature-painter shading: washes in the creases, dry-brushed edges, mottling, dust from the ground up."""
    base = base if isinstance(base, np.ndarray) and base.ndim == 2 else np.tile(hexc(base) if isinstance(base, str) else base, (len(v), 1))
    c = base * (1 + mott * noise(v, f0, 4, seed))[:, None]
    hollow = np.clip(1 - f(v + N * e) / e, 0, 1)
    ridge = np.clip(1 + f(v - N * e) / e, 0, 1)
    c = c * (1 - cav * hollow)[:, None] + (base * .9 + .045) * (dry * smooth(.05, .6, ridge))[:, None]
    if dust:
        col, z0, z1, k = dust
        w = k * (1 - smooth(z0, z1, v[:, 2] + .08 * noise(v, 11, 3, 5)))
        w = np.clip(w + .28 * k * smooth(.45, .95, N[:, 2]), 0, 1)[:, None]
        c = c * (1 - w) + hexc(col) * w
    return np.clip(c, .002, 1).astype(np.float32)


class Layer:
    def __init__(s, name, f, box, h, tris, mat, colour, bone=None, tag='body'):
        s.name, s.mat, s.bone, s.tag = name, mat, bone, tag
        s.v, s.t, s.n = mesh(f, *box, h, tris)
        s.c = colour(f, s.v, s.n)
