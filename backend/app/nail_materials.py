from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageFilter


from .design_catalog import MATERIAL_NAMES
TEXTURE_SIZE = (232, 424)


def _clouds(rng: Random, ink: tuple[int, int, int], strength: int, scale: int) -> Image.Image:
    field = Image.new("L", (scale, scale * 2))
    field.putdata([rng.randrange(strength + 1) for _ in range(scale * scale * 2)])
    cloud = Image.new("RGBA", TEXTURE_SIZE, (*ink, 0))
    cloud.putalpha(field.resize(TEXTURE_SIZE, Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(3)))
    return cloud


def _chip(rng: Random, x: float, y: float, size: float, height: float, sides: int) -> list[tuple[float, float]]:
    turn = rng.uniform(0, 2 * pi)
    points = []
    for i in range(sides):
        angle = turn + (i + rng.uniform(-.2, .2)) * 2 * pi / sides
        edge = rng.uniform(.62, 1.15)
        points.append((x + size * edge * cos(angle), y + height * edge * sin(angle)))
    return points


def _dust(draw: ImageDraw.ImageDraw, rng: Random, count: int, radius: float, colors: tuple) -> None:
    width, height = TEXTURE_SIZE
    for _ in range(count):
        x, y = rng.uniform(0, width), rng.uniform(0, height)
        r = radius * rng.uniform(.32, 1)
        draw.ellipse((x-r, y-r, x+r, y+r), fill=rng.choice(colors))


def _champagne(rng: Random) -> Image.Image:
    texture = _clouds(rng, (131, 79, 86), 77, 13)
    shimmer = Image.new("RGBA", TEXTURE_SIZE)
    draw = ImageDraw.Draw(shimmer)
    _dust(draw, rng, 3100, 2, ((111, 67, 69, 99), (243, 171, 139, 178), (255, 223, 172, 215), (255, 252, 226, 229)))
    width, height = TEXTURE_SIZE
    metals = ((235, 170, 143), (255, 219, 175), (222, 166, 188), (247, 186, 137), (254, 249, 234))
    colors = ((220, 198, 249), (203, 230, 255), (194, 248, 237), (250, 193, 232), (255, 244, 178), (255, 255, 250))
    for count, low, high in ((580, 1.5, 4.3), (145, 3.5, 8.5), (28, 6.0, 13.0)):
        for _ in range(count):
            x, y = rng.uniform(0, width), rng.uniform(0, height)
            r = rng.uniform(low, high)
            points = _chip(rng, x, y, r, r * rng.uniform(.58, 1.25), rng.randint(4, 7))
            draw.polygon([(a + .9, b + 1.3) for a, b in points], fill=(118, 70, 66, 150))
            color = rng.choice(colors if high >= 8 and rng.random() < .63 else metals)
            draw.polygon(points, fill=(*color, rng.randint(158, 248)))
            draw.polygon([(x, y), points[0], points[1]], fill=(255, 253, 248, rng.randint(162, 253)))
            if r > 5:
                draw.line((points[0], points[1]), fill=(255, 255, 255, 235), width=1)
    texture.alpha_composite(shimmer)
    return texture


def _fine_shimmer(rng: Random, satin: bool) -> Image.Image:
    texture = _clouds(rng, (243, 227, 242) if satin else (212, 245, 255), 48 if satin else 95, 6)
    shimmer = Image.new("RGBA", TEXTURE_SIZE)
    draw = ImageDraw.Draw(shimmer)
    if satin:
        _dust(draw, rng, 4600, 1.17, ((255, 251, 242, 127), (243, 217, 231, 110), (163, 141, 155, 77)))
    else:
        _dust(draw, rng, 3250, 1.55, ((225, 243, 252, 179), (247, 254, 255, 215), (74, 122, 152, 135)))
        _dust(draw, rng, 215, 2.25, ((255, 255, 255, 236), (226, 244, 255, 192)))
    texture.alpha_composite(shimmer)
    return texture


@lru_cache(maxsize=len(MATERIAL_NAMES))
def nail_texture(material: str) -> Image.Image:
    if material == "shell-flakes":
        asset = Path(__file__).parent / "assets" / "nail-materials" / "shell-flakes-v3.png"
        with Image.open(asset) as image:
            return image.convert("RGBA")
    if material == "champagne-flakes":
        return _champagne(Random(137))
    return _fine_shimmer(Random(421), satin=material == "pearl-satin")
