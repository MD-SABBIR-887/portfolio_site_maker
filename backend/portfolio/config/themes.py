"""Theme presets and theme -> CSS custom properties."""
import copy
from urllib.parse import quote_plus

PRESETS = {
    'minimal': {
        'colors': {'primary': '#2563eb', 'secondary': '#64748b', 'background': '#ffffff',
                   'text': '#0f172a', 'accent': '#f59e0b'},
        'font_heading': 'Inter', 'font_body': 'Inter', 'mode': 'light', 'radius': '8px',
    },
    'dark-pro': {
        'colors': {'primary': '#22d3ee', 'secondary': '#94a3b8', 'background': '#0b1120',
                   'text': '#e2e8f0', 'accent': '#a78bfa'},
        'font_heading': 'Space Grotesk', 'font_body': 'Inter', 'mode': 'dark', 'radius': '12px',
    },
    'gradient': {
        'colors': {'primary': '#7c3aed', 'secondary': '#6b7280', 'background': '#faf5ff',
                   'text': '#1e1b4b', 'accent': '#ec4899'},
        'font_heading': 'Poppins', 'font_body': 'Inter', 'mode': 'light', 'radius': '16px',
    },
    'classic-serif': {
        'colors': {'primary': '#7f1d1d', 'secondary': '#57534e', 'background': '#fdfbf7',
                   'text': '#1c1917', 'accent': '#b45309'},
        'font_heading': 'Playfair Display', 'font_body': 'Source Serif 4', 'mode': 'light',
        'radius': '2px',
    },
    'neon': {
        'colors': {'primary': '#39ff14', 'secondary': '#a3a3a3', 'background': '#0a0a0a',
                   'text': '#f5f5f5', 'accent': '#ff2bd6'},
        'font_heading': 'Rajdhani', 'font_body': 'Inter', 'mode': 'dark', 'radius': '0px',
    },
    'pastel': {
        'colors': {'primary': '#db2777', 'secondary': '#64748b', 'background': '#fdf2f8',
                   'text': '#334155', 'accent': '#2563eb'},
        'font_heading': 'Quicksand', 'font_body': 'Nunito', 'mode': 'light', 'radius': '20px',
    },
}

SERIF_FONTS = {'Playfair Display', 'Source Serif 4', 'Merriweather', 'Lora'}


def preset_theme(name):
    """The stored `theme` dict for a preset (what Portfolio.theme holds)."""
    p = PRESETS[name]
    return {
        'preset': name,
        'colors': copy.deepcopy(p['colors']),
        'font_heading': p['font_heading'],
        'font_body': p['font_body'],
        'mode': p['mode'],
    }


def _luminance(hex_color):
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def effective_colors(theme):
    """Apply `mode`: swap background/text when they don't match light/dark."""
    colors = dict(theme['colors'])
    bg_is_light = _luminance(colors['background']) > _luminance(colors['text'])
    if (theme.get('mode') == 'dark') == bg_is_light:
        colors['background'], colors['text'] = colors['text'], colors['background']
    return colors


def _font_stack(name):
    fallback = 'Georgia, serif' if name in SERIF_FONTS else 'system-ui, sans-serif'
    return f"'{name}', {fallback}"


def css_variables(theme):
    """A `:root { ... }` block. Inputs are validated by THEME_SCHEMA (hex colors,
    plain font names), so they are safe to put into CSS."""
    colors = effective_colors(theme)
    radius = PRESETS.get(theme.get('preset'), PRESETS['minimal'])['radius']
    lines = [f'  --color-{key}: {value};' for key, value in colors.items()]
    lines += [
        f"  --font-heading: {_font_stack(theme['font_heading'])};",
        f"  --font-body: {_font_stack(theme['font_body'])};",
        f'  --radius: {radius};',
        f"  color-scheme: {theme.get('mode', 'light')};",
    ]
    return ':root {\n' + '\n'.join(lines) + '\n}\n'


def google_fonts_url(theme):
    families = dict.fromkeys([theme['font_heading'], theme['font_body']])  # dedupe, keep order
    query = '&'.join(f'family={quote_plus(f)}:wght@400;600;700' for f in families)
    return f'https://fonts.googleapis.com/css2?{query}&display=swap'
