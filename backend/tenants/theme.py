"""Theme sanitization and safe CSS token generator."""

import re
from typing import Any

# Strict 3, 6, or 8 digit hex color regex (e.g. #fff, #1b4d3e, #1b4d3e80)
HEX_COLOR_REGEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")

# Allowlisted typography families (alphanumeric font names with safe generic fallbacks)
SAFE_FONTS: dict[str, str] = {
    "inter": "Inter, sans-serif",
    "playfair": "'Playfair Display', serif",
    "roboto": "Roboto, sans-serif",
    "opensans": "'Open Sans', sans-serif",
    "merriweather": "Merriweather, serif",
    "system": "system-ui, -apple-system, sans-serif",
}

DEFAULT_PRIMARY_COLOR = "#1b4d3e"
DEFAULT_ACCENT_COLOR = "#c5a059"
DEFAULT_BG_COLOR = "#fcfbf7"
DEFAULT_SURFACE_COLOR = "#ffffff"
DEFAULT_TEXT_COLOR = "#1a1a1a"
DEFAULT_BODY_FONT = "Inter, sans-serif"
DEFAULT_HEADING_FONT = "'Playfair Display', serif"

MAX_COLOR_LENGTH = 9
MAX_FONT_LENGTH = 50


def sanitize_color(raw_color: Any, default: str) -> str:
    """Validates color against strict hex pattern, length limit, and characters."""
    if not isinstance(raw_color, str):
        return default
    cleaned = raw_color.strip()
    if len(cleaned) > MAX_COLOR_LENGTH:
        return default
    if not HEX_COLOR_REGEX.match(cleaned):
        return default
    return cleaned.lower()


def sanitize_font_family(raw_font: Any, default: str) -> str:
    """Validates font family against safe token patterns, disallowing injection symbols."""
    if not isinstance(raw_font, str):
        return default
    cleaned = raw_font.strip()
    if len(cleaned) > MAX_FONT_LENGTH:
        return default
    # Block hostile injection characters: ;, {, }, (, ), \, /, <, >, ", @, *, !
    if re.search(r"[;{}()<>/\"\\@*!]", cleaned):
        return default
    # Check against known safe fonts or normalized safe font family
    normalized = re.sub(r"[^a-zA-Z]", "", cleaned).lower()
    for key, safe_val in SAFE_FONTS.items():
        if key in normalized:
            return safe_val
    return default
