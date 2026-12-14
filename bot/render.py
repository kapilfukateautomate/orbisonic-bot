"""Draws any Scene to an MP4 (frames are piped straight into ffmpeg, never saved).

Look: dark navy background, glowing walls and balls, trail lines that are ADDED to a canvas
(so lines stay and crossings glow brighter; they fade very slowly, half-life TRAIL_HALF_LIFE),
and the text band at the top (white question, big yellow counter).

Neon (8 Dec 2026): bright line cores turn white-hot while their halo keeps the neon colour, lines
are thicker, and a fixed fine dither stops dark gradients from banding after YouTube's re-encode.

Light is mixed in HDR (values may go far above 1): bright parts bloom outward, then a tone map
on each pixel's brightest channel squeezes it back into 0..1 keeping the colour ratios, so dense webs and
bursts stay rainbow-coloured instead of turning into flat white blobs.
"""

import math
import os
import subprocess
import time

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_PATHS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "C:/Windows/Fonts/arialbd.ttf"]
from .sim import theme

BG_TOP = np.array(theme.BG_EDGE, np.float32)
BG_MID = np.array(theme.BG_CENTRE, np.float32)
WHITE = theme.TEXT
YELLOW = theme.COUNTER           # the counter colour (the palette's neon; see Painter)
TRAIL_HALF_LIFE = 20.0          # seconds until an old line is half as bright
EXPOSURE = 1.6
ENCODE_CRF = "17"             # x264 quality (lower = sharper)
LOUDNESS_I = -18              # LUFS: gentle (owner, 14 Dec 2026: the sounds were hard to listen to)
WHITE_POINT = 4.0               # HDR level that maps to full brightness
CORE_FROM = 1.6                 # HDR level where a neon core starts turning white
CORE_MAX = 0.30                 # how white the hottest core gets (the colour stays strong neon)
LINE_W = 2.2                    # trail line width at 1080 px wide (was 1.6: bolder on phones)
DITHER = 0.9 / 255              # +- fine noise before 8-bit: no banding in dark gradients


def _font(size):
    for p in FONT_PATHS:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


