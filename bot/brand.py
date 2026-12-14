"""Channel art for Orbisonic: the profile picture (800x800) and the banner (2560x1440).

Both are drawn from Recamán's sequence (the channel's first video): half-circle jumps on a
number line in the Ice & silver theme. The banner keeps the name and tagline inside YouTube's
safe area (1546x423 in the middle), so they show on phones, computers and TVs.

Usage: python -m bot.brand [--out-dir brand] [--drive]
"""

import argparse
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw

from .render import _font
from .sim import theme
from .sim.concepts.recaman import sequence

TAGLINE = "One rule. Endless patterns. A new Short every day."


def _background(w, h):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    t = np.clip(d / 1.2, 0, 1)[..., None]
    return np.array(theme.BG_CENTRE, np.float32) * (1 - t) + np.array(theme.BG_EDGE, np.float32) * t


def _arcs(w, h, steps, x0, x1, y, width, alpha=1.0, first_up=True, centre=False):
    """Recamán arcs on a float layer (RGB 0..1)."""
    a, _ = sequence(steps)
    scale = (x1 - x0) / max(a)
    if centre:                         # move the drawing so its box sits in the middle
        ups = [abs(a[k] - a[k - 1]) / 2 for k in range(1, len(a)) if (k % 2 == 1) == first_up]
        downs = [abs(a[k] - a[k - 1]) / 2 for k in range(1, len(a)) if (k % 2 == 1) != first_up]
        y += (max(ups) - max(downs)) * scale / 2
    layer = np.zeros((h, w, 3), np.float32)
    cols = theme.gradient(0.35 + 0.65 * np.arange(len(a)) / len(a))
    s = np.linspace(0, 1, 160)
    for k in range(1, len(a)):
        p, q = a[k - 1], a[k]
        sign = 1 if ((k % 2 == 1) == first_up) else -1
        xs = x0 + (p + (q - p) * (1 - np.cos(np.pi * s)) / 2) * scale
        ys = y - sign * abs(q - p) / 2 * np.sin(np.pi * s) * scale
        pts = np.round(np.stack([xs, ys], 1) * 16).astype(np.int32).reshape(-1, 1, 2)
        cv2.polylines(layer, [pts], False, tuple(float(c) * alpha for c in cols[k]), width, cv2.LINE_AA, 4)
    cv2.line(layer, (int(x0 - 20), int(y)), (int(x1 + 20), int(y)), (0.35, 0.55, 0.6), max(1, width // 2), cv2.LINE_AA)
    return layer


def _glow(layer, sigma):
    return cv2.GaussianBlur(layer, (0, 0), sigma) * 0.9 + cv2.GaussianBlur(layer, (0, 0), sigma * 3.5) * 0.6


def _to_image(img):
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))


def _centered_text(draw, text, size, cy, w, fill, spacing=0):
    font = _font(size)
    if spacing:
        widths = [font.getbbox(ch)[2] - font.getbbox(ch)[0] for ch in text]
        total = sum(widths) + spacing * (len(text) - 1)
        x = (w - total) / 2
        top = font.getbbox(text)[1]
        bottom = font.getbbox(text)[3]
        for ch, cw in zip(text, widths):
            draw.text((x - font.getbbox(ch)[0], cy - (top + bottom) / 2), ch, font=font, fill=fill)
            x += cw + spacing
        return total
    box = font.getbbox(text)
    draw.text(((w - (box[2] - box[0])) / 2 - box[0], cy - (box[1] + box[3]) / 2), text, font=font, fill=fill)
    return box[2] - box[0]


def logo(path, size=800):
    bg = _background(size, size)
    lines = _arcs(size, size, 17, size * 0.14, size * 0.86, size / 2, 9, centre=True)
    img = bg + lines + _glow(lines, size / 80)
    ring = np.zeros_like(img)
    cv2.circle(ring, (size // 2, size // 2), int(size * 0.47), (0.45, 0.85, 0.95), 5, cv2.LINE_AA)
    img += ring * 0.55 + _glow(ring, size / 100) * 0.3
    _to_image(img).save(path)
    return path


def banner(path, w=2560, h=1440):
    bg = _background(w, h)
    lines = _arcs(w, h, 64, 110, w - 110, h / 2, 5, alpha=0.75)
    img = bg + lines + _glow(lines, 10)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)          # soft dark plate behind the words
    plate = np.exp(-(((xx - w / 2) / 820) ** 6 + ((yy - h / 2) / 230) ** 6))[..., None]
    img = img * (1 - 0.82 * plate) + np.array(theme.BG_EDGE, np.float32) * 0.82 * plate
    pic = _to_image(img)
    draw = ImageDraw.Draw(pic)
    _centered_text(draw, "ORBISONIC", 190, h / 2 - 48, w, (255, 255, 255), spacing=26)
    _centered_text(draw, TAGLINE, 50, h / 2 + 105, w, tuple(theme.COUNTER))
    pic.save(path)
    return path


def preview(logo_path, banner_path, path):
    """One sheet for checking: the banner with YouTube's crop areas, the logo big and tiny."""
    b = Image.open(banner_path).convert("RGB")
    d = ImageDraw.Draw(b)
    for (cw, ch), col in (((2560, 423), (255, 200, 0)), ((1546, 423), (255, 80, 80))):
        d.rectangle([(2560 - cw) / 2, (1440 - ch) / 2, (2560 + cw) / 2, (1440 + ch) / 2], outline=col, width=6)
    b = b.resize((1280, 720))
    lg = Image.open(logo_path).convert("RGB")
    mask = Image.new("L", lg.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, lg.size[0], lg.size[1]], fill=255)
    round_logo = Image.new("RGB", lg.size, (20, 20, 20))
    round_logo.paste(lg, (0, 0), mask)
    sheet = Image.new("RGB", (1280 + 420, 720), (20, 20, 20))
    sheet.paste(b, (0, 0))
    sheet.paste(round_logo.resize((400, 400)), (1290, 20))
    sheet.paste(round_logo.resize((98, 98)), (1290, 460))
    sheet.paste(round_logo.resize((48, 48)), (1410, 485))
    sheet.save(path)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", default="brand")
    p.add_argument("--drive", action="store_true", help="also save both images to Drive Orbisonic/brand")
    args = p.parse_args(argv)
    os.makedirs(args.out_dir, exist_ok=True)
    theme.use("glacier")
    lp = logo(os.path.join(args.out_dir, "orbisonic_logo_800.png"))
    bp = banner(os.path.join(args.out_dir, "orbisonic_banner_2560x1440.png"))
    preview(lp, bp, os.path.join(args.out_dir, "check_preview.jpg"))
    if args.drive:
        from . import drive
        service = drive.connect()
        root = drive.setup_folders(service)
        folder = drive.find_or_create_folder(service, "brand", root["root"] if "root" in root else None)
        for f in (lp, bp):
            link = drive.upload(service, f, folder, "image/png")
            print(f"{os.path.basename(f)}: {link}")


if __name__ == "__main__":
    main()
