#!/usr/bin/env python3
"""Check GUI geometry and meal colors directly in unedited client captures. Requires Pillow."""

from argparse import ArgumentParser
from pathlib import Path

from PIL import Image

TEXTURES = Path(__file__).resolve().parents[1] / "mod/assets/culinaryconstruct/textures"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def pixels(folder, name, scale, size):
    path = folder / (name + ".png")
    image = Image.open(path)
    check(image.format == "PNG" and image.size == tuple(size), f"Wrong capture dimensions in {path}")
    check(not image.text, f"Unexpected text metadata in {path}")
    left = ((image.width + scale - 1) // scale - 176) // 2
    top = ((image.height + scale - 1) // scale - 161) // 2

    def get(x, y):
        pt = (scale * (left + x) + scale // 2, scale * (top + y) + scale // 2)
        return image.getpixel(pt)[:3]

    return get


def panel(get, enabled, blocked):
    sheet = Image.open(TEXTURES / "gui/culinary_station_gui.png").convert("RGBA")

    def region(dx, dy, width, height, u, v):
        for x in range(width):
            for y in range(height):
                expected = sheet.getpixel((u + x, v + y))
                if expected[3] == 255:
                    actual = get(dx + x, dy + y)
                    check(
                        actual == expected[:3],
                        f"Wrong GUI pixel at {dx + x},{dy + y}: {actual} vs {expected}",
                    )

    for x, y, width, height in [
        (2, 0, 172, 4),
        (90, 65, 84, 13),
        (7, 78, 162, 1),
        (7, 96, 162, 1),
        (7, 134, 162, 2),
        (2, 156, 172, 4),
    ]:
        region(x, y, width, height, x, y)
    region(59, 16, 110, 2, 0, 161 if enabled else 177)
    region(133, 43, 18, 18, 176 if blocked else 133, 0 if blocked else 43)
    for x in range(59, 169):
        for y in range(16, 32):
            check(get(x, y) != (255, 0, 0), "Name field contains a placeholder")


def icon(get, origin, folder, layers, counted):
    # Skip the quantity text. Sample each exposed sprite pixel, including
    # partially occluded bowl toppings. Vanilla bowl art is never needed.
    visible = {}
    for sprite, tint in layers:
        texture = Image.open(TEXTURES / "item" / folder / (sprite + ".png")).convert("RGBA")
        color = [tint >> shift & 255 for shift in (16, 8, 0)]
        for x in range(16):
            for y in range(16):
                pixel = texture.getpixel((x, y))
                if pixel[3] == 255 and not (counted and x >= 10 and y >= 8):
                    visible[x, y] = sprite, [round(k * v / 255) for k, v in zip(pixel, color)]
    for (x, y), (sprite, expected) in visible.items():
        actual = get(x + origin[0], y + origin[1])
        check(
            max(abs(a - b) for a, b in zip(actual, expected)) <= 2,
            f"Layer {sprite} at {x},{y} is {actual}, expected {expected}",
        )
    check(visible, "No visible layers")


def sandwich(get, origin, tints):
    n = len(tints)
    layers = [(f"bread{n - 1}", 0xFFFFFF)]
    first = [2, 1, 1, 0, 0][n - 1]
    layers.extend((f"layer{first + i}", c) for i, c in enumerate(tints))
    icon(get, origin, "sandwich", layers, counted=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=("station", "gallery", "specials"))
    parser.add_argument("captures", type=Path, help="the Fleet job directory containing PNGs")
    parser.add_argument("--scale", type=int, default=3, choices=(1, 2, 3, 4))
    parser.add_argument("--size", type=int, nargs=2, default=(1280, 720), metavar=("WIDTH", "HEIGHT"))
    args = parser.parse_args()
    if args.suite == "station":
        for name in ("empty", "base", "invalid"):
            get = pixels(args.captures, name, args.scale, args.size)
            panel(get, name != "empty", name != "empty")
            if name == "empty":
                # A late use packet can make the client show an empty bucket
                # even if the server kept the item. Check both sides.
                bucket = (get(x, y) for x in range(152, 168) for y in range(137, 153))
                check(sum(b > r + 30 and b > g + 10 for r, g, b in bucket) >= 10, "Lost water on reopen")
    elif args.suite == "gallery":
        get = pixels(args.captures, "club", args.scale, args.size)
        panel(get, True, False)
        sandwich(get, (152, 44), [0x3C1F12, 0xDC7900, 0xDC7900, 0xF55100, 0xA11F12])
    else:
        get = pixels(args.captures, "chowder", args.scale, args.size)
        panel(get, True, False)
        # Three dry bowls, milk stew and the potion chowder in the output.
        dishes = [
            (None, [0xFF8319]),
            (None, [0xEB0A00, 0xFA1F0F]),
            (None, [0xDC7900, 0xF55100, 0x914D29]),
            (0xFFFFFF, [0xF55100, 0xDC7900, 0xA11F12]),
            (0x33EBFF, [0x98613D, 0xDC7900, 0xA11F12, 0xF55100]),
        ]
        for j, (liquid, solids) in enumerate(dishes):
            origin = (8 + 18 * (5 + j), 115) if j < 4 else (152, 44)
            layers = [] if liquid is None else [("liquid_base", liquid), ("liquid_overflow", liquid)]
            layers.extend((f"layer{i}", color) for i, color in enumerate(solids))
            icon(get, origin, "food_bowl", layers, counted=False)
        for n in range(1, 6):
            colors = [0xEB0A00, 0x3C1F12, 0xF55100, 0xDC7900, 0xFA1F0F]
            sandwich(get, (8 + 18 * (n - 1), 115), colors[:n])
    print(f"Verified {args.suite} at GUI scale {args.scale}")


if __name__ == "__main__":
    main()
