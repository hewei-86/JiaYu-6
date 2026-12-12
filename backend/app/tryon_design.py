import re
from functools import lru_cache
from io import BytesIO
from math import cos, pi, sin
from pathlib import Path
from random import Random
from typing import Any

from PIL import Image, ImageColor, ImageDraw, ImageFont

from .jewels import CHARMS, jewel, tint_jewel
from .nail_materials import MATERIAL_NAMES, nail_texture

FINGERS = (
    ("拇指", "THUMB"), ("食指", "INDEX"), ("中指", "MIDDLE"),
    ("无名指", "RING"), ("小指", "PINKY"),
)
SHAPES = {"almond": "杏仁甲", "squoval": "方圆甲", "square": "方形甲", "coffin": "芭蕾甲"}
from .design_catalog import FINISHES
LINES = {"french": "法式边", "sweep": "侧扫弧线", "cross": "交叉线", "wave": "波浪线"}
DECORS = {"pearl": "珍珠", "gold": "金箔", "star": "星芒", "line": "细线"}
PLATE_SIZE = (116, 212)
FIXED_STYLES = {
    "ice-crystal": "冰晶银蓝镶钻",
    "rose-shell": "裸粉碎贝母",
    "champagne-sparkle": "香槟彩虹闪粉",
    "gold-starburst": "香槟金色星芒",
}


@lru_cache(maxsize=len(FIXED_STYLES))
def _fixed_style_image(style: str) -> Image.Image:
    with Image.open(Path(__file__).parent / "assets" / "fixed-nail-styles" / f"{style}.png") as image:
        return image.convert("RGBA").transpose(Image.Transpose.ROTATE_180)


def _option(value: Any, options: dict, default: str = "") -> str:
    return value if isinstance(value, str) and value in options else default


def _nails_for(snapshot: dict, hand: str) -> list[dict]:
    hands = snapshot.get("nails")
    nails = hands.get(hand) if isinstance(hands, dict) else None
    if not isinstance(nails, list) or len(nails) != len(FINGERS) or not all(isinstance(nail, dict) for nail in nails):
        raise ValueError("这件作品缺少所选手的五片甲面设计")
    return nails


def _charms_for(nail: dict) -> list[dict]:
    items = nail.get("ornaments")
    return [
        item for item in items[:12]
        if isinstance(item, dict) and _option(item.get("kind"), CHARMS)
    ] if isinstance(items, list) else []


def _percent(value: Any, default: float) -> float:
    if type(value) in (int, float) and -360 <= value <= 360:
        return max(0, min(100, value))
    return default


def _plate_mask(shape: str) -> Image.Image:
    mask = Image.new("L", PLATE_SIZE)
    draw = ImageDraw.Draw(mask)
    if shape == "almond":
        draw.polygon([
            (58, 3), (82, 24), (100, 55), (109, 94), (111, 158), (104, 191),
            (85, 206), (58, 210), (31, 206), (12, 191), (5, 158), (7, 94), (16, 55), (34, 24),
        ], fill=255)
    elif shape == "coffin":
        draw.polygon([(25, 5), (91, 5), (114, 158), (104, 194), (82, 209),
                      (34, 209), (12, 194), (2, 158)], fill=255)
    else:
        draw.rounded_rectangle((3, 3, 112, 209), radius=24 if shape == "squoval" else 9, fill=255)
    return mask


