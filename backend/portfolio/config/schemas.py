"""JSON Schema for each section type's `content`.

Used twice: to validate `Section.content` (jsonschema) and, later, as the
structured-output schema sent to Gemini. So it sticks to the subset Gemini
handles well: type, properties, required, items, enum, description, maxItems.
No $ref / oneOf / patternProperties.
"""

LINK = {
    'type': 'object',
    'properties': {
        'label': {'type': 'string'},
        'href': {'type': 'string'},
    },
    'required': ['label', 'href'],
}

ASSET_ID = {
    'type': ['integer', 'null'],
    'description': 'id of an uploaded Asset, or null',
}

STRING_LIST = {'type': 'array', 'items': {'type': 'string'}}

HERO = {
    'type': 'object',
    'properties': {
        'name': {'type': 'string'},
        'headline': {'type': 'string', 'description': 'Short role line, e.g. "Full-stack developer"'},
        'tagline': {'type': 'string'},
        'bio': {'type': 'string'},
        'cta_primary': LINK,
        'cta_secondary': LINK,
        'avatar_asset_id': ASSET_ID,
    },
    'required': ['name', 'headline'],
}

SKILLS = {
    'type': 'object',
    'properties': {
        'groups': {
            'type': 'array',
            'items': {
                'type': 'object',
                'properties': {
                    'category': {'type': 'string'},
                    'items': {
                        'type': 'array',
                        'items': {
                            'type': 'object',
                            'properties': {
                                'name': {'type': 'string'},
                                'level': {
                                    'type': 'string',
                                    'enum': ['beginner', 'intermediate', 'advanced', 'expert'],
                                },
                            },
                            'required': ['name'],
                        },
                    },
                },
                'required': ['category', 'items'],
            },
        },
        'summary': {'type': 'string'},
    },
    'required': ['groups'],
}

EXPERIENCE = {
    'type': 'object',
    'properties': {
        'items': {
            'type': 'array',
            'items': {
                'type': 'object',
                'properties': {
                    'company': {'type': 'string'},
                    'role': {'type': 'string'},
                    'start': {'type': 'string', 'description': 'e.g. "2022-03" or "Mar 2022"'},
                    'end': {'type': 'string', 'description': 'empty or "Present" if current'},
                    'location': {'type': 'string'},
                    'highlights': {**STRING_LIST, 'maxItems': 6},
                },
                'required': ['company', 'role'],
            },
        },
    },
    'required': ['items'],
}

PROJECTS = {
    'type': 'object',
    'properties': {
        'items': {
            'type': 'array',
            'items': {
                'type': 'object',
                'properties': {
                    'title': {'type': 'string'},
                    'summary': {'type': 'string', 'description': 'One-line pitch'},
                    'description': {'type': 'string'},
                    'tech': STRING_LIST,
                    'links': {
                        'type': 'object',
                        'properties': {
                            'live': {'type': 'string'},
                            'repo': {'type': 'string'},
                        },
                    },
                    'image_asset_id': ASSET_ID,
                    'featured': {'type': 'boolean'},
                },
                'required': ['title'],
            },
        },
    },
    'required': ['items'],
}

CONTACT = {
    'type': 'object',
    'properties': {
        'heading': {'type': 'string'},
        'message': {'type': 'string'},
        'email': {'type': 'string'},
        'socials': {
            'type': 'array',
            'items': {
                'type': 'object',
                'properties': {
                    'platform': {'type': 'string'},
                    'url': {'type': 'string'},
                },
                'required': ['platform', 'url'],
            },
        },
        'cta_label': {'type': 'string'},
        'form_action': {'type': 'string'},
    },
    'required': ['heading'],
}

CUSTOM = {
    'type': 'object',
    'properties': {
        'heading': {'type': 'string'},
        'body': {'type': 'string'},
    },
    'required': ['heading', 'body'],
}

SCHEMAS = {
    'hero': HERO,
    'skills': SKILLS,
    'experience': EXPERIENCE,
    'projects': PROJECTS,
    'contact': CONTACT,
    'custom': CUSTOM,
}

# Section types Gemini can generate (everything except `custom`), in page order.
GENERATABLE_TYPES = ['hero', 'skills', 'experience', 'projects', 'contact']


# ---------------------------------------------------------------------------
# Portfolio.raw_input and Portfolio.theme. Never sent to Gemini as a response
# schema, so these can use the full JSON Schema vocabulary.
# ---------------------------------------------------------------------------

_STR = {'type': 'string'}
_OPT_ID = {'type': ['integer', 'null']}

RAW_INPUT_SCHEMA = {
    'type': 'object',
    'additionalProperties': False,
    'properties': {
        'basics': {
            'type': 'object',
            'properties': {
                'name': _STR, 'role': _STR, 'location': _STR, 'notes': _STR,
                'tone': {'enum': ['professional', 'friendly', 'bold']},
                'avatar_asset_id': _OPT_ID,
            },
        },
        'skills': {
            'type': 'array',
            'items': {
                'type': 'object',
                'properties': {'name': _STR, 'level': _STR, 'category': _STR},
                'required': ['name'],
            },
        },
        'experience': {
            'type': 'array',
            'items': {
                'type': 'object',
                'properties': {
                    'company': _STR, 'role': _STR, 'start': _STR, 'end': _STR,
                    'location': _STR, 'notes': _STR,
                },
            },
        },
        'projects': {
            'type': 'array',
            'items': {
                'type': 'object',
                'properties': {
                    'name': _STR, 'tech': {'type': 'array', 'items': _STR},
                    'link': _STR, 'repo': _STR, 'notes': _STR,
                    'image_asset_id': _OPT_ID,
                },
            },
        },
        'contact': {
            'type': 'object',
            'properties': {
                'email': _STR,
                'socials': {
                    'type': 'array',
                    'items': {
                        'type': 'object',
                        'properties': {'platform': _STR, 'url': _STR},
                        'required': ['platform', 'url'],
                    },
                },
                'cta_text': _STR,
            },
        },
    },
}

_HEX = {'type': 'string', 'pattern': '^#[0-9a-fA-F]{6}$'}
# Font names end up inside CSS, so only allow plain names.
_FONT = {'type': 'string', 'pattern': '^[A-Za-z0-9 ]{1,40}$'}

THEME_SCHEMA = {
    'type': 'object',
    'additionalProperties': False,
    'required': ['preset', 'colors', 'font_heading', 'font_body', 'mode'],
    'properties': {
        'preset': _STR,  # checked against themes.PRESETS separately
        'colors': {
            'type': 'object',
            'additionalProperties': False,
            'required': ['primary', 'secondary', 'background', 'text', 'accent'],
            'properties': {k: _HEX for k in ['primary', 'secondary', 'background', 'text', 'accent']},
        },
        'font_heading': _FONT,
        'font_body': _FONT,
        'mode': {'enum': ['light', 'dark']},
    },
}
