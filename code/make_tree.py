#!/usr/bin/env python3
"""
Two-piece interlocking laser-cut jewelry tree (organic branches), one half per 25 x 19 in sheet.
Units: INCHES.      python3 make_tree3.py --thickness 0.25 --out ./out

Half A has a slot from the BOTTOM of the trunk, half B a slot from the TOP of the trunk.
Slide them together at 90 degrees: the tree stands on four feet.
"""
import argparse, math, os, json
import numpy as np
from shapely.geometry import Polygon, Point, box, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity

P = dict(
    thickness=0.25, slot_fit=0.0,
    sheet_w=19.0, sheet_h=25.0, margin=0.3,
    half_w=9.1, height=23.3,     # tree half size (fits 25 x 19 with margins)
    cross_h=9.0,                 # slots meet here (height on the trunk centre line)
    clear=0.35,                  # min gap between branches (room for chains / hooks)
    min_w=0.34,                  # thinnest twig
    hole_d=0.20,                 # hanging holes
    seed_A=7, seed_B=21,
    attractors=3000, influence=2.4, kill=0.74, up_bias=0.2, pipe=0.5,
    hole_min_w=0.55, pad_r=0.3, hole_gap=0.55, twigs=1, twig_gap=0.6, droop_share=0.75, twig_hole_share=0.7, droopers=4,
)


def crown_ok(x, z, r=0.0):
    a, b, c = P['half_w'] - r, 8.5 - r, 14.75
    if z < 6.4 + r or z > P['height'] - r:
        return False
    return (abs(x) / a) ** 2.3 + (abs(z - c) / b) ** 2.3 <= 1


def colonize(rng, channel, fork):
    """Space-colonization branching (Runions et al.): natural fan-shaped crowns."""
    pts = []
    while len(pts) < P['attractors']:
        x = rng.uniform(-P['half_w'], P['half_w']); z = rng.uniform(6.5, P['height'])
        if not crown_ok(x, z, 0.35):
            continue
        if channel and abs(x) < 0.75 and z > P['cross_h'] - 0.5:
            continue
        pts.append((x, z))
    A = np.array(pts)
    nodes = [np.array([0.0, 0.0])]; parent = [-1]
    D = 0.3
    while nodes[-1][1] < fork:
        nodes.append(nodes[-1] + [0, D]); parent.append(len(nodes) - 2)
    di, dk = P['influence'], P['kill']
    alive = np.ones(len(A), bool)
    for it in range(500):
        N = np.array(nodes)
        idx = np.where(alive)[0]
        if len(idx) == 0:
            break
        d = np.linalg.norm(A[idx, None, :] - N[None, :, :], axis=2)
        near = d.argmin(1); dmin = d.min(1)
        grow = {}
        for a_i, n_i, dm in zip(idx, near, dmin):
            if dm < di and N[n_i][1] >= fork - 1.0:
                grow.setdefault(n_i, []).append((A[a_i] - N[n_i]) / max(dm, 1e-6))
        if not grow:
            break
        added = 0
        for n_i, vs in grow.items():
            v = np.sum(vs, 0)
            v = v / (np.linalg.norm(v) + 1e-9) + np.array([0, P['up_bias']])
            v = v / np.linalg.norm(v)
            q = N[n_i] + D * v
            if channel and abs(q[0]) < 0.62 and q[1] > P['cross_h'] - 0.3:
                continue
            if abs(q[0]) > P['half_w'] - 0.2 or q[1] > P['height'] - 0.2:
                continue
            if np.min(np.linalg.norm(N - q, axis=1)) < D * 0.5:
                continue
            nodes.append(q); parent.append(n_i); added += 1
        if added == 0:
            break
        N = np.array(nodes)
        dd = np.linalg.norm(A[:, None, :] - N[None, -added:, :], axis=2).min(1)
        alive &= dd > dk
    nodes = np.array(nodes); parent = np.array(parent)
    n = len(nodes)
    children = [[] for _ in range(n)]
    for i in range(1, n):
        children[parent[i]].append(i)
    # prune leaf chains shorter than 3 nodes that branch off a fork
    keep = np.ones(n, bool)
    for i in range(n):
        if children[i]:
            continue
        chain = [i]; j = i
        while parent[j] >= 0 and len(children[parent[j]]) == 1:
            j = parent[j]; chain.append(j)
        if len(chain) < 3 and parent[j] >= 0:
            keep[chain] = False
    remap = -np.ones(n, int); remap[keep] = np.arange(keep.sum())
    nodes = nodes[keep]; parent = np.array([remap[p] if p >= 0 else -1 for p in parent[keep]])
    n = len(nodes)
    children = [[] for _ in range(n)]
    for i in range(1, n):
        children[parent[i]].append(i)
    tips = np.zeros(n)
    for i in range(n - 1, -1, -1):
        tips[i] = 1 if not children[i] else sum(tips[c] for c in children[i])
    w = np.clip(P['min_w'] * tips ** P['pipe'], P['min_w'], 2.3)
    for _ in range(5):
        new = nodes.copy()
        for i in range(1, n):
            if len(children[i]) == 1 and nodes[i][1] > fork + 0.3:
                c = children[i][0]
                new[i] = 0.5 * nodes[i] + 0.25 * (nodes[parent[i]] + nodes[c])
        nodes = new
    return nodes, parent, w, children


