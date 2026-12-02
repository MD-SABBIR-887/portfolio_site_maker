"""Section JSON + theme -> HTML / CSS. Shared by preview and export, so they always match."""
import copy
from collections import Counter

from django.template.loader import render_to_string

from .themes import css_variables, google_fonts_url

SAFE_SCHEMES = ('http://', 'https://', 'mailto:', '#', '/')

NAV_LABELS = {
    'skills': 'Skills', 'experience': 'Experience', 'projects': 'Projects', 'contact': 'Contact',
}


def site_css(theme):
    return css_variables(theme) + render_to_string('site/styles.css')


def safe_href(url):
    """Drop javascript:, data: and other schemes from links in AI/user content."""
    url = (url or '').strip()
    return url if url.lower().startswith(SAFE_SCHEMES) else ''


def _prepare(section_type, content, image_for):
    c = copy.deepcopy(content)
    if section_type == 'hero':
        c['avatar_url'], c['avatar_alt'] = image_for(c.get('avatar_asset_id'))
        for key in ('cta_primary', 'cta_secondary'):
            if isinstance(c.get(key), dict):
                c[key]['href'] = safe_href(c[key].get('href'))
    elif section_type == 'projects':
        for item in c.get('items', []):
            item['image_url'], item['image_alt'] = image_for(item.get('image_asset_id'))
            links = item.get('links') or {}
            item['links'] = {k: safe_href(v) for k, v in links.items() if safe_href(v)}
    elif section_type == 'contact':
        c['socials'] = [
            {**s, 'url': safe_href(s.get('url'))} for s in c.get('socials', []) if safe_href(s.get('url'))
        ]
        c['form_action'] = safe_href(c.get('form_action'))
    return c


def render_site(portfolio, mode='preview', asset_url=None):
    """Render the whole site.

    mode='preview' inlines the CSS (for an iframe srcdoc); mode='export' links styles.css.
    asset_url(asset) -> URL string for an image (absolute for preview, relative for export).
    """
    assets = {a.id: a for a in portfolio.assets.all()}

    def image_for(asset_id):
        asset = assets.get(asset_id)
        if asset is None or asset_url is None:
            return '', ''
        return asset_url(asset), asset.alt_text

    visible = list(portfolio.sections.filter(visible=True).order_by('order', 'id'))
    type_counts = Counter(s.type for s in visible)
    sections, nav = [], []
    for s in visible:
        anchor = s.type if type_counts[s.type] == 1 else f'{s.type}-{s.id}'
        sections.append({
            'id': s.id,
            'anchor': anchor,
            'template': f'site/sections/{s.type}.html',
            'content': _prepare(s.type, s.content, image_for),
        })
        if s.type != 'hero':
            label = NAV_LABELS.get(s.type) or s.content.get('heading') or s.get_type_display()
            nav.append({'anchor': anchor, 'label': label})

    hero = next((s['content'] for s in sections if s['template'].endswith('hero.html')), {})
    brand = hero.get('name') or portfolio.title

    return render_to_string('site/base.html', {
        'preview': mode == 'preview',
        'css': site_css(portfolio.theme) if mode == 'preview' else '',
        'fonts_url': google_fonts_url(portfolio.theme),
        'meta_title': portfolio.title,
        'meta_description': hero.get('tagline') or hero.get('headline') or '',
        'brand': brand,
        'nav': nav,
        'sections': sections,
    })
