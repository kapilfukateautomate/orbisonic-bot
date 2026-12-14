"""billiards: two rooms, the same balls. Hundreds of balls start at the same spot with almost
the same direction (a tiny fraction of a degree apart). In the round room (top) they stay a
neat group forever: order. In the stadium (bottom: a rectangle with round ends) they scatter
until they fill the whole room: chaos. Real reflection physics; only the shape is different.

Runs on the shared satisfying format (bot/sim/fmt.py): some balls in each room draw their
paths; the top paths weave a neat star, the bottom paths fill the stadium.
"""

import numpy as np

from .. import fmt, theme
from ..scene import Wall

NAME = "billiards"
FAMILY = "bouncing"
FINGERPRINT = ["room", "balls", "spread_deg", "angle_deg"]
SPEED = 1.6                      # room units per second
SUB = 8                          # physics steps per frame at 60 fps
ST_L, ST_R = 0.6, 0.7            # stadium: half straight length, end radius
ELL = (1.3, 0.85)
SAMPLES_PER_S = 60               # path samples per build second
TRAILS = 36                      # balls per room whose paths are drawn
S = 0.5                          # room size in unit coords
CY_TOP, CY_BOT = 0.52, -0.55


def random_params(rng):
    return {
        "room": str(rng.choice(["circle", "ellipse"])),
        "balls": int(rng.choice([300, 500, 800])),
        "spread_deg": float(rng.choice([0.01, 0.05, 0.2])),
        # aimed so they reach the stadium's round ends soon (near-vertical shots bounce
        # between the flat walls for a long time and look orderly)
        "angle_deg": int(rng.integers(15, 60)) + 180 * int(rng.integers(0, 2)),
        "answer": "Same balls. The shape decides: order or chaos.",
    }


def final_count(recipe):
    return int(recipe["balls"])


def _bounce(p, v, room):
    """Reflect balls that left the room; returns a mask of who bounced."""
    if room == "circle":
        d = np.hypot(p[:, 0], p[:, 1])
        out = d > 1
        nrm = p[out] / d[out, None]
        p[out] = nrm * (2 - d[out, None])
    elif room == "ellipse":
        a, b = ELL
        f = (p[:, 0] / a) ** 2 + (p[:, 1] / b) ** 2
        out = f > 1
        g = np.stack([p[out, 0] / a ** 2, p[out, 1] / b ** 2], 1)
        nrm = g / np.linalg.norm(g, axis=1, keepdims=True)
        p[out] = p[out] / np.sqrt(f[out, None]) * (1 - 1e-9)
    else:                                                   # stadium
        side = np.abs(p[:, 0]) > ST_L
        c = np.stack([np.sign(p[:, 0]) * ST_L, np.zeros(len(p))], 1)
        q = p - c
        d = np.hypot(q[:, 0], q[:, 1])
        out_end = side & (d > ST_R)
        out_mid = ~side & (np.abs(p[:, 1]) > ST_R)
        out = out_end | out_mid
        nrm = np.zeros((len(p), 2))
        nrm[out_end] = q[out_end] / d[out_end, None]
        nrm[out_mid, 1] = np.sign(p[out_mid, 1])
        p[out_end] = c[out_end] + nrm[out_end] * (2 * ST_R - d[out_end, None])
        p[out_mid, 1] = np.sign(p[out_mid, 1]) * (2 * ST_R - np.abs(p[out_mid, 1]))
        nrm = nrm[out]
    vn = np.sum(v[out] * nrm, 1, keepdims=True)
    v[out] = v[out] - 2 * np.maximum(vn, 0) * nrm
    return out


def simulate(room, n, spread_deg, angle_deg, start, duration, fps):
    ang = np.radians(angle_deg + spread_deg * (np.arange(n) / max(1, n - 1) - 0.5))
    p = np.tile(np.asarray(start, float), (n, 1))
    v = SPEED * np.stack([np.cos(ang), np.sin(ang)], 1)
    frames = int(round(duration * fps)) + 1
    sub = max(1, int(round(SUB * 60 / fps)))
    dt = 1 / fps / sub
    pos = np.zeros((frames, n, 2), np.float32)
    hits = []
    for f in range(frames):
        pos[f] = p
        for _ in range(sub):
            p += v * dt
            hit = _bounce(p, v, room)
            if hit.any():
                hits.append((f / fps, np.where(hit)[0]))
    return pos, hits


