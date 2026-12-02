// Mirrors backend config/themes.py PRESETS (colors, fonts, mode).
export const PRESETS = {
  minimal: {
    label: 'Minimal',
    colors: { primary: '#2563eb', secondary: '#64748b', background: '#ffffff', text: '#0f172a', accent: '#f59e0b' },
    font_heading: 'Inter', font_body: 'Inter', mode: 'light',
  },
  'dark-pro': {
    label: 'Dark Pro',
    colors: { primary: '#22d3ee', secondary: '#94a3b8', background: '#0b1120', text: '#e2e8f0', accent: '#a78bfa' },
    font_heading: 'Space Grotesk', font_body: 'Inter', mode: 'dark',
  },
  gradient: {
    label: 'Gradient',
    colors: { primary: '#7c3aed', secondary: '#6b7280', background: '#faf5ff', text: '#1e1b4b', accent: '#ec4899' },
    font_heading: 'Poppins', font_body: 'Inter', mode: 'light',
  },
  'classic-serif': {
    label: 'Classic Serif',
    colors: { primary: '#7f1d1d', secondary: '#57534e', background: '#fdfbf7', text: '#1c1917', accent: '#b45309' },
    font_heading: 'Playfair Display', font_body: 'Source Serif 4', mode: 'light',
  },
  neon: {
    label: 'Neon',
    colors: { primary: '#39ff14', secondary: '#a3a3a3', background: '#0a0a0a', text: '#f5f5f5', accent: '#ff2bd6' },
    font_heading: 'Rajdhani', font_body: 'Inter', mode: 'dark',
  },
  pastel: {
    label: 'Pastel',
    colors: { primary: '#db2777', secondary: '#64748b', background: '#fdf2f8', text: '#334155', accent: '#2563eb' },
    font_heading: 'Quicksand', font_body: 'Nunito', mode: 'light',
  },
}

export const COLOR_ROLES = [
  { key: 'primary', label: 'Primary', hint: 'Buttons, links, headline' },
  { key: 'accent', label: 'Accent', hint: 'Small highlights' },
  { key: 'background', label: 'Background', hint: 'Page color' },
  { key: 'text', label: 'Text', hint: 'Body copy' },
  { key: 'secondary', label: 'Secondary', hint: 'Dates, captions' },
]

// Google Fonts that pass the backend's font-name check.
export const FONTS = [
  'Inter', 'DM Sans', 'Manrope', 'Work Sans', 'IBM Plex Sans', 'Space Grotesk', 'Poppins',
  'Nunito', 'Quicksand', 'Rajdhani', 'Playfair Display', 'Source Serif 4', 'Lora',
  'Merriweather', 'Fraunces',
]

function luminance(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
  })
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

export function contrastRatio(a, b) {
  const [l1, l2] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (l1 + 0.05) / (l2 + 0.05)
}

/** Same rule as the backend: `mode` swaps background/text when they don't match. */
export function effectiveColors(theme) {
  const colors = { ...theme.colors }
  const bgIsLight = luminance(colors.background) > luminance(colors.text)
  if ((theme.mode === 'dark') === bgIsLight) {
    ;[colors.background, colors.text] = [colors.text, colors.background]
  }
  return colors
}
