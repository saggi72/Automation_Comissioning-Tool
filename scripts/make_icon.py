"""Generate the AFET application icon (assets/afet.ico) with Pillow.

Run: python scripts/make_icon.py
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 256
ACCENT = (47, 129, 247)
DARK = (15, 23, 42)
LIGHT = (226, 232, 240)


def draw_icon() -> Image.Image:
    """Draw a simple industrial gear + bolt icon."""
    image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # Rounded dark background.
    draw.rounded_rectangle((8, 8, SIZE - 8, SIZE - 8), radius=48, fill=DARK, outline=ACCENT, width=6)

    # Gear ring.
    center = SIZE // 2
    outer = 86
    inner = 58
    teeth = 8

    points = []
    for index in range(teeth * 2):
        angle = math.pi * index / teeth
        radius = outer if index % 2 == 0 else inner
        points.append((center + radius * math.cos(angle), center + radius * math.sin(angle)))
    draw.polygon(points, fill=ACCENT)

    # Center hole.
    draw.ellipse((center - 30, center - 30, center + 30, center + 30), fill=DARK)

    # Lightning bolt.
    bolt = [
        (center + 6, center - 44),
        (center - 18, center + 6),
        (center - 2, center + 6),
        (center - 10, center + 44),
        (center + 20, center - 10),
        (center + 2, center - 10),
    ]
    draw.polygon(bolt, fill=LIGHT)
    return image


def main() -> None:
    assets = Path(__file__).resolve().parent.parent / "assets"
    assets.mkdir(exist_ok=True)
    image = draw_icon()
    ico_path = assets / "afet.ico"
    image.save(ico_path, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    png_path = assets / "afet.png"
    image.save(png_path)
    print(f"Created {ico_path}")
    print(f"Created {png_path}")


if __name__ == "__main__":
    main()
