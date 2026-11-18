"""Ant Design 5 风格的色板生成工具。"""

import colorsys


def _hex_to_rgb(value):
    value = str(value).strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if len(value) != 6:
        raise ValueError(f"invalid color: {value}")
    return tuple(int(value[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _rgb_to_hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(channel * 255))):02x}" for channel in rgb)


def _clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def _hue(hsv, index, light):
    hue = hsv[0] * 360.0
    rounded = round(hue)
    if 60 <= rounded <= 240:
        hue += -2 * index if light else 2 * index
    else:
        hue += 2 * index if light else -2 * index
    return (hue % 360.0) / 360.0


def _saturation(hsv, index, light):
    saturation = hsv[1]
    if hue_is_gray(hsv):
        return saturation
    if light:
        saturation -= 0.16 * index
    elif index == 4:
        saturation += 0.16
    else:
        saturation += 0.05 * index
    saturation = _clamp(saturation)
    if light and index == 5 and saturation > 0.1:
        saturation = 0.1
    if saturation < 0.06:
        saturation = 0.06
    return round(saturation, 2)


def hue_is_gray(hsv):
    return abs(hsv[0]) < 1e-9 and abs(hsv[1]) < 1e-9


def _value(hsv, index, light):
    value = hsv[2] + 0.05 * index if light else hsv[2] - 0.15 * index
    return round(_clamp(value), 2)


def _mix(background, color, amount):
    bg = _hex_to_rgb(background)
    fg = _hex_to_rgb(color)
    ratio = amount / 100.0
    return _rgb_to_hex(bg[i] * (1.0 - ratio) + fg[i] * ratio for i in range(3))


def _neutral_palette(seed, dark, background):
    """Generate a neutral ramp without the hue drift of the chromatic path."""
    if dark:
        lower = [_mix(background, seed, amount) for amount in (6, 12, 20, 30, 45)]
        upper = [_mix(seed, "#ffffff", amount) for amount in (10, 20, 30, 40)]
    else:
        lower = [_mix("#ffffff", seed, amount) for amount in (10, 20, 30, 40, 50)]
        upper = [_mix(seed, "#000000", amount) for amount in (10, 20, 30, 40)]
    return lower + [seed] + upper


def generate_palette(seed, dark=False, background="#141414"):
    """从 seed 生成 10 级色板，遵循 Ant Design Colors 的生成思路。"""
    seed = str(seed)
    seed_hex = seed if seed.startswith("#") else "#" + seed
    hsv = colorsys.rgb_to_hsv(*_hex_to_rgb(seed))
    if hsv[1] < 0.08:
        return _neutral_palette(seed_hex, dark=dark, background=background)
    patterns = []
    for index in range(5, 0, -1):
        patterns.append(_rgb_to_hex(colorsys.hsv_to_rgb(
            _hue(hsv, index, True),
            _saturation(hsv, index, True),
            _value(hsv, index, True),
        )))
    patterns.append(seed if seed.startswith("#") else "#" + seed)
    for index in range(1, 5):
        patterns.append(_rgb_to_hex(colorsys.hsv_to_rgb(
            _hue(hsv, index, False),
            _saturation(hsv, index, False),
            _value(hsv, index, False),
        )))

    if not dark:
        return patterns

    dark_map = (
        (7, 15), (6, 25), (5, 30), (5, 45), (5, 65),
        (5, 85), (4, 90), (3, 95), (2, 97), (1, 98),
    )
    return [_mix(background, patterns[index], amount) for index, amount in dark_map]


def build_palettes(seed_map, dark=False, background="#141414"):
    return {
        key: generate_palette(value, dark=dark, background=background)
        for key, value in seed_map.items()
    }


__all__ = ["generate_palette", "build_palettes"]
