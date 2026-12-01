"""Renders header.gif: a raycaster walking laps around a level that spells a name.

    pip install pillow
    python raycast.py
"""
import math
from PIL import Image, ImageDraw

LETTERS = {
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "N": ["#...#", "##..#", "#.#.#", "#.#.#", "#..##", "#...#", "#...#"],
}
NAME = "REUBEN"
COLOURS = [(226, 87, 62), (240, 166, 60), (226, 205, 120),
           (92, 168, 140), (76, 134, 178), (176, 110, 150)]
STONE, BG, CEIL, FLOOR = (92, 88, 100), (24, 22, 30), (34, 31, 43), (52, 47, 54)
GRID, RAY, YOU = (38, 35, 46), (64, 59, 72), (255, 244, 214)

MARGIN = 4                          # corridor around the letters, border included
W = len(NAME) * 6 - 1 + MARGIN * 2
H = 7 + MARGIN * 2
CELL, VIEW_H = 16, 250
WIDTH = W * CELL
FRAMES, FRAME_MS, FOV = 320, 50, math.radians(72)
COL = 2                             # pixels per ray

# 0 = empty, 1 = outer wall, 2+ = letter number
level = [[1 if x in (0, W - 1) or y in (0, H - 1) else 0 for x in range(W)] for y in range(H)]
for i, ch in enumerate(NAME):
    for y, row in enumerate(LETTERS[ch]):
        for x, c in enumerate(row):
            if c == "#":
                level[MARGIN + y][MARGIN + i * 6 + x] = i + 2


def cast(px, py, dx, dy):
    """DDA: step cell to cell until we hit something."""
    mx, my = int(px), int(py)
    ddx, ddy = abs(1 / (dx or 1e-9)), abs(1 / (dy or 1e-9))
    sx, sy = (1 if dx > 0 else -1), (1 if dy > 0 else -1)
    tx = ((mx + 1 - px) if dx > 0 else (px - mx)) * ddx
    ty = ((my + 1 - py) if dy > 0 else (py - my)) * ddy
    while True:
        if tx < ty:
            dist, side, tx, mx = tx, 0, tx + ddx, mx + sx
        else:
            dist, side, ty, my = ty, 1, ty + ddy, my + sy
        if level[my][mx]:
            return dist, side, level[my][mx]


def track(t):
    """Position along a rounded rectangle around the word; t in [0, 1)."""
    x0, y0, x1, y1, r = 2.5, 2.5, W - 2.5, H - 2.5, 1.2
    a, b, q = x1 - x0 - 2 * r, y1 - y0 - 2 * r, math.pi * r / 2
    d = (t % 1) * (2 * a + 2 * b + 4 * q)
    # start of each straight, heading, length
    for sx, sy, h, n in ((x0 + r, y1, 0, a), (x1, y1 - r, -math.pi / 2, b),
                         (x1 - r, y0, math.pi, a), (x0, y0 + r, math.pi / 2, b)):
        if d < n:
            return sx + math.cos(h) * d, sy + math.sin(h) * d
        ex, ey = sx + math.cos(h) * n, sy + math.sin(h) * n
        d -= n
        if d < q:
            k = d / r               # corners turn left (screen-space y is down)
            cx, cy = ex + math.sin(h) * r, ey - math.cos(h) * r
            return cx + math.cos(h + math.pi / 2 - k) * r, cy + math.sin(h + math.pi / 2 - k) * r
        d -= q
    return x0 + r, y1


def frame(n):
    t = n / FRAMES
    px, py = track(t)
    ax, ay = track(t + 0.035)       # look at a point further round the track
    ang = math.atan2(ay - py, ax - px) - 0.32   # and a little inward, at the letters
    dirx, diry = math.cos(ang), math.sin(ang)
    k = math.tan(FOV / 2)

    img = Image.new("RGB", (WIDTH, VIEW_H + H * CELL), BG)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, WIDTH, VIEW_H // 2), fill=CEIL)
    d.rectangle((0, VIEW_H // 2, WIDTH, VIEW_H), fill=FLOOR)

    fan = []
    for x in range(0, WIDTH, COL):
        cam = (2 * x / WIDTH - 1) * k
        rx, ry = dirx - diry * cam, diry + dirx * cam
        dist, side, hit = cast(px, py, rx, ry)
        fan.append((px + rx * dist, py + ry * dist))
        h = min(VIEW_H * 2, WIDTH / (2 * k) / max(dist, .05) * 0.62)
        base = STONE if hit == 1 else COLOURS[hit - 2]
        # quantised fog keeps the palette small and the bands visible
        shade = max(.25, 1 - int(dist * 1.5) / 1.5 * .055) * (.74 if side else 1)
        c = tuple(int(v * shade) for v in base)
        top = max(0, int(VIEW_H / 2 - h / 2))
        bot = min(VIEW_H - 1, int(VIEW_H / 2 + h / 2))
        d.rectangle((x, top, x + COL - 1, bot), fill=c)

    oy = VIEW_H
    d.rectangle((0, oy, WIDTH, oy + H * CELL), fill=BG)
    for y in range(H):
        for x in range(W):
            d.rectangle((x * CELL + 1, oy + y * CELL + 1, x * CELL + CELL - 2, oy + y * CELL + CELL - 2), fill=GRID)
    s = lambda p: (p[0] * CELL, oy + p[1] * CELL)
    d.polygon([s((px, py))] + [s(p) for p in fan], fill=RAY)
    for y in range(H):
        for x in range(W):
            v = level[y][x]
            if v:
                d.rectangle((x * CELL, oy + y * CELL, x * CELL + CELL - 1, oy + y * CELL + CELL - 1),
                            fill=STONE if v == 1 else COLOURS[v - 2])
    cx, cy = s((px, py))
    d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=YOU)
    return img


if __name__ == "__main__":
    frames = [frame(n) for n in range(FRAMES)]
    # one shared palette, sampled across the whole walk
    sheet = Image.new("RGB", (WIDTH, frames[0].height * 8))
    for i in range(8):
        sheet.paste(frames[i * FRAMES // 8], (0, i * frames[0].height))
    pal = sheet.quantize(128)
    out = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    out[0].save("header.gif", save_all=True, append_images=out[1:], duration=FRAME_MS, loop=0, optimize=False)