def outline(room, steps=240):
    s = np.linspace(0, 2 * np.pi, steps)
    if room == "circle":
        return np.stack([np.cos(s), np.sin(s)], 1)
    if room == "ellipse":
        return np.stack([ELL[0] * np.cos(s), ELL[1] * np.sin(s)], 1)
    a = np.linspace(-np.pi / 2, np.pi / 2, steps // 2)
    right = np.stack([ST_L + ST_R * np.cos(a), ST_R * np.sin(a)], 1)
    left = np.stack([-ST_L - ST_R * np.cos(a), -ST_R * np.sin(a)], 1)
    return np.vstack([right, left, right[:1]])


def build(recipe, w, h, fps):
    room = recipe["room"]
    n = int(recipe["balls"])
    B = fmt.build_seconds(recipe)
    args = (n, float(recipe["spread_deg"]), float(recipe["angle_deg"]), (0.12, -0.2), B, SAMPLES_PER_S)
    top, top_hits = simulate(room, *args)
    bot, bot_hits = simulate("stadium", *args)
    size = S / (ELL[0] if room == "ellipse" else 1.0)
    top_u = top * size + np.array([0, CY_TOP], np.float32)
    bot_u = bot * (S / (ST_L + ST_R) * 1.25) + np.array([0, CY_BOT], np.float32)
    bscale = S / (ST_L + ST_R) * 1.25
    frames = len(top)
    show = np.unique(np.linspace(0, n - 1, min(n, TRAILS)).astype(int))
    cols = theme.gradient(np.linspace(0.15, 1.0, n))
    paths = [top_u[:, k] for k in show] + [bot_u[:, k] for k in show]
    pc = [np.tile(cols[k], (frames, 1)) for k in show] * 2
    look = fmt.Look(paths=paths, colors=pc, width=1.2, alpha=0.6, spin=0.0)
    rooms = [outline(room) * size + [0, CY_TOP], outline("stadium") * bscale + [0, CY_BOT]]
    spread = np.ptp(bot, axis=1).max(axis=1)
    over = np.where(spread > 0.9)[0]
    f_split = int(over[0]) if len(over) else frames - 1
    word = "round room" if room == "circle" else "oval"

    def draw(u, lay):
        f = frames - 1 if u >= 1 else min(frames - 1, int(u * (frames - 1)))
        spec = fmt.flat(fmt.part(look, [f + 1] * len(paths)), lay)
        spec.walls = [Wall(lay.px(P), theme.wall(), 2.2 * lay.u, 0.55) for P in rooms]
        spec.balls = lay.px(np.concatenate([top_u[f], bot_u[f]]))
        spec.ball_colors = np.concatenate([cols, cols])
        spec.ball_radius = float(np.clip(6 - 0.004 * n, 2.5, 5)) * lay.u
        if f < f_split:
            spec.question = f"Same {n} balls, same start. Top: {word}. Bottom: stadium."
            spec.counter = "both groups together"
        else:
            spec.question = f"The stadium scatters them. The {word} can't."
            spec.counter = "top: order · bottom: chaos"
        return spec

    notes = []
    ears = set(show[:: max(1, len(show) // 8)].tolist())
    for hits, lo in ((top_hits, 0.55), (bot_hits, 0.0)):
        for tt, idx in hits:
            for b in idx:
                if b in ears:
                    notes.append((min(1.0, tt / B), lo + 0.45 * (b / max(1, n - 1)), 0.3 + 0.4 * (b % 2), 0.5))
    notes.append((f_split / (frames - 1), 0.0, 0.5, 1.0))
    words = fmt.Words(hook_counter="order vs chaos", finale="Top: order. Bottom: chaos.",
                      finale_counter=f"{n} balls in each room", answer=recipe["answer"],
                      end_counter="only the shape is different")
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