def _draw_charm(draw: ImageDraw.ImageDraw, kind: str, x: float, y: float, radius: float, angle: Any) -> None:
    angle = angle if type(angle) in (int, float) and -180 <= angle <= 180 else 0
    theta = angle * pi / 180

    def orient(points):
        return [(x + radius * (a * cos(theta) - b * sin(theta)),
                 y + radius * (a * sin(theta) + b * cos(theta))) for a, b in points]

    if kind == "bow":
        draw.polygon(orient([(-1, -.7), (0, -.25), (1, -.7), (.8, .78), (0, .25), (-.8, .78)]),
                     fill="#F6DAC1", outline="#8A6651", width=2)
        draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill="#FFFAF2")
    elif kind == "chain":
        for cx, cy in orient([(-.9, 0), (-.45, 0), (0, 0), (.45, 0), (.9, 0)]):
            r = radius * .29
            draw.ellipse((cx-r, cy-r, cx+r, cy+r), outline="#D9A84E", width=3)
    elif kind == "silver-ribbon":
        draw.line(orient([(-.9, .06), (0, -.06), (.9, .06)]), fill="#627785", width=5, joint="curve")
        draw.line(orient([(-.9, 0), (0, -.12), (.9, 0)]), fill="#ECF9FF", width=2, joint="curve")
    elif kind == "moon":
        draw.arc((x-radius, y-radius, x+radius, y+radius), 30, 295, fill="#F2CF81", width=5)
    elif kind == "flower":
        for i in range(5):
            a = i * 2 * pi / 5
            cx, cy = x + .56 * radius * cos(a), y + .56 * radius * sin(a)
            r = .44 * radius
            draw.ellipse((cx-r, cy-r, cx+r, cy+r), fill="#FFF5EB", outline="#BB8D76")
        draw.ellipse((x-3, y-3, x+3, y+3), fill="#E1AB56")
    elif kind in {"bead", "stud", "crystal"}:
        face, edge = {
            "bead": ("#F3EEE1", "#A48B6D"), "stud": ("#D6AB64", "#926032"), "crystal": ("#D1E4EB", "#7793A0"),
        }[kind]
        draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=face, outline=edge, width=2)
        if kind == "crystal":
            draw.polygon(orient([(-.65, 0), (0, -.65), (.65, 0), (0, .65)]), fill="#EFF8FA", outline=edge)
        r = radius * .38
        draw.ellipse((x-r, y-r*1.5, x+r*.5, y+r*.2), fill="#FFFFFF")
    elif kind == "butterfly":
        for direction in (-1, 1):
            points = [(a * direction, b) for a, b in [(0, 0), (.47, -.86), (1, -.63), (.93, -.17), (.68, .13), (.78, .7), (.35, .83)]]
            draw.polygon(orient(points), fill="#D2B9E7", outline="#896C99", width=2)
        draw.line(orient([(0, -.48), (0, .48)]), fill="#A67139", width=3)
    else:
        corners = {
            "drop": [(0, -1), (.7, .1), (.54, .74), (0, 1), (-.54, .74), (-.7, .1)],
            "gem": [(-.78, -.78), (.78, -.78), (.78, .78), (-.78, .78)],
            "silver": [(-1, -.13), (-.46, -.82), (.85, -.55), (1, .08), (.3, .78), (-.64, .58)],
            "gold-foil": [(-1, -.13), (-.46, -.82), (.85, -.55), (1, .08), (.3, .78), (-.64, .58)],
            "shell": [(0, -.9), (.55, -.65), (1, .2), (.55, .8), (-.55, .8), (-1, .2), (-.55, -.65)],
            "heart": [(0, -.29), (.42, -.75), (.85, -.64), (.99, -.17), (.72, .27), (0, .91),
                      (-.72, .27), (-.99, -.17), (-.85, -.64), (-.42, -.75)],
            "star": [(0, -1), (.2, -.25), (.82, 0), (.2, .25), (0, 1), (-.2, .25), (-.82, 0), (-.2, -.25)],
        }[kind]
        fill, edge = {"heart": ("#E989A4", "#A44D6E"), "gold-foil": ("#E4BD72", "#986632"),
                      "star": ("#F3D18D", "#A4743E")}.get(kind, ("#E8E1F1", "#896F87"))
        draw.polygon(orient(corners), fill=fill, outline=edge, width=2)
        draw.line(orient([(-.42, -.1), (0, -.53), (.46, -.19)]), fill="#FFFCF3", width=2)


def _paint_magnet(draw: ImageDraw.ImageDraw, raw: Any) -> None:
    data = raw if isinstance(raw, dict) else {}

    def value(key, default, limit=100):
        number = data.get(key)
        return number if type(number) in (int, float) and 0 <= number <= limit else default

    kind = int(value("kind", 0, 7))
    w, h = PLATE_SIZE
    cx, cy = w * value("x", 50) / 100, h * value("y", 50) / 100
    angle = (value("angle", 128, 360) - 180) * pi / 180
    radius = max(3, h * value("width", 32) / 200)
    power = value("strength", 94) / 100
    rng = Random(37)
    for i in range(int(44 * value("density", 55))):
        x, y = rng.randrange(w), rng.randrange(h)
        draw.point((x, y), fill=(255, 243, 237, rng.randrange(15, 108)))
        if kind == 3 and i % 65 == 0:
            draw.ellipse((x-1, y-1, x+1, y+1), fill=(243, 231, 255, 196))
    for offset in range(-int(radius), int(radius)+1):
        ratio = offset / radius
        opacity = (1 - abs(ratio)) ** (3 if kind in (0, 3) else 1.4)
        tint = (255, 242, 218)
        if kind in (1, 3, 6):
            tint = (204, 227, 255)
        if kind == 5:
            tint = (140, 255, 237) if ratio < 0 else (255, 176, 247)
        points = []
        for u in range(-w*2, w*2+1, 4):
            v = offset
            if kind in (4, 7):
                v = offset * .24 + (-1 if kind == 4 else 1) * 65 * (u/w)**2
            points.append((cx + u*cos(angle) - v*sin(angle), cy + u*sin(angle) + v*cos(angle)))
        draw.line(points, fill=(*tint, int(155 * opacity * power)))


