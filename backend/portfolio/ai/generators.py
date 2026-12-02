"""High-level AI tasks. Each returns section content that already matches its schema."""
import jsonschema

from config.schemas import SCHEMAS

from . import prompts
from .client import AIBadResponse, generate_json


def _validated(system, user, schema, temperature):
    """Call Gemini; if the JSON fails the schema, retry once with the error fed back."""
    data = generate_json(system, user, schema, temperature)
    try:
        jsonschema.validate(data, schema)
        return data
    except jsonschema.ValidationError as exc:
        where = '.'.join(str(p) for p in exc.absolute_path) or 'root'
        retry_user = (
            f'{user}\n\nYour previous answer did not match the schema ({where}: {exc.message}). '
            'Return corrected JSON that matches the schema exactly.'
        )

    data = generate_json(system, retry_user, schema, temperature)
    try:
        jsonschema.validate(data, schema)
    except jsonschema.ValidationError:
        raise AIBadResponse(
            "The AI's answer didn't match the section format, even after a retry. Try again."
        )
    return data


def _apply_facts(section_type, content, raw_input):
    """Overwrite fields that must come from the user, never from the model."""
    basics = raw_input.get('basics') or {}
    contact = raw_input.get('contact') or {}

    if section_type == 'hero':
        if basics.get('name'):
            content['name'] = basics['name']
        content['avatar_asset_id'] = basics.get('avatar_asset_id')

    elif section_type == 'contact':
        content['email'] = contact.get('email', '')
        content['socials'] = [
            {'platform': s['platform'], 'url': s['url']} for s in contact.get('socials') or []
        ]

    elif section_type == 'projects':
        by_name = {
            (p.get('name') or '').strip().lower(): p for p in raw_input.get('projects') or []
        }
        for item in content.get('items', []):
            source = by_name.get(item.get('title', '').strip().lower())
            if source is None:
                continue
            item['links'] = {k: v for k, v in
                             {'live': source.get('link'), 'repo': source.get('repo')}.items() if v}
            item['image_asset_id'] = source.get('image_asset_id')
    return content


def generate_section(section_type, raw_input):
    system, user = prompts.generate_section_prompt(section_type, raw_input)
    content = _validated(system, user, SCHEMAS[section_type], temperature=0.7)
    return _apply_facts(section_type, content, raw_input)


def edit_section(section_type, content, raw_input, instruction):
    system, user = prompts.edit_section_prompt(section_type, content, raw_input, instruction)
    return _validated(system, user, SCHEMAS[section_type], temperature=0.4)