def seg(a, b, wa, wb):
    d = b - a; n = np.hypot(*d)
    if n < 1e-9:
        return Point(*a).buffer(wa / 2, 12)
    nr = np.array([-d[1], d[0]]) / n
    return unary_union([Polygon([a + nr * wa / 2, b + nr * wb / 2, b - nr * wb / 2, a - nr * wa / 2]),
                        Point(*b).buffer(wb / 2, 12)])


def feet_poly():
    zs = np.linspace(0, 6, 60)
    hw = [3.6 * math.exp(-z / 1.0) for z in zs]
    right = [(1.0 + h, z) for h, z in zip(hw, zs)]
    poly = Polygon([(-x, z) for x, z in right[::-1]] + right + [(0, 6)])
    poly = Polygon([(-x, z) for x, z in right] [::-1] + right).convex_hull if False else poly
    return poly



def add_twigs(base, nodes, parent, w, children, rng, channel, alive=None):
    """Short upward side twigs along the limbs (the coral look of the photo); they double as hooks."""
    from shapely.prepared import prep
    cl = P['clear']
    geom = base
    occ = prep(geom)
    added = []
    last = {}
    order = [i for i in range(1, len(nodes)) if (alive is None or alive[i]) and w[i] >= 0.34 and nodes[i][1] > P['cross_h'] + 0.3]
    rng.shuffle(order)
    # walk from base to tips so spacing is tracked along each limb
    order.sort(key=lambda i: nodes[i][1])
    dist_since = np.zeros(len(nodes))
    for i in range(1, len(nodes)):
        p_ = parent[i]
        dist_since[i] = dist_since[p_] + np.linalg.norm(nodes[i] - nodes[p_]) if len(children[p_]) == 1 else 0
    side_of = {}
    tip_pts = []
    for i in order:
        if dist_since[i] < P['twig_gap']:
            continue
        p0 = nodes[parent[i]]; p1 = nodes[i]
        d = p1 - p0; ang = math.degrees(math.atan2(d[1], d[0]))
        sd = side_of.get(parent[i], 1 if rng.random() < .5 else -1)
        out_sign = 1 if p1[0] >= 0 else -1
        for sgn in (sd, -sd):
            a = ang + sgn * rng.uniform(35, 52)
            outward = math.cos(math.radians(a)) * out_sign > 0.2
            droop = outward and rng.random() < P['droop_share'] and abs(p1[0]) > 2.0
            pad = False
            if droop:
                # diagonal-down twig: points outward and 25-55 deg below horizontal, ends in a hole
                a = (0 if out_sign > 0 else 180) - out_sign * rng.uniform(25, 55)
                a2 = a - out_sign * rng.uniform(0, 12)
                L = rng.uniform(1.4, 2.6) * (0.85 + 0.3 * min(w[i], 1.2))
                if p1[1] < 13.5:
                    L *= rng.uniform(1.2, 1.6)   # longer drooping branches under the crown
                pad = True
            else:
                a2 = a + 0.35 * ((90 - a + 180) % 360 - 180)
                L = rng.uniform(0.75, 1.6) * (0.8 + 0.4 * min(w[i], 1.2))
                pad = True   # every twig ends in a hole
            m = p1 + 0.55 * L * np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
            e = m + 0.45 * L * np.array([math.cos(math.radians(a2)), math.sin(math.radians(a2))])
            tw0 = min(0.46, max(0.38, w[i] * 0.7))
            parts_ = [seg(p1, m, tw0, 0.38), seg(m, e, 0.38, 0.34 if not pad else 0.36)]
            if pad:
                parts_.append(Point(*e).buffer(P['pad_r'], 24))
            t = unary_union(parts_)
            r_end = P['pad_r'] if pad else 0.2
            if abs(e[0]) > P['half_w'] - r_end or e[1] > P['height'] - r_end:
                continue
            if droop:
                if e[1] < 6.0 or abs(e[0]) < 2.6:
                    continue
            elif not crown_ok(e[0], e[1], -0.6):
                continue
            if channel and (abs(e[0]) < 0.75 or abs(m[0]) < 0.75):
                continue
            chk = t.difference(Point(*p1).buffer(w[i] / 2 + cl + 0.5, 12)).buffer(cl)
            if chk.is_empty or occ.intersects(chk):
                continue
            geom = geom.union(t); occ = prep(geom)
            if pad:
                tip_pts.append(e)
            side_of[i] = -sgn
            for c in children[i]:
                dist_since[c] = -0.5
            break
    return geom, tip_pts


