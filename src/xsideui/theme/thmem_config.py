import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict

from .theme_types import ThemeType
from .palette import generate_palette


@lru_cache(maxsize=4096)
def _normalize_token_key(name: str) -> str:
    """不依赖正则的 token 归一化：''.join 逐字符转换 + 折叠连续下划线。"""
    key = name.strip().replace(".", "_")
    out = []
    prev = ""
    for ch in key:
        if ch.isupper() and prev and (prev.islower() or prev.isdigit()):
            out.append("_")
        out.append(ch.lower())
        prev = ch
    result = "".join(out)
    while "__" in result:
        result = result.replace("__", "_")
    return result


@dataclass
class ThemeConfig:
    """Theme configuration backed by seed, palette, semantic and component tokens."""

    name: str
    display_name: str
    seed: Dict[str, str]
    theme_type: ThemeType = ThemeType.LIGHT
    fonts: Dict[str, str] = None
    spacing: Dict[str, str] = None
    height: Dict[str, str] = None
    border_radius: Dict[str, str] = None
    border_width: Dict[str, str] = None
    opacity: Dict[str, str] = None
    shadow: Dict[str, str] = None
    radio: Dict[str, Dict[str, int]] = None
    checkbox: Dict[str, Dict[str, int]] = None
    switch: Dict[str, Dict[str, int]] = None
    palette: Dict[str, list] = None
    semantic: Dict[str, str] = None
    components: Dict[str, dict] = None

    def __post_init__(self):
        if self.fonts is None:
            self.fonts = {}
        if self.spacing is None:
            self.spacing = {}
        if self.height is None:
            self.height = {}
        if self.border_radius is None:
            self.border_radius = {}
        if self.border_width is None:
            self.border_width = {}
        if self.opacity is None:
            self.opacity = {}
        if self.shadow is None:
            self.shadow = {}
        if self.radio is None:
            self.radio = {}
        if self.checkbox is None:
            self.checkbox = {}
        if self.switch is None:
            self.switch = {}
        if self.palette is None:
            self.palette = {}
        if self.semantic is None:
            self.semantic = {}
        if self.components is None:
            self.components = {}
        # 归一化查找表（懒构建；ThemeConfig 重建自动失效）
        self._semantic_norm = None
        self._seed_norm = None

    @staticmethod
    def _token_key(name) -> str:
        return _normalize_token_key(str(name))

    def _normalized(self, kind: str) -> dict:
        attr = "_semantic_norm" if kind == "semantic" else "_seed_norm"
        table = getattr(self, attr, None)
        if table is None:
            source = (self.semantic if kind == "semantic" else self.seed) or {}
            table = {}
            for candidate, value in source.items():
                table.setdefault(self._token_key(candidate), value)
            setattr(self, attr, table)
        return table

    def color(self, name: str, default: str = None) -> str:
        """Resolve a semantic token or a seed color."""
        mapped = {"secondary": "text.secondary", "tertiary": "text.tertiary"}.get(
            str(name).lower(), name
        )
        semantic = self.semantic or {}
        if mapped in semantic:
            return semantic[mapped]
        seed = self.seed or {}
        if mapped in seed:
            return seed[mapped]
        key = self._token_key(mapped)
        sem_table = self._normalized("semantic")
        if key in sem_table:
            return sem_table[key]
        seed_table = self._normalized("seed")
        if key in seed_table:
            return seed_table[key]
        return default

    def semantic_color(self, name: str, default: str = None) -> str:
        """按语义名读取颜色，兼容 dot / snake / camelCase。"""
        semantic = self.semantic or {}
        if name in semantic:
            return semantic[name]
        key = self._token_key(name)
        table = self._normalized("semantic")
        if key in table:
            return table[key]
        return default

    def seed_color(self, name: str, default: str = None) -> str:
        return self.seed.get(name, default)

    def with_primary_color(self, primary_color: str) -> 'ThemeConfig':
        """Return a theme with a new primary seed and rebuilt state palette."""
        seed = dict(self.seed)
        seed["primary"] = primary_color
        seed["link"] = primary_color

        dark = self.theme_type == ThemeType.DARK
        palette = dict(self.palette or {})
        primary_palette = generate_palette(
            primary_color,
            dark=dark,
            background="#141414",
        )
        palette["primary"] = primary_palette

        semantic = dict(self.semantic or {})
        semantic["icon.active"] = primary_color
        semantic["border.hover"] = primary_palette[5] if dark else primary_palette[4]
        semantic["border.focus"] = primary_color
        semantic["border.active"] = primary_color
        semantic["fill.selected"] = primary_palette[2] if dark else primary_palette[0]
        semantic["fill.selected_hover"] = primary_palette[3] if dark else primary_palette[1]

        return ThemeConfig(
            name=self.name,
            display_name=self.display_name,
            seed=seed,
            theme_type=self.theme_type,
            fonts=self.fonts,
            spacing=self.spacing,
            height=self.height,
            border_radius=self.border_radius,
            border_width=self.border_width,
            opacity=self.opacity,
            shadow=self.shadow,
            radio=self.radio,
            checkbox=self.checkbox,
            switch=self.switch,
            palette=palette,
            semantic=semantic,
            components=self.components,
        )
