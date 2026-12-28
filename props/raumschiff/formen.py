# -*- coding: utf-8 -*-
"""
Three simple shapes to choose from for the original Nomai spaceship of these mods. Closed hulls, no deck, no skids.

    blender -b -P props/raumschiff/formen.py -- out_folder --form a|b|c [--px 960] [--samples 16]

The bow points to -x, z is up, metres. Uses the mesh helpers of props/wacholder/wacholder.py.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "..", "wacholder", "wacholder.py"), encoding="utf-8").read().split("\ndef main():")[0])
MATERIALS["Licht"] = lambda: material("Licht", (1.0, 0.50, 0.17), 0.4, glow=2.6)
WOUND = []      # (centre, radius): here the hull is torn open


def torn(p):
    return max([1 - (p - Vector(c)).length / r for c, r in WOUND] + [-9]) + 0.3 * noise.noise(p * 0.3)


def polygon(n, w, h, turn=0.5, flat=1.0):
    """corners (y, z) of a section with n sides; flat < 1 cuts off the underside"""
    out = []
    for k in range(n):
        a = TAU * (k + turn) / n
        z = h * math.sin(a)
        out.append((w * math.cos(a), z if z > 0 else z * flat))
    return out


def loft(xs, sec, mid=(0, 0), roof=(), copper=(), ribs=3, lit=(), plate=2.7):
    """A closed hull of plates through the sections sec(x) -> corners, around the axis `mid` (y, z).
    roof: sides of dark green plates, copper: corners with an inlay, lit: sides with pointed windows."""
    pt = lambda x, k, s: Vector((x, 0, 0)) + (Vector((0, *sec(x)[k % n])).lerp(Vector((0, *sec(x)[(k + 1) % n])), s)) + Vector((0, *mid))    # noqa: E731
    n = len(sec(xs[0]))
    g = [[pt(x, k, 0) for k in range(n + 1)] for x in xs]
    axis = lambda x: Vector((x, *mid))        # noqa: E731
    for i in range(len(xs) - 1):
        a, b = xs[i], xs[i + 1]
        for k in range(n):
            wide = max((pt(x, k, 0) - pt(x, k, 1)).length for x in (a, b))
            m = max(1, round(wide / plate))
            c = [pt(a, k, 0), pt(b, k, 0), pt(b, k, 1), pt(a, k, 1)]
            nm = (c[2] - c[0]).cross(c[3] - c[1]).normalized()
            nm = nm if nm.dot((c[0] + c[2]) / 2 - axis((a + b) / 2)) > 0 else -nm
            for j in range(m):
                q = [pt(a, k, j / m), pt(b, k, j / m), pt(b, k, (j + 1) / m), pt(a, k, (j + 1) / m)]
                o = (q[0] + q[1] + q[2] + q[3]) / 4
                t = torn(o)
                if t > 0.05:
                    continue
                q = [p.lerp(o, 0.025) + nm * (0.22 + rnd.uniform(0, 0.05)) for p in q]
                gone = [(rnd.choice((0, 1)), rnd.choice((0, 1)), rnd.uniform(0.5, 1.1))] if t > -0.3 or rnd.random() < 0.08 else ()
                slab(ROOF if k in roof else STONE, q, 0.3, nm, 0.5 + rnd.uniform(-0.13, 0.13), (6, 5), 0.06, gone)
            if k in lit and i % 2 == 1 and wide > 2.6 and torn((c[0] + c[2]) / 2) < -0.4:
                o, up = (c[0] + c[2]) / 2 + nm * 0.24, (c[2] + c[3] - c[0] - c[1]).normalized()
                up = up if up.z >= 0 else -up
                window(look(o - up * min(1.5, wide * 0.32), nm, up), 1.15, min(3.0, wide * 0.62))
    dark = [[p.lerp(axis(p.x), 0.03) for p in row] for row in g]      # dark inner skin, open at the wounds
    J, fine = n * 6, 5
    skin = []
    for i in range((len(xs) - 1) * fine + 1):
        u = min(i / fine, len(xs) - 1.0001)
        lo = int(u)
        skin.append([dark[lo][j // 6 if j < J else n - 1].lerp(dark[lo][j // 6 + 1 if j < J else n], (j % 6) / 6 if j < J else 1).lerp(
            dark[lo + 1][j // 6 if j < J else n - 1].lerp(dark[lo + 1][j // 6 + 1 if j < J else n], (j % 6) / 6 if j < J else 1), u - lo) for j in range(J + 1)])
    sheet(DARK, skin, 0.2, lambda i, j: (skin[i][j] - axis(skin[i][j].x)).normalized(), lambda i, j: torn(skin[i][j]) < 0.12)
    for i, x in enumerate(xs):
        loop = [p.lerp(axis(x), 0.09) for p in g[i]]
        tube(FRAME, [loop[k // 4].lerp(loop[k // 4 + 1], (k % 4) / 4) for k in range(n * 4)] + [loop[-1]], 0.3, 7)
        if i % ribs == 0 and all(torn(p) < -0.15 for p in g[i]):
            tube(COPPER, [p + (p - axis(x)).normalized() * 0.22 for p in g[i] + [g[i][1]]], 0.27, 8)
    for k in copper:
        run = []
        for i in range(len(xs) * 4 - 3):
            u = min(i / 4, len(xs) - 1.0001)
            p = g[int(u)][k].lerp(g[int(u) + 1][k], u - int(u))
            if torn(p) > -0.05:
                if len(run) > 3:
                    tube(COPPER, run, 0.22, 8, torn=True)
                run = []
            else:
                run.append(p + (p - axis(p.x)).normalized() * 0.2)
        if len(run) > 3:
            tube(COPPER, run, 0.22, 8)
    for i in (0, -1):           # closed ends
        o = [p.lerp(axis(p.x), 0.02) for p in g[i][:n]]
        STONE.add(o, [tuple(range(n))], 0.45)


def engine(x, y, z, r):
    E = look(Vector((x, y, z)), (1, 0, 0), (0, 0, 1))
    turned(STONE, [(r * 0.9, -5.0), (r, -3.0), (r, 0.0), (r * 0.86, 0.9)], E, 28)
    turned(COPPER, [(r * 0.75, 0.8), (r * 0.68, 1.4), (r * 0.86, 2.7), (r * 1.08, 3.9), (r * 1.0, 3.9), (r * 0.6, 1.6)], E, 36, 0.42)
    turned(GLOW, [(r * 0.6, 1.3), (r * 0.5, 1.75), (0.03, 2.0)], E, 24)
    for h, k in ((-3.0, 1.03), (0.0, 1.03), (0.9, 0.9), (3.9, 1.05)):
        ring(COPPER, E @ Vector((0, 0, h)), (1, 0, 0), r * k, 0.16, 40, 8)


def steps(a, b, n):
    return [a + (b - a) * k / n for k in range(n + 1)]


def form_a():
    """the spindle: one long eight-sided hull, a raised bridge that grows out of its back, three engines"""
    WOUND.extend([((6, 8.5, 2), 8.0), ((-24, -6, -3), 5.5)])
    size = lambda x: 0.14 + 0.86 * smooth(-54, -14, x) ** 0.8 - 0.36 * smooth(14, 42, x)          # noqa: E731
    loft(steps(-52, 42, 30), lambda x: polygon(8, 9.6 * size(x), 8.2 * size(x)), roof=(1, 2), copper=(0, 3, 4, 7), lit=(0, 7, 3, 4))
    top = lambda x: 0.12 + 0.88 * smooth(-26, -12, x) * (1 - 0.75 * smooth(4, 22, x))       # noqa: E731
    loft(steps(-25, 21, 14), lambda x: polygon(6, 4.6 * top(x), 5.4 * top(x), 0.0), (0, 5.9), roof=(1,), copper=(1, 2), lit=(0, 2), ribs=2)
    for y, z in ((0, 2.6), (3.0, -2.0), (-3.0, -2.0)):
        engine(43.5, y, z, 2.2)
    turned(COPPER, [(1.5, -0.6), (1.35, 0.4), (0.6, 2.4), (0.3, 5.5), (0.05, 9.0)], look(Vector((-52, 0, 0)), (-1, 0, 0), (0, 0, 1)), 16)


def form_b():
    """the gate: two unequal hulls side by side, held by pointed arches, the core burns between them"""
    WOUND.extend([((14, -15, 2), 7.0), ((-20, 13, 3), 5.0)])
    for y, x0, x1 in ((11.0, -46, 38), (-11.0, -30, 38)):
        s = lambda x, x0=x0: 0.16 + 0.84 * smooth(x0 - 1, x0 + 24, x) ** 0.8 - 0.30 * smooth(18, 38, x)       # noqa: E731
        loft(steps(x0, x1, int((x1 - x0) / 3.2)), lambda x, s=s: polygon(6, 5.2 * s(x), 6.6 * s(x), 0.5), (y, 0), roof=(0, 1) if y > 0 else (0, 1), copper=(0, 2, 3, 5), lit=(2, 5))
        engine(39.5, y, 0, 3.0)
    for x in (-10, 2, 14, 26):       # arches above and below
        for s in (1, -1):
            for w in (1, -1):
                pts = curve([Vector((x, w * 9.5, s * 3.0)), Vector((x, w * 7.6, s * 7.2)), Vector((x, w * 3.6, s * 10.4)), Vector((x, 0, s * 12.6))], 24)
                tube(STONE, pts, [1.25 - 0.022 * k for k in range(24)], 10)
                tube(COPPER, [p + Vector((0, w * 0.55, s * 1.0)) for p in pts], 0.22, 8)
            turned(COPPER, [(0.9, -0.6), (1.0, 0.2), (0.4, 1.2), (0.08, 3.2)], look(Vector((x, 0, s * 12.4)), (0, 0, s), (1, 0, 0)), 14)
    for x in (-16, 32):              # bridges with the axle of the core
        loft([x - 2.2, x, x + 2.2], lambda q: [(8.5, 1.9), (-8.5, 1.9), (-8.5, -1.9), (8.5, -1.9)], roof=(0,), copper=(), lit=(), ribs=1)
    tube(COPPER, [Vector((q, 0, 0)) for q in (-15, 0, 15, 31)], 0.7, 14)
    turned(GLOW, [(0.8, -7), (2.6, -4), (3.4, 0), (2.6, 4), (0.8, 7)], look(Vector((8, 0, 0)), (1, 0, 0), (0, 0, 1)), 8)
    for q in (-6, -2, 2, 6):
        ring(COPPER, Vector((8 + q, 0, 0)), (1, 0, 0), 4.6 - 0.05 * q * q, 0.24, 48, 8)
    for k in range(6):
        a = TAU * k / 6
        tube(COPPER, curve([Vector((8 + q, r * math.cos(a), r * math.sin(a))) for q, r in ((-10, 0.6), (-6, 2.8), (0, 4.6), (6, 2.8), (10, 0.6))], 24), 0.2, 7)


def form_c():
    """the chain: three closed sections threaded on one spine, the middle one is the largest and torn open"""
    WOUND.extend([((3, 9, 4), 7.5)])
    tube(COPPER, [Vector((x, 0, 0)) for x in steps(-34, 36, 10)], 1.7, 16)
    parts = ((-50, -24, 6.2, 5.4, 6), (-15, 17, 10.6, 9.4, 10), (24, 38, 7.0, 6.4, 5))
    for i, (a, b, w, h, n) in enumerate(parts):
        def s(x, a=a, b=b, i=i):
            if i == 0:
                return 0.12 + 0.88 * smooth(a - 1, b - 6, x) ** 0.75 - 0.25 * smooth(b - 5, b, x)
            return 0.62 + 0.38 * smooth(a, a + 6, x) - 0.38 * smooth(b - 6, b, x)
        loft(steps(a, b, n), lambda x, s=s: polygon(8, w * s(x), h * s(x)), roof=(1, 2), copper=(0, 3, 4, 7), lit=(0, 3, 4, 7), ribs=2)
    for a, b, r in ((-25, -14, 4.0), (16, 25, 4.6)):         # struts and rings in the gaps
        for k in range(8):
            t0, t1 = TAU * (k + 0.5) / 8, TAU * (k + 1.5 if k % 2 else k - 0.5) / 8
            tube(STONE, [Vector((a, r * math.cos(t0), r * math.sin(t0))), Vector((b, r * math.cos(t1), r * math.sin(t1)))], 0.42, 10)
        ring(COPPER, Vector(((a + b) / 2, 0, 0)), (1, 0, 0), r, 0.35, 56, 8)
        for k in range(4):
            t = TAU * k / 4
            tube(DARK, curve([Vector((a, 2.4 * math.cos(t), 2.4 * math.sin(t))), Vector(((a + b) / 2, 3.1 * math.cos(t + 0.3), 3.1 * math.sin(t + 0.3))), Vector((b, 2.4 * math.cos(t), 2.4 * math.sin(t)))], 14), 0.24, 7)
    for k in range(4):
        t = TAU * (k + 0.5) / 4
        engine(39, 3.1 * math.cos(t), 3.1 * math.sin(t), 1.9)
    turned(COPPER, [(0.9, -0.6), (0.8, 0.4), (0.4, 2.2), (0.05, 6.0)], look(Vector((-50, 0, 0)), (-1, 0, 0), (0, 0, 1)), 16)


def main():
    os.makedirs(OUT, exist_ok=True)
    f = opt("--form", "a")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    {"a": form_a, "b": form_b, "c": form_c}[f]()
    make()
    s, cam = stage()
    for o in [o for o in bpy.data.objects if o.name.startswith("Glutlicht")]:
        bpy.data.objects.remove(o)
    px = int(opt("--px", 800))
    s.render.resolution_x, s.render.resolution_y = px, px * 9 // 16
    for i, (eye, at) in enumerate((((-82, 78, 32), (-4, 0, 0)), ((86, 62, 20), (0, 0, 0)))):
        cam.location, cam.data.lens = eye, 36
        cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = os.path.join(OUT, f"form_{f}_{i + 1}.png")
        bpy.ops.render.render(write_still=True)


main()
