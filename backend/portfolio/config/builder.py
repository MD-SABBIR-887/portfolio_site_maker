"""Build section content straight from Portfolio.raw_input, without AI.

Every function returns content that matches the section's schema, or None when
the details have nothing for that section (so no empty section is created).
"""
import re

from .schemas import GENERATABLE_TYPES

LEVELS = {'beginner', 'intermediate', 'advanced', 'expert'}
BULLET = re.compile(r'^\s*(?:[-*•·]|\d+[.)])\s*')
MAX_HIGHLIGHTS = 6


def _text(value):
    return value.strip() if isinstance(value, str) else ''


def _lines(notes):
    """Split rough notes into clean lines, dropping bullet markers."""
    lines = (BULLET.sub('', line).strip() for line in _text(notes).splitlines())
    return [line for line in lines if line]


def build_hero(raw):
    basics = raw.get('basics') or {}
    name, role = _text(basics.get('name')), _text(basics.get('role'))
    if not (name or role):
        return None
    content = {'name': name, 'headline': role, 'avatar_asset_id': basics.get('avatar_asset_id')}
    if _text(basics.get('location')):
        content['tagline'] = f"Based in {_text(basics['location'])}"
    if _text(basics.get('notes')):
        content['bio'] = _text(basics['notes'])
    if build_projects(raw):
        content['cta_primary'] = {'label': 'See my work', 'href': '#projects'}
    if build_contact(raw):
        content['cta_secondary'] = {'label': 'Get in touch', 'href': '#contact'}
    return content


def build_skills(raw):
    groups = {}  # category -> items, in the order first seen
    for skill in raw.get('skills') or []:
        name = _text(skill.get('name'))
        if not name:
            continue
        item = {'name': name}
        level = _text(skill.get('level')).lower()
        if level in LEVELS:
            item['level'] = level
        groups.setdefault(_text(skill.get('category')) or 'Skills', []).append(item)
    if not groups:
        return None
    return {'groups': [{'category': c, 'items': items} for c, items in groups.items()]}


def build_experience(raw):
    items = []
    for job in raw.get('experience') or []:
        company, role = _text(job.get('company')), _text(job.get('role'))
        if not (company or role):
            continue
        item = {'company': company, 'role': role}
        for key in ('start', 'end', 'location'):
            if _text(job.get(key)):
                item[key] = _text(job[key])
        highlights = _lines(job.get('notes'))[:MAX_HIGHLIGHTS]
        if highlights:
            item['highlights'] = highlights
        items.append(item)
    return {'items': items} if items else None


def build_projects(raw):
    items = []
    for project in raw.get('projects') or []:
        title = _text(project.get('name'))
        if not title:
            continue
        item = {'title': title, 'image_asset_id': project.get('image_asset_id')}
        if _text(project.get('notes')):
            item['description'] = _text(project['notes'])
        tech = [_text(t) for t in project.get('tech') or [] if _text(t)]
        if tech:
            item['tech'] = tech
        links = {k: _text(project.get(src)) for k, src in (('live', 'link'), ('repo', 'repo'))}
        links = {k: v for k, v in links.items() if v}
        if links:
            item['links'] = links
        items.append(item)
    return {'items': items} if items else None


def build_contact(raw):
    contact = raw.get('contact') or {}
    email = _text(contact.get('email'))
    socials = [
        {'platform': _text(s.get('platform')), 'url': _text(s.get('url'))}
        for s in contact.get('socials') or []
        if _text(s.get('platform')) and _text(s.get('url'))
    ]
    message = _text(contact.get('cta_text'))
    if not (email or socials or message):
        return None
    content = {'heading': 'Get in touch', 'socials': socials}
    if message:
        content['message'] = message
    if email:
        content['email'] = email
        content['cta_label'] = 'Email me'
    return content


BUILDERS = {
    'hero': build_hero,
    'skills': build_skills,
    'experience': build_experience,
    'projects': build_projects,
    'contact': build_contact,
}
assert list(BUILDERS) == GENERATABLE_TYPES


def build_sections(raw_input, types):
    """{type: content} for the requested types that have something to show."""
    built = {t: BUILDERS[t](raw_input or {}) for t in types}
    return {t: c for t, c in built.items() if c is not None}