class Painter:
    def __init__(self, w, h, fps=30):
        self.w, self.h = w, h
        self.decay = np.float32(0.5 ** (1.0 / (TRAIL_HALF_LIFE * fps)))
        self.u = w / 1080
        self.trail = np.zeros((h, w, 3), np.float32)
        self.layer = np.zeros((h, w, 3), np.uint8)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt(((xx - w / 2) / w) ** 2 + ((yy - h * 0.55) / h) ** 2)
        k = np.clip(1 - d * 1.6, 0, 1)[..., None]
        self.bg = BG_TOP + (BG_MID - BG_TOP) * k
        self._text_cache = {}
        self.counter_col = tuple(int(c) for c in theme.counter())
        rng = np.random.default_rng(3)
        tile = rng.uniform(-DITHER, DITHER, (256, 256, 3)).astype(np.float32)
        self.dither = np.tile(tile, (h // 256 + 1, w // 256 + 1, 1))[:h, :w]

    # ---------- helpers ----------
    def _col(self, rgb, alpha=1.0):
        r, g, b = rgb
        return (int(min(255, r * 255 * alpha)), int(min(255, g * 255 * alpha)), int(min(255, b * 255 * alpha)))

    def _segments_to_trail(self, segs, cols, alpha):
        if len(segs) == 0:
            return
        segs = np.asarray(segs)
        x0 = int(max(0, np.floor(min(segs[:, 0].min(), segs[:, 2].min())) - 3))
        x1 = int(min(self.w, np.ceil(max(segs[:, 0].max(), segs[:, 2].max())) + 4))
        y0 = int(max(0, np.floor(min(segs[:, 1].min(), segs[:, 3].min())) - 3))
        y1 = int(min(self.h, np.ceil(max(segs[:, 1].max(), segs[:, 3].max())) + 4))
        if x1 <= x0 or y1 <= y0:
            return
        layer = self.layer[y0:y1, x0:x1]
        layer[:] = 0
        pts = np.round((segs - np.array([x0, y0, x0, y0])) * 16).astype(np.int64)   # 4 bits subpixel
        cols8 = np.clip(np.asarray(cols) * 255, 0, 255).astype(int)
        lw = max(1, int(round(LINE_W * self.u)))
        for (a, b, c, d), col in zip(pts, cols8):
            cv2.line(layer, (int(a), int(b)), (int(c), int(d)), (int(col[0]), int(col[1]), int(col[2])),
                     lw, cv2.LINE_AA, 4)
        self.trail[y0:y1, x0:x1] += layer.astype(np.float32) * (alpha / 255.0)

    def _points_to_trail(self, pts, cols, alpha):
        """Splat many dots at once (bilinear, so they stay smooth). Vectorised: no Python loop."""
        if len(pts) == 0:
            return
        pts = np.asarray(pts, np.float32)
        cols = np.asarray(cols, np.float32) * np.float32(alpha)
        x0 = np.floor(pts[:, 0]).astype(np.int64)
        y0 = np.floor(pts[:, 1]).astype(np.int64)
        fx = (pts[:, 0] - x0)[:, None]
        fy = (pts[:, 1] - y0)[:, None]
        flat = self.trail.reshape(-1, 3)
        idx, val = [], []
        for dx, dy, wgt in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)),
                            (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            x, y = x0 + dx, y0 + dy
            ok = (x >= 0) & (x < self.w) & (y >= 0) & (y < self.h)
            idx.append(y[ok] * self.w + x[ok])
            val.append(cols[ok] * wgt[ok])
        idx, val = np.concatenate(idx), np.concatenate(val)
        if len(idx) == 0:
            return
        # sum dots that land on the same pixel (sort + bincount: many times faster than np.add.at)
        pix, inv = np.unique(idx, return_inverse=True)
        for c in range(3):
            flat[pix, c] += np.bincount(inv, weights=val[:, c], minlength=len(pix)).astype(np.float32)

    def _text(self, text, size, color):
        key = (text, size, color)
        if key not in self._text_cache:
            font = _font(size)
            box = font.getbbox(text)
            tw, th = box[2] - box[0] + 24, box[3] - box[1] + 24
            img = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            draw.text((12 - box[0] + 3, 12 - box[1] + 3), text, font=font, fill=(0, 0, 0, 170))
            draw.text((12 - box[0], 12 - box[1]), text, font=font, fill=color + (255,))
            self._text_cache[key] = np.asarray(img).astype(np.float32) / 255.0
            if len(self._text_cache) > 400:
                self._text_cache.pop(next(iter(self._text_cache)))
        return self._text_cache[key]

    def _put_text(self, frame, text, size, color, cy, cx=None):
        if not text:
            return
        size = int(size * self.u)
        img = self._text(text, size, color)
        while img.shape[1] > self.w * 0.94 and size > 12:          # shrink long lines to fit
            size = int(size * 0.92)
            img = self._text(text, size, color)
        th, tw = img.shape[:2]
        x = int((self.w - tw) / 2) if cx is None else int(cx - tw / 2)
        y = int(cy - th / 2)
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + tw), min(self.h, y + th)
        if x1 <= x0 or y1 <= y0:
            return
        part = img[y0 - y:y1 - y, x0 - x:x1 - x]
        a = part[..., 3:4]
        frame[y0:y1, x0:x1] = frame[y0:y1, x0:x1] * (1 - a) + part[..., :3] * a

    # ---------- one frame ----------
    def draw(self, spec):
        self.trail *= np.float32(spec.trail_dim) * self.decay
        self._segments_to_trail(spec.segments, spec.seg_colors, spec.seg_alpha)
        self._points_to_trail(spec.points, spec.point_colors, spec.point_alpha)

        fx = np.zeros((self.h, self.w, 3), np.uint8)
        for wall in spec.walls:
            pts = np.round(np.asarray(wall.points) * 16).astype(np.int32).reshape(-1, 1, 2)
            cv2.polylines(fx, [pts], wall.closed, self._col(wall.color, wall.alpha),
                          max(1, int(round(wall.width))), cv2.LINE_AA, 4)
        for st in spec.strokes:                     # (K,2) one line, or (M,K,2) M lines in one go
            pts = np.round(np.asarray(st.points) * 16).astype(np.int32)
            if not pts.size:
                continue
            polys = list(pts) if pts.ndim == 3 else [pts.reshape(-1, 1, 2)]
            cv2.polylines(fx, polys, False, self._col(st.color, st.alpha),
                          max(1, int(round(st.width))), cv2.LINE_AA, 4)
        if len(spec.balls):
            r = max(1, int(round(spec.ball_radius)))
            pts = np.round(np.asarray(spec.balls)).astype(int)
            cols = np.clip(np.asarray(spec.ball_colors) * 255, 0, 255).astype(int)
            ok = (pts[:, 0] > -r) & (pts[:, 0] < self.w + r) & (pts[:, 1] > -r) & (pts[:, 1] < self.h + r)
            for (x, y), c in zip(pts[ok], cols[ok]):
                cv2.circle(fx, (int(x), int(y)), r, (int(c[0]), int(c[1]), int(c[2])), -1, cv2.LINE_AA)

        # ---- HDR light: trails + walls/balls, bloom from the bright parts, coloured bursts ----
        light = self.trail * np.float32(0.9)
        light += fx.astype(np.float32) * np.float32(1 / 255)
        qw, qh = self.w // 4, self.h // 4
        small = cv2.resize(light, (qw, qh), interpolation=cv2.INTER_AREA)
        fx_small = cv2.resize(fx, (qw, qh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        src = fx_small * 1.6 + np.maximum(small - 0.55, 0) * 0.9           # what blooms
        bursts = [(*b[:4], b[4] if len(b) > 4 else (1.0, 0.92, 0.8)) for b in spec.bursts]
        for (bx, by, radius, strength, col) in bursts:
            c = tuple(float(v) * strength * 2.4 for v in col)
            cv2.circle(src, (int(bx / 4), int(by / 4)), max(1, int(radius / 4 * 0.35)), c, -1, cv2.LINE_8)
        bloom = cv2.GaussianBlur(src, (0, 0), 4 * self.u + 1) * 1.1
        eighth = cv2.resize(src, (qw // 2, qh // 2), interpolation=cv2.INTER_AREA)
        wide = cv2.GaussianBlur(eighth, (0, 0), 7 * self.u + 1)
        bloom += cv2.resize(wide, (qw, qh), interpolation=cv2.INTER_LINEAR) * 1.3
        for (bx, by, radius, strength, col) in bursts:                   # hot core, tinted
            core = np.zeros((qh, qw), np.float32)
            cv2.circle(core, (int(bx / 4), int(by / 4)), max(1, int(radius / 4 * 0.18)), strength, -1, cv2.LINE_8)
            core = cv2.GaussianBlur(core, (0, 0), radius / 4 * 0.25 + 1)
            tint = np.array([0.2 + 0.8 * v for v in col], np.float32) * 3.0
            bloom += core[..., None] * tint
        if spec.glow_cap > 0:                       # soft ceiling: thin lines keep their glow, packed
            gp = bloom.max(axis=2, keepdims=True)    # areas can never glow past glow_cap
            bloom *= np.float32(spec.glow_cap) / (np.float32(spec.glow_cap) + gp)
        light += cv2.resize(bloom, (self.w, self.h), interpolation=cv2.INTER_LINEAR)

        # ---- tone map on each pixel's brightest channel: colour ratios (hue) stay exact ----
        light *= np.float32(EXPOSURE)
        peak = light.max(axis=2)
        mapped = np.minimum(peak * (1 + peak * np.float32(1 / WHITE_POINT ** 2)) / (1 + peak), 1)
        light *= (mapped / np.maximum(peak, 1e-6))[..., None]
        hot = np.clip((peak - np.float32(CORE_FROM)) * np.float32(0.35), 0, CORE_MAX)[..., None]
        light += (1 - light) * hot                       # neon: white-hot cores, coloured halo
        frame = self.bg + light + self.dither
        np.clip(frame, 0, 1, out=frame)

        for text, lx, ly, size, col in spec.labels:
            self._put_text(frame, text, size, tuple(int(c) for c in col), ly, lx)
        self._put_text(frame, spec.question, 50, WHITE, self.h * 0.07)
        self._put_text(frame, spec.counter, 64, self.counter_col, self.h * 0.118)
        return (frame * 255).astype(np.uint8)


def render_video(scene, wav_path, out_mp4, w, h, preview_path=None):
    """Render every frame into ffmpeg together with the sound. Returns seconds taken."""
    started = time.time()
    painter = Painter(w, h, scene.fps)
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(scene.fps), "-i", "-",
           "-i", wav_path,
           "-c:v", "libx264", "-preset", "medium", "-tune", "animation", "-crf", ENCODE_CRF,
           "-pix_fmt", "yuv420p",
           "-af", f"loudnorm=I={LOUDNESS_I}:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-shortest", "-movflags", "+faststart", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = scene.n_frames
    keep = set(int(n * f) for f in (0.04, 0.17, 0.3, 0.43, 0.56, 0.69, 0.84, 0.97)) if preview_path else set()
    previews = []
    for i in range(n):
        img = painter.draw(scene.frame(i))
        if i in keep:
            previews.append(cv2.resize(img, (360, int(360 * h / w)), interpolation=cv2.INTER_AREA))
        proc.stdin.write(img.tobytes())
        if i % (scene.fps * 10) == 0:
            spent = time.time() - started
            print(f"  frame {i}/{n} ({spent:.0f}s, {spent / max(i, 1):.3f}s per frame)", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg failed while making the video")
    if previews:
        while len(previews) < 8:
            previews.append(np.zeros_like(previews[0]))
        sheet = np.vstack([np.hstack(previews[:4]), np.hstack(previews[4:8])])
        cv2.imwrite(preview_path, cv2.cvtColor(sheet, cv2.COLOR_RGB2BGR))
    return time.time() - started
