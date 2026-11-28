import sys, math, subprocess, os
import numpy as np
import cairo

W, H, FPS = 1920, 1080, 30
CX, CY = W / 2, H / 2 + 20
NPTS = 360
MAXD = 19

# ---------------- timeline ----------------
T_POINT_IN = 0.0      # zero point fades in
T_CIRCLE = 3.0        # circle drawn 3-6
T_PTS = 6.0           # 360 points 6-11
T_SPOKES = 11.0       # 360 spokes 11-16
T_3D = 18.0           # tilt into 3D
T_3D_CIRC = 20.0      # 2 extra circles trace 20-25
T_4D = 30.0
DIM_DUR = 5.0
TRACE = 2.5
T_END_DIMS = T_4D + DIM_DUR * (MAXD - 3)   # 110
TOTAL = T_END_DIMS + 5.0                   # 115

def dim_start(n):
    """time when dimension n appears"""
    if n <= 2: return 0.0
    if n == 3: return T_3D
    return T_4D + DIM_DUR * (n - 4)

def current_dim(t):
    if t < T_3D: return 2
    if t < T_4D: return 3
    return min(MAXD, 4 + int((t - T_4D) // DIM_DUR))

# circles: (plane axes, appear time, trace duration)
CIRCLES = [((0, 1), None, None)]
CIRCLES.append(((1, 2), T_3D_CIRC, 2.5))
CIRCLES.append(((0, 2), T_3D_CIRC + 2.5, 2.5))
for n in range(4, MAXD + 1):
    CIRCLES.append(((n - 2, n - 1), dim_start(n), TRACE))

ang = np.linspace(0, 2 * np.pi, NPTS, endpoint=False)
COS, SIN = np.cos(ang), np.sin(ang)

def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)

def ramp_angle(t, t0, w, ramp=3.0):
    tau = t - t0
    if tau <= 0: return 0.0
    if tau < ramp: return w * tau * tau / (2 * ramp)
    return w * (tau - ramp / 2)

# rotation planes with speeds
rng = np.random.default_rng(7)
PLANES = []
PLANES.append(((1, 2), T_3D, 0.33))
PLANES.append(((0, 2), T_3D + 1.0, 0.21))
PLANES.append(((0, 1), T_3D + 2.0, 0.07))
for j in range(3, MAXD):
    t0 = dim_start(j + 1) + 0.3
    for i in sorted(set([j - 1, j - 2, (j * 5) % 3])):
        if 0 <= i < j:
            PLANES.append(((i, j), t0, float(rng.uniform(0.18, 0.42) * rng.choice([-1, 1]))))

def rotation(t):
    R = np.eye(MAXD)
    for (i, j), t0, w in PLANES:
        a = ramp_angle(t, t0, w)
        if a == 0.0: continue
        c, s = math.cos(a), math.sin(a)
        G = np.eye(MAXD)
        G[i, i] = c; G[j, j] = c; G[i, j] = -s; G[j, i] = s
        R = G @ R
    return R

DIRS = rng.normal(size=(MAXD, 3))
DIRS /= np.linalg.norm(DIRS, axis=1, keepdims=True)

def projection(t):
    M = np.zeros((3, MAXD))
    M[:, :3] = np.eye(3)
    for k in range(3, MAXD):
        M[:, k] = 0.85 * ease((t - dim_start(k + 1)) / 2.5) * DIRS[k]
    U, S, Vt = np.linalg.svd(M, full_matrices=False)
    return U @ Vt   # 3 x MAXD, orthonormal rows

def hue_rgb(h, s=0.75, v=1.0):
    i = int(h * 6) % 6; f = h * 6 - int(h * 6)
    p, q, tt = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    return [(v, tt, p), (q, v, p), (p, v, tt), (p, q, v), (tt, p, v), (v, p, q)][i]

def circle_color(k):
    if k == 0: return (1.0, 0.86, 0.55)
    return hue_rgb(((k - 1) / (MAXD - 1) * 0.85 + 0.5) % 1.0, 0.65, 1.0)

def fmt(n): return f"{n:,}"

def text(ctx, s, x, y, size, weight=cairo.FONT_WEIGHT_NORMAL, alpha=1.0, align="left", color=(1, 1, 1), face="Inter"):
    ctx.select_font_face(face, cairo.FONT_SLANT_NORMAL, weight)
    ctx.set_font_size(size)
    ext = ctx.text_extents(s)
    if align == "center": x -= ext.x_advance / 2
    elif align == "right": x -= ext.x_advance
    ctx.set_source_rgba(*color, alpha)
    ctx.move_to(x, y)
    ctx.show_text(s)

def draw_frame(ctx, t):
    # background
    g = cairo.RadialGradient(CX, CY, 50, CX, CY, 1100)
    g.add_color_stop_rgb(0, 0.045, 0.05, 0.09)
    g.add_color_stop_rgb(1, 0.008, 0.01, 0.02)
    ctx.set_source(g); ctx.paint()

    n = current_dim(t)
    fade_out = 1.0 - ease((t - (TOTAL - 1.5)) / 1.5)
    radius = 350 * (1 + 0.011 * max(0, n - 3))
    # smooth radius growth
    if t >= T_4D:
        frac = ease(((t - T_4D) % DIM_DUR) / 1.5) if n < MAXD or t < T_END_DIMS else 1.0
        prev = 350 * (1 + 0.011 * max(0, n - 4))
        radius = prev + (radius - prev) * frac

    R = rotation(t)
    PR = projection(t) @ R   # 3 x MAXD
    # keep the structure filling the sphere as dimensions are added
    norms = []
    for k, ((a, b), t0, dur) in enumerate(CIRCLES):
        if k == 0 or t >= t0:
            Pk = np.zeros((NPTS, MAXD)); Pk[:, a] = COS; Pk[:, b] = SIN
            norms.append(np.linalg.norm(Pk @ PR.T, axis=1))
    allc = np.concatenate(norms)
    mean_norm, max_norm = float(np.mean(allc)), float(np.max(allc))
    PR = PR * min(max(1.0, 0.82 / mean_norm), 0.97 / max_norm if n > 3 else 1.0)
    D = 6.0

    # faint sphere glow from 4D on
    sph = ease((t - T_4D) / 3.0) * fade_out
    if sph > 0:
        sg = cairo.RadialGradient(CX, CY, radius * 0.2, CX, CY, radius * 1.12)
        sg.add_color_stop_rgba(0, 0.4, 0.5, 1.0, 0.0)
        sg.add_color_stop_rgba(0.85, 0.4, 0.55, 1.0, 0.05 * sph)
        sg.add_color_stop_rgba(1.0, 0.4, 0.55, 1.0, 0.0)
        ctx.set_source(sg); ctx.arc(CX, CY, radius * 1.15, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgba(0.6, 0.7, 1.0, 0.18 * sph)
        ctx.set_line_width(1.2)
        ctx.arc(CX, CY, radius * 1.06, 0, 2 * math.pi); ctx.stroke()

    n_circ_visible = 0
    for k, ((a, b), t0, dur) in enumerate(CIRCLES):
        # reveal fractions
        if k == 0:
            ring_f = ease((t - T_CIRCLE) / 3.0)
            pts_f = min(1, max(0, (t - T_PTS) / 5.0))
            sp_f = min(1, max(0, (t - T_SPOKES) / 5.0))
        else:
            f = min(1, max(0, (t - t0) / dur))
            ring_f = pts_f = f
            sp_f = min(1, max(0, (t - t0 - 0.4) / dur))
        if ring_f <= 0 and pts_f <= 0: continue
        if pts_f >= 1: n_circ_visible += 1
        # n-D points
        P = np.zeros((NPTS, MAXD))
        P[:, a] = COS; P[:, b] = SIN
        Q = P @ PR.T
        x, y, z = Q[:, 0], Q[:, 1], Q[:, 2]
        sc = D / (D - z)
        sx = CX + radius * sc * x
        sy = CY - radius * sc * y
        depth = (z + 1) / 2  # 0 back .. 1 front
        col = circle_color(k)
        nshow_p = int(round(pts_f * NPTS))
        nshow_s = int(round(sp_f * NPTS))
        total_circ = max(1, sum(1 for c in CIRCLES if c[1] is None or t >= c[1]))
        sp_alpha = (0.22 if total_circ == 1 else 0.30 / math.sqrt(total_circ)) * fade_out

        # spokes
        if nshow_s > 0:
            ctx.set_line_width(0.7)
            for bin_lo, bin_hi, bmul in ((0, 0.34, 0.45), (0.34, 0.67, 0.75), (0.67, 1.01, 1.0)):
                idx = [i for i in range(nshow_s) if bin_lo <= depth[i] < bin_hi]
                if not idx: continue
                for i in idx:
                    ctx.move_to(CX, CY); ctx.line_to(sx[i], sy[i])
                ctx.set_source_rgba(*col, sp_alpha * bmul)
                ctx.stroke()

        # ring
        if ring_f > 0:
            m = max(2, int(ring_f * NPTS))
            ctx.set_line_width(1.6 if k == 0 and t < T_3D else 1.1)
            ctx.move_to(sx[0], sy[0])
            for i in range(1, m): ctx.line_to(sx[i], sy[i])
            if ring_f >= 1: ctx.close_path()
            else:
                # partial segment toward next point
                fr = ring_f * NPTS - (m - 1)
                i2 = m % NPTS
                ctx.line_to(sx[m - 1] + (sx[i2] - sx[m - 1]) * min(1, fr), sy[m - 1] + (sy[i2] - sy[m - 1]) * min(1, fr))
            ctx.set_source_rgba(*col, 0.55 * fade_out)
            ctx.stroke()
            # drawing tip glow (2D circle phase)
            if k == 0 and 0 < ring_f < 1:
                th = ring_f * 2 * math.pi
                ex, ey = CX + radius * math.cos(th), CY - radius * math.sin(th)
                tg = cairo.RadialGradient(ex, ey, 0, ex, ey, 22)
                tg.add_color_stop_rgba(0, 1, 0.95, 0.8, 0.9); tg.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
                ctx.set_source(tg); ctx.arc(ex, ey, 22, 0, 2 * math.pi); ctx.fill()

        # points
        if nshow_p > 0:
            big = (k == 0 and t < T_3D)
            for bin_lo, bin_hi, bmul in ((0, 0.34, 0.4), (0.34, 0.67, 0.7), (0.67, 1.01, 1.0)):
                any_ = False
                for i in range(nshow_p):
                    if bin_lo <= depth[i] < bin_hi:
                        r = (2.4 if big else 1.5) * sc[i]
                        ctx.new_sub_path(); ctx.arc(sx[i], sy[i], r, 0, 2 * math.pi); any_ = True
                if any_:
                    c2 = tuple(min(1, c * 0.6 + 0.4) for c in col)
                    ctx.set_source_rgba(*c2, bmul * fade_out)
                    ctx.fill()
            # newest point sparkle while tracing
            if nshow_p < NPTS:
                i = nshow_p - 1
                tg = cairo.RadialGradient(sx[i], sy[i], 0, sx[i], sy[i], 14)
                tg.add_color_stop_rgba(0, 1, 1, 1, 0.9); tg.add_color_stop_rgba(1, *col, 0)
                ctx.set_source(tg); ctx.arc(sx[i], sy[i], 14, 0, 2 * math.pi); ctx.fill()

    # zero point
    za = ease((t - 0.3) / 2.0)
    pulse = 1 + 0.08 * math.sin(t * 2.2)
    zg = cairo.RadialGradient(CX, CY, 0, CX, CY, 60 * pulse)
    zg.add_color_stop_rgba(0, 1, 0.97, 0.88, 0.95 * za)
    zg.add_color_stop_rgba(0.12, 1, 0.88, 0.6, 0.55 * za)
    zg.add_color_stop_rgba(1, 1, 0.75, 0.4, 0)
    ctx.set_source(zg); ctx.arc(CX, CY, 60 * pulse, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, za); ctx.arc(CX, CY, 4.5, 0, 2 * math.pi); ctx.fill()

    # ------------- labels -------------
    ta = fade_out
    # title
    title_a = ease((t - 0.8) / 1.5) * ta
    text(ctx, "THE MONAD", 80, 92, 22, cairo.FONT_WEIGHT_BOLD, 0.55 * title_a, color=(1, 0.88, 0.65))

    # zero label only at the start
    if t < T_CIRCLE + 1.5:
        la = ease((t - 1.0) / 1.0) * (1 - ease((t - T_CIRCLE - 0.5) / 1.0))
        text(ctx, "0  ·  the zero point", CX, CY + 70, 26, alpha=0.85 * la, align="center", color=(1, 0.92, 0.78))

    # dimension heading
    if t >= T_CIRCLE:
        if t < T_3D:
            dlabel = "2D"
            if t < T_PTS: sub = "the circle drawn around the point"
            elif t < T_SPOKES: sub = f"{fmt(min(360, int(round((t - T_PTS) / 5 * 360))))} points on the circle"
            else: sub = f"{fmt(min(360, int(round((t - T_SPOKES) / 5 * 360))))} lines to the center"
            total = 360 if t >= T_PTS + 5 else min(360, max(0, int(round((t - T_PTS) / 5 * 360))))
            formula = "1 × 360°"
        else:
            dlabel = f"{n}D"
            sub = "three-dimensional plane · rotating" if n == 3 else ("four dimensions · the sphere" if n == 4 else f"{n} dimensions · the sphere grows")
            formula = f"{n} × 360"
            total = 0
            for k, (_, t0, dur) in enumerate(CIRCLES):
                if k == 0: total += 360
                elif t >= t0: total += int(round(min(1, (t - t0) / dur) * 360))
        # heading fade on change
        t_change = T_CIRCLE if t < T_3D else dim_start(n)
        ha = (0.3 + 0.7 * ease((t - t_change) / 0.8)) * ta if t_change > T_CIRCLE else ease((t - t_change) / 0.8) * ta
        text(ctx, dlabel, 80, 190, 96, cairo.FONT_WEIGHT_BOLD, ha, face="Inter Display")
        text(ctx, sub, 82, 236, 26, alpha=0.7 * ha)
        # right side counter
        if t >= T_PTS:
            text(ctx, formula, W - 80, 150, 40, cairo.FONT_WEIGHT_NORMAL, 0.75 * ta, align="right", color=(1, 0.88, 0.65))
            text(ctx, fmt(total), W - 80, 230, 72, cairo.FONT_WEIGHT_BOLD, ta, align="right", face="Inter Display")
            text(ctx, "points  ·  lines to center", W - 80, 268, 22, alpha=0.55 * ta, align="right")

    # dimension ladder at bottom
    if t >= T_SPOKES:
        la = ease((t - T_SPOKES) / 1.0) * ta
        x0, step, yb = W / 2 - 18 * 46 / 2, 46, H - 60
        for d in range(2, MAXD + 1):
            on = d <= (n if t >= T_3D else 2)
            cur = d == (n if t >= T_3D else 2)
            xx = x0 + (d - 2) * step
            text(ctx, str(d), xx, yb, 20 if cur else 17,
                 cairo.FONT_WEIGHT_BOLD if cur else cairo.FONT_WEIGHT_NORMAL,
                 la * (1.0 if cur else (0.6 if on else 0.2)), align="center",
                 color=(1, 0.88, 0.65) if cur else (1, 1, 1))
        text(ctx, "D", x0 + 17 * step + 26, yb, 17, alpha=0.4 * la)

    # finale line
    if t > T_END_DIMS:
        fa = ease((t - T_END_DIMS) / 1.2) * ta
        text(ctx, "19 dimensions  ·  6,840 points  ·  one center", CX, H - 110, 30,
             cairo.FONT_WEIGHT_NORMAL, 0.9 * fa, align="center", color=(1, 0.92, 0.78))


def render_png(t, path):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_GOOD)
    draw_frame(ctx, t)
    surf.write_to_png(path)

def render_segment(t0, t1, out):
    tmp = out.replace(".mp4", ".tmp.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
           "-r", str(FPS), tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    f0, f1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    for f in range(f0, f1):
        ctx = cairo.Context(surf)
        ctx.set_antialias(cairo.ANTIALIAS_GOOD)
        draw_frame(ctx, f / FPS)
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, out)
    else:
        sys.exit(1)

if __name__ == "__main__":
    if sys.argv[1] == "png":
        for ts in sys.argv[2:]:
            render_png(float(ts), f"/home/claude/monad/frame_{ts}.png")
    elif sys.argv[1] == "seg":
        render_segment(float(sys.argv[2]), float(sys.argv[3]), sys.argv[4])
    elif sys.argv[1] == "total":
        print(TOTAL)
