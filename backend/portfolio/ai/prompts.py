"""System instructions and user messages for each AI task."""
import json

BASE_RULES = """You write copy for a personal portfolio website.
Rules:
- Use only facts the person provided. Never invent employers, job titles, dates, numbers, awards, clients or links.
- Keep dates, names, company names and URLs exactly as given.
- Write concise, specific, plain-English copy. No buzzword filler ("passionate", "synergy", "rockstar").
- Match the requested tone: professional = polished and calm; friendly = warm and conversational; bold = confident and punchy.
- Return only JSON that matches the provided schema. Leave out optional fields you have no facts for."""

SECTION_GUIDES = {
    'hero': (
        'Write the hero section. `name` is the person\'s name. `headline` is a short role line '
        '(max ~6 words). `tagline` is one sentence on what they do and for whom. `bio` is 2-4 '
        'sentences in first person. Set `cta_primary` to {"label": "See my work", "href": "#projects"} '
        'and `cta_secondary` to {"label": "Get in touch", "href": "#contact"} unless the notes suggest '
        'better labels.'
    ),
    'skills': (
        'Write the skills section. Normalize duplicate or misspelled skills ("react, React.js" -> "React"), '
        'group them into sensible categories (keep categories the person gave), and keep a level only '
        'if one was given (beginner/intermediate/advanced/expert). `summary` is one optional sentence.'
    ),
    'experience': (
        'Write the experience section, one item per job, most recent first. Rewrite rough notes into '
        '2-5 concise `highlights` that start with action verbs. Keep start/end dates verbatim; use "Present" '
        'for a current role only if the person said so.'
    ),
    'projects': (
        'Write the projects section, one item per project. `title` is the project name as given. '
        '`summary` is a one-line pitch, `description` 2-3 sentences on what it does and how it was built. '
        '`tech` lists the technologies given. Set `featured` true for at most two of the strongest projects.'
    ),
    'contact': (
        'Write the contact section: a short inviting `heading`, a 1-2 sentence `message`, and a '
        '`cta_label` for the email button. Use the email and social links exactly as given.'
    ),
    'custom': 'Write a custom section with a `heading` and a `body` of 1-3 short paragraphs.',
}


def _tone(raw_input):
    return (raw_input.get('basics') or {}).get('tone') or 'professional'


def generate_section_prompt(section_type, raw_input):
    system = f'{BASE_RULES}\n\n{SECTION_GUIDES[section_type]}'
    user = (
        f'Tone: {_tone(raw_input)}\n\n'
        'Everything the person told us about themselves (JSON):\n'
        f'{json.dumps(raw_input, ensure_ascii=False, indent=2)}'
    )
    return system, user


def edit_section_prompt(section_type, content, raw_input, instruction):
    system = (
        f'{BASE_RULES}\n\n{SECTION_GUIDES[section_type]}\n\n'
        'You are editing an existing section. Apply the instruction, change nothing else, and return '
        'the complete updated section JSON (not just the changed fields). Keep any *_asset_id values unchanged.'
    )
    user = (
        f'Tone: {_tone(raw_input)}\n\n'
        f'Instruction: {instruction}\n\n'
        f'Current section JSON:\n{json.dumps(content, ensure_ascii=False, indent=2)}\n\n'
        f'Facts the person provided (JSON):\n{json.dumps(raw_input, ensure_ascii=False, indent=2)}'
    )
    return system, user