def add_droopers(base, nodes, w, rng, channel):
    """Branches angled diagonally DOWN under the crown, each ending in a hanging hole."""
    from shapely.prepared import prep
    cl = P['clear']; geom = base; occ = prep(geom); tips = []
    for side in (1, -1):
        cand = [i for i in range(1, len(nodes)) if side * nodes[i][0] > 2.2 and side * nodes[i][0] < 7.5
                and 9.0 < nodes[i][1] < 14.5 and w[i] >= 0.38]
        rng.shuffle(cand)
        made = 0
        for i in cand:
            if made >= P['droopers']:
                break
            p1 = nodes[i]
            for _ in range(14):
                a = (0 if side > 0 else 180) - side * rng.uniform(40, 68)
                L = rng.uniform(2.0, 3.6)
                m = p1 + 0.5 * L * np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
                a2 = a - side * rng.uniform(0, 12)
                e = m + 0.5 * L * np.array([math.cos(math.radians(a2)), math.sin(math.radians(a2))])
                if abs(e[0]) > P['half_w'] - P['pad_r'] or e[1] < 5.0 or abs(e[0]) < 2.8:
                    continue
                parts_ = [seg(p1, m, 0.5, 0.42), seg(m, e, 0.42, 0.38), Point(*e).buffer(P['pad_r'], 24)]
                # small side twig pointing outward/down from the middle, also with a hole
                a3 = a2 + side * rng.uniform(30, 45)
                f = m + 1.1 * np.array([math.cos(math.radians(a3)), math.sin(math.radians(a3))])
                twig = unary_union([seg(m, f, 0.38, 0.36), Point(*f).buffer(P['pad_r'], 24)])
                t = unary_union(parts_)
                chk = t.difference(Point(*p1).buffer(w[i] / 2 + cl + 0.75, 12)).buffer(cl)
                if chk.is_empty or occ.intersects(chk):
                    continue
                geom = geom.union(t); tips.append(e)
                if abs(f[0]) < P['half_w'] - P['pad_r'] and f[1] > 5 and not prep(geom.difference(Point(*m).buffer(0.9))).intersects(twig.difference(Point(*m).buffer(0.6)).buffer(cl)):
                    geom = geom.union(twig); tips.append(f)
                occ = prep(geom); made += 1
                break
    return geom, tips


