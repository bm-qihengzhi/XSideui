import re
from dataclasses import dataclass
from typing import Dict

from .theme_types import ThemeType
from .palette import generate_palette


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

    @staticmethod
    def _token_key(name) -> str:
        key = str(name).strip().replace(".", "_")
        key = re.sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", key).lower()
        return re.sub(r"_+", "_", key)

    def color(self, name: str, default: str = None) -> str:
        """Resolve a semantic token or a seed color."""
        name = {"secondary": "text.secondary", "tertiary": "text.tertiary"}.get(
            str(name).lower(), name
        )
        key = self._token_key(name)
        for candidate, value in self.semantic.items():
            if self._token_key(candidate) == key:
                return value
        for candidate, value in self.seed.items():
            if self._token_key(candidate) == key:
                return value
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
