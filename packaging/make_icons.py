"""Generate Moonjor icons: extension PNGs, Windows .ico, favicon. Requires Pillow."""
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
A1, A2 = (139, 92, 246), (236, 72, 153)


def icon(size: int) -> Image.Image:
    s = size * 4  # supersample
    grad = Image.new("RGB", (s, s))
    px = grad.load()
    for y in range(s):
        for x in range(s):
            t = (x + y) / (2 * s)
            px[x, y] = tuple(int(A1[i] + (A2[i] - A1[i]) * t) for i in range(3))
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, s - 1, s - 1), radius=int(s * 0.27), fill=255)
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    out.paste(grad, (0, 0), mask)
    # crescent moon = white disc minus an offset disc
    r = s * 0.27
    cx, cy = s * 0.5, s * 0.5
    moon = Image.new("L", (s, s), 0)
    ImageDraw.Draw(moon).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    cut = Image.new("L", (s, s), 0)
    off_x, off_y = r * 0.55, -r * 0.38
    ImageDraw.Draw(cut).ellipse((cx - r + off_x, cy - r + off_y, cx + r + off_x, cy + r + off_y), fill=255)
    moon = ImageChops.subtract(moon, cut)
    glow = moon.filter(ImageFilter.GaussianBlur(s * 0.03))
    out.paste((255, 255, 255, 90), (0, 0), glow.point(lambda v: v // 2))
    out.paste((255, 255, 255, 255), (0, 0), moon)
    return out.resize((size, size), Image.LANCZOS)


def main():
    for n in (16, 32, 48, 128):
        icon(n).save(ROOT / "extension" / "icons" / f"icon{n}.png")
    big = icon(256)
    big.save(ROOT / "packaging" / "moonjor.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    icon(64).save(ROOT / "moonjor" / "static" / "icon.png")
    big.save(ROOT / "packaging" / "moonjor.png")
    print("icons written")


if __name__ == "__main__":
    main()