def build_half(name, seed, channel):
    rng = np.random.default_rng(seed)
    fork = P['cross_h'] - 0.4 if channel else P['cross_h'] + 0.2
    nodes, parent, w, children = colonize(rng, channel, fork)
    # skeleton segments
    segs = {}
    for i in range(1, len(nodes)):
        segs[i] = seg(nodes[parent[i]], nodes[i], w[i] if len(children[parent[i]]) > 1 else w[parent[i]], w[i])
    # flared feet
    zs = np.linspace(0, 5.5, 60)
    tw = w[1] / 2
    right = [(tw + 3.3 * math.exp(-z / 0.95), z) for z in zs]
    feet = Polygon([(-x, z) for x, z in right[::-1]] + right)
    xx = np.linspace(-2.8, 2.8, 40)
    feet = feet.difference(Polygon(list(zip(xx, 0.22 * np.sin(np.linspace(0, math.pi, 40)) - 0.001)) + [(2.8, -1), (-2.8, -1)]))
    # every branch tip gets a round bud with a hole; tips with no room are cut back until one fits
    alive = np.ones(len(nodes), bool)
    pads = []
    def pad_fits(j):
        d = nodes[j] - nodes[parent[j]]; d = d / (np.linalg.norm(d) + 1e-9)
        c = nodes[j] + d * 0.12
        if abs(c[0]) > P['half_w'] - P['pad_r'] + 0.05 or c[1] > P['height'] - P['pad_r'] + 0.1:
            return None
        if channel and abs(c[0]) < P['pad_r'] + 0.45:
            return None
        g = Point(*c).buffer(P['pad_r'] + P['clear'], 16)
        near = Point(*nodes[j]).buffer(1.1, 16)
        gb = g.bounds
        for k, sg in segs.items():
            if not alive[k]:
                continue
            b = sg.bounds
            if b[0] > gb[2] or b[2] < gb[0] or b[1] > gb[3] or b[3] < gb[1]:
                continue
            if g.intersects(sg.difference(near)):
                return None
        for q in pads:
            if q.distance(Point(*c)) < 2 * P['pad_r'] + P['clear']:
                return None
        return c
    leaves = [i for i in range(1, len(nodes)) if not children[i]]
    leaves.sort(key=lambda i: -nodes[i][1])
    for i in leaves:
        j = i
        while True:
            c = pad_fits(j)
            if c is not None:
                pads.append(Point(*c)); break
            alive[j] = False
            j = parent[j]
            if j <= 0 or nodes[j][1] < fork + 0.2 or sum(alive[k] for k in children[j]) > 0:
                break
    parts = [segs[i] for i in segs if alive[i]] + [feet] + [p.buffer(P['pad_r'], 24) for p in pads]
    tip_holes = [p.buffer(P['hole_d'] / 2, 20) for p in pads]
    # keep the twig / hole logic working on the pruned tree
    children = [[c for c in ch if alive[c]] for ch in children]
    base = unary_union(parts)
    if P['twigs']:
        base, twig_tips = add_droopers(base, nodes, np.where(alive, w, 0), rng, channel)
        base, t1 = add_twigs(base, nodes, parent, w, children, rng, channel, alive)
        g0 = P['twig_gap']; t2 = []
        for gp in (0.45, 0.32):
            P['twig_gap'] = gp
            base, tt = add_twigs(base, nodes, parent, w, children, rng, channel, alive)
            t2 += tt
        P['twig_gap'] = g0
        twig_tips += t1 + t2
    else:
        twig_tips = []
    occ = base
    base = occ
    for e in twig_tips:
        tip_holes.append(Point(*e).buffer(P['hole_d'] / 2, 20))
    shape = base.buffer(0.12, 12).buffer(-0.12, 12)       # fillets in the forks
    shape = shape.intersection(box(-P['half_w'] - 0.1, 0, P['half_w'] + 0.1, P['height'] + 0.2))
    # hanging holes on the thicker branches
    holes = []
    order = rng.permutation(len(nodes))
    for i in order:
        if i == 0 or not alive[i] or nodes[i][1] < P['cross_h'] + 0.8 or w[i] < P['hole_min_w']:
            continue
        holes.append(Point(*nodes[i]).buffer(P['hole_d'] / 2, 20))
    safe = list(tip_holes)
    for h in holes:
        if shape.contains(h.buffer(0.17)) and all(h.distance(o) > P['hole_gap'] for o in safe):
            safe.append(h)
    s = P['thickness'] + P['slot_fit']
    ch = P['cross_h']
    if channel:
        cut = box(-s / 2, ch, s / 2, P['height'] + 2)
    else:
        cut = box(-s / 2, -1, s / 2, ch).union(Polygon([(-s / 2 - .05, -.01), (s / 2 + .05, -.01), (s / 2, .18), (-s / 2, .18)]))
    shape = shape.difference(cut)
    if safe:
        shape = shape.difference(unary_union(safe))
    def tidy(g):   # fill tiny slivers enclosed between twigs, keep the round hanging holes
        return Polygon(g.exterior, [r for r in g.interiors if Polygon(r).area > 0.9 or Polygon(r).area < 0.05])
    if isinstance(shape, MultiPolygon):
        shape = MultiPolygon([tidy(g) for g in shape.geoms if g.area > 0.3])
        if len(shape.geoms) == 1:
            shape = shape.geoms[0]
    else:
        shape = tidy(shape)
    ntips = len(pads) + len(twig_tips)
    return dict(name=name, shape=shape, holes=len(safe), branches=ntips, tip_holes=len(tip_holes))