def _paint_nail(hex_color: str, finish: str, line: str, decor: str, charms: list[dict], material: str, magnet: Any = None) -> Image.Image:
    width, height = PLATE_SIZE
    plate = Image.new("RGB", PLATE_SIZE, ImageColor.getrgb(hex_color))
    if material:
        texture = nail_texture(material).resize(PLATE_SIZE, Image.Resampling.LANCZOS)
        plate.paste(texture, (0, 0), texture)
    draw = ImageDraw.Draw(plate, "RGBA")
    for x in range(width):
        shade = 13 + round(47 * (2 * x / width - 1) ** 2)
        draw.line((x, 0, x, height), fill=(53, 25, 32, shade))
    if finish in {"gloss", "pearl", "chrome"}:
        opacity = {"gloss": 90, "pearl": 135, "chrome": 195}[finish]
        draw.rounded_rectangle((28, 24, 40, 154), radius=6, fill=(255, 247, 251, opacity))
    if finish == "cat":
        _paint_magnet(draw, magnet)
    if finish == "french" or line == "french":
        draw.ellipse((-10, -80, width+10, 58), fill=(255, 246, 232, 220))
    line_points = {
        "sweep": [(4, 156), (37, 125), (74, 105), (113, 103)],
        "cross": [(0, 137), (90, 88), (113, 110), (30, 152)],
        "wave": [(1, 130), (29, 104), (62, 119), (90, 128), (115, 102)],
    }
    if line in line_points or decor == "line":
        draw.line(line_points.get(line, line_points["sweep"]), fill=(247, 224, 176, 225), width=3, joint="curve")
    if finish == "glitter" or decor in {"gold", "star"}:
        rng = Random(12)
        for _ in range(48 if finish == "glitter" else 12):
            x, y = rng.randrange(13, width-12), rng.randrange(24, height-20)
            draw.ellipse((x, y, x+3, y+3), fill=(255, 226, 151, 210))
    if decor == "pearl":
        _draw_charm(draw, "bead", width*.48, height*.75, 8, 0)
    for item in charms:
        x = width * _percent(item.get("x"), 50) / 100
        y = height * _percent(item.get("y"), 47) / 100
        radius = width * max(12, min(54, _percent(item.get("size"), 24))) / 200
        icon = jewel(item["kind"])
        if item.get("flip") is True:
            icon = icon.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        icon = tint_jewel(icon, item.get("tone"))
        angle = item.get("angle")
        if type(angle) in (float, int) and -180 <= angle <= 180:
            icon = icon.rotate(-angle, Image.Resampling.BICUBIC)
        size = round(radius * 2)
        icon = icon.resize((size, size), Image.Resampling.LANCZOS)
        plate.paste(icon, (round(x-radius), round(y-radius)), icon)
    return plate


def render_design_reference(snapshot: dict, hand: str, shape: str) -> tuple[bytes, str]:
    nails = _nails_for(snapshot, hand)
    if not _option(shape, SHAPES):
        raise ValueError("这件作品的甲型需要重新保存")
    canvas = Image.new("RGB", (912, 328), "#F8F3EA")
    ink = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=19)
    mask = _plate_mask(shape)
    specifications = []
    for index, ((finger, label), nail) in enumerate(zip(FINGERS, nails, strict=True)):
        center = 104 + index * 176
        ink.text((center, 276), f"{index + 1} {label}", fill="#40312C", font=font, anchor="mt")
        fixed_style = _option(nail.get("fixedStyle"), FIXED_STYLES)
        if fixed_style:
            image = _fixed_style_image(fixed_style)
            canvas.paste(image, (center - image.width // 2, 44), image)
            specifications.append(f"{index + 1}号{finger} 固定款式{FIXED_STYLES[fixed_style]}，以参考图的颜色、纹理和饰品为准")
            continue

        color = nail.get("color")
        raw_hex = color.get("hex") if isinstance(color, dict) else None
        if not isinstance(raw_hex, str) or not re.fullmatch(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?", raw_hex):
            raise ValueError(f"{finger}的色号需要重新保存")
        hex_color = raw_hex.upper()
        finish = _option(nail.get("finish"), FINISHES, "gloss")
        line = _option(nail.get("line"), LINES)
        decor = _option(nail.get("decor"), DECORS)
        material = _option(nail.get("material"), MATERIAL_NAMES)
        charms = _charms_for(nail)
        canvas.paste(_paint_nail(hex_color, finish, line, decor, charms, material, nail.get("magnet")), (center - 58, 44), mask)
        ornaments = [
            f"{CHARMS[item['kind']]}（从左{_percent(item.get('x'), 50):g}%，从甲尖{_percent(item.get('y'), 47):g}%）"
            for item in charms
        ]
        details = "、".join(filter(None, [MATERIAL_NAMES.get(material), FINISHES[finish], LINES.get(line), DECORS.get(decor), *ornaments]))
        specifications.append(f"{index + 1}号{finger} {hex_color} {details}")
    with BytesIO() as buffer:
        canvas.save(buffer, format="PNG")
        data = buffer.getvalue()
    instructions = "；".join(specifications)
    return data, f"设计甲型为{SHAPES[shape]}，甲尖长度按原手照的手指比例自然延伸。{instructions}。"