def coupon():
    s0 = P['thickness']
    w, h = 4.5, 1.4
    poly = box(0, 0, w, h)
    cut = []; eng = []
    for i, d in enumerate([-0.02, -0.01, 0.0, 0.01, 0.02]):
        x = 0.5 + i * 0.88
        cut.append(box(x - (s0 + d) / 2, h - 0.75, x + (s0 + d) / 2, h + 1))
        eng.append((f"{d:+.2f}" if d else "0", x, 0.38, 0.17))
    return poly.difference(unary_union(cut)), eng


def ring_d(coords, H, tx=0, ty=0):
    return 'M' + ' L'.join(f"{x + tx:.4f},{H - (y + ty):.4f}" for x, y in coords) + ' Z'


def text_d(txt, x, y, size, H):
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    tp = TextPath((0, 0), txt, size=size, prop=FontProperties(family='DejaVu Sans', weight='bold'))
    bb = tp.get_extents(); cx, cy = (bb.x0 + bb.x1) / 2, (bb.y0 + bb.y1) / 2
    return ' '.join(ring_d([(px - cx + x, py - cy + y) for px, py in poly], H) for poly in tp.to_polygons())


def write_sheet(path, half, with_coupon):
    W, H, m = P['sheet_w'], P['sheet_h'], P['margin']
    tx = W / 2; ty = m
    shp = half['shape']
    geoms = list(shp.geoms) if isinstance(shp, MultiPolygon) else [shp]
    L = ['<?xml version="1.0" encoding="UTF-8"?>',
         f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}in" height="{H}in" viewBox="0 0 {W} {H}">',
         f'<!-- Tree half {half["name"]} | RED = cut (hairline) | BLUE = engrave | material {P["thickness"]} in, slot {P["thickness"] + P["slot_fit"]:.3f} in -->',
         '<g id="CUT" fill="none" stroke="#FF0000" stroke-width="0.001">']
    for g in geoms:
        d = ring_d(g.exterior.coords, H, tx, ty) + ' ' + ' '.join(ring_d(i.coords, H, tx, ty) for i in g.interiors)
        L.append(f'<path d="{d}"/>')
    eng = []
    lab = 'A  slot up' if half['name'] == 'A' else 'B  slot down'
    eng.append(text_d(half['name'], tx + (0.62 if half['name'] == 'A' else 0), ty + 3.9, 0.55, H))
    if with_coupon:
        cp, ce = coupon()
        cx, cy = 0.25, 0.3
        L.append(f'<path id="TEST" d="{ring_d(cp.exterior.coords, H, cx, cy)}"/>')
        for t, x, y, sz in ce:
            eng.append(text_d(t, x + cx, y + cy, sz, H))
    L.append('</g><g id="ENGRAVE" fill="#0000FF" stroke="none" fill-rule="evenodd">')
    L += [f'<path d="{d}"/>' for d in eng]
    L.append('</g></svg>')
    open(path, 'w').write('\n'.join(L))


def build():
    return build_half('A', P['seed_A'], False), build_half('B', P['seed_B'], True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--thickness', type=float, default=P['thickness'])
    ap.add_argument('--slot-fit', type=float, default=P['slot_fit'])
    ap.add_argument('--out', default='out3')
    a = ap.parse_args()
    P['thickness'] = a.thickness; P['slot_fit'] = a.slot_fit
    os.makedirs(a.out, exist_ok=True)
    A, B = build()
    for h, cpn in ((A, True), (B, False)):
        b = h['shape'].bounds
        print(h['name'], 'size %.2f x %.2f in' % (b[2] - b[0], b[3] - b[1]), 'holes', h['holes'], 'branches', h['branches'],
              'parts', len(h['shape'].geoms) if isinstance(h['shape'], MultiPolygon) else 1)
        write_sheet(os.path.join(a.out, f'tree_half_{h["name"]}.svg'), h, cpn)
