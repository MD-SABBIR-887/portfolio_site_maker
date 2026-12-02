/*
 * Field specs drive the generic <FieldEditor>. Types:
 *   text | textarea | url | email | bool | select | choice (pills)
 *   list (one string per line) | asset (image picker)
 *   group (object with `fields`) | repeat (array of objects with `fields`)
 */
const t = (key, label, extra = {}) => ({ key, label, type: 'text', ...extra })
const area = (key, label, extra = {}) => ({ key, label, type: 'textarea', ...extra })

const LEVELS = [
  { value: '', label: 'No level' },
  { value: 'beginner', label: 'Beginner' },
  { value: 'intermediate', label: 'Intermediate' },
  { value: 'advanced', label: 'Advanced' },
  { value: 'expert', label: 'Expert' },
]

export const SECTION_LABELS = {
  hero: 'Hero',
  skills: 'Skills',
  experience: 'Experience',
  projects: 'Projects',
  contact: 'Contact',
  custom: 'Custom',
}

export const SECTION_FIELDS = {
  hero: [
    t('name', 'Name'),
    t('headline', 'Headline', { placeholder: 'Full-stack developer' }),
    t('tagline', 'Tagline'),
    area('bio', 'Bio', { rows: 4 }),
    { key: 'avatar_asset_id', label: 'Photo', type: 'asset' },
    { key: 'cta_primary', label: 'Main button', type: 'group', fields: [t('label', 'Label'), t('href', 'Link', { placeholder: '#projects' })] },
    { key: 'cta_secondary', label: 'Second button', type: 'group', fields: [t('label', 'Label'), t('href', 'Link', { placeholder: '#contact' })] },
  ],
  skills: [
    area('summary', 'Summary', { rows: 2 }),
    {
      key: 'groups', label: 'Skill groups', type: 'repeat', itemLabel: 'group',
      fields: [
        t('category', 'Category', { placeholder: 'Frontend' }),
        {
          key: 'items', label: 'Skills', type: 'repeat', itemLabel: 'skill', compact: true,
          fields: [t('name', 'Skill'), { key: 'level', label: 'Level', type: 'select', options: LEVELS }],
        },
      ],
    },
  ],
  experience: [
    {
      key: 'items', label: 'Jobs', type: 'repeat', itemLabel: 'job',
      fields: [
        t('role', 'Role'), t('company', 'Company'),
        t('start', 'Start', { half: true, placeholder: 'Mar 2022' }), t('end', 'End', { half: true, placeholder: 'Present' }),
        t('location', 'Location'),
        { key: 'highlights', label: 'Highlights', type: 'list', hint: 'One per line' },
      ],
    },
  ],
  projects: [
    {
      key: 'items', label: 'Projects', type: 'repeat', itemLabel: 'project',
      fields: [
        t('title', 'Title'), t('summary', 'One-line summary'), area('description', 'Description', { rows: 3 }),
        { key: 'tech', label: 'Tech', type: 'list', hint: 'One per line' },
        { key: 'links', label: 'Links', type: 'group', fields: [
          { key: 'live', label: 'Live site', type: 'url', half: true },
          { key: 'repo', label: 'Source code', type: 'url', half: true },
        ] },
        { key: 'image_asset_id', label: 'Screenshot', type: 'asset' },
        { key: 'featured', label: 'Feature this project (shown wider)', type: 'bool' },
      ],
    },
  ],
  contact: [
    t('heading', 'Heading'),
    area('message', 'Message', { rows: 3 }),
    { key: 'email', label: 'Email', type: 'email' },
    t('cta_label', 'Button label', { placeholder: 'Email me' }),
    {
      key: 'socials', label: 'Social links', type: 'repeat', itemLabel: 'link', compact: true,
      fields: [t('platform', 'Platform', { placeholder: 'github' }), { key: 'url', label: 'URL', type: 'url' }],
    },
    { key: 'form_action', label: 'Form endpoint (optional)', type: 'url', hint: 'A Formspree-style URL adds a contact form.' },
  ],
  custom: [t('heading', 'Heading'), area('body', 'Text', { rows: 6, hint: 'Blank lines start new paragraphs.' })],
}

// The wizard: one step per raw_input key.
export const DETAIL_STEPS = [
  {
    key: 'basics', label: 'Basics', intro: 'Who you are and how the site should sound.',
    field: {
      key: 'basics', type: 'group', flat: true,
      fields: [
        t('name', 'Full name'),
        t('role', 'Role', { placeholder: 'Product designer' }),
        t('location', 'Location'),
        {
          key: 'tone', label: 'Tone', type: 'choice',
          options: [
            { value: 'professional', label: 'Professional' },
            { value: 'friendly', label: 'Friendly' },
            { value: 'bold', label: 'Bold' },
          ],
        },
        area('notes', 'About you', { rows: 5, hint: 'Rough notes are fine. The AI only uses facts you write here.' }),
        { key: 'avatar_asset_id', label: 'Photo', type: 'asset' },
      ],
    },
  },
  {
    key: 'skills', label: 'Skills', intro: 'Add each skill. The AI groups and tidies them.',
    field: {
      key: 'skills', type: 'repeat', itemLabel: 'skill', compact: true,
      fields: [
        t('name', 'Skill'),
        t('category', 'Category', { placeholder: 'Frontend' }),
        { key: 'level', label: 'Level', type: 'select', options: LEVELS },
      ],
    },
  },
  {
    key: 'experience', label: 'Experience', intro: 'Jobs, freelance work or volunteering. Dates are kept as you type them.',
    field: {
      key: 'experience', type: 'repeat', itemLabel: 'job',
      fields: [
        t('role', 'Role'), t('company', 'Company'),
        t('start', 'Start', { half: true }), t('end', 'End', { half: true, placeholder: 'Present' }),
        t('location', 'Location'),
        area('notes', 'What you did', { rows: 4, hint: 'Bullet points or rough notes.' }),
      ],
    },
  },
  {
    key: 'projects', label: 'Projects', intro: 'Things you built. Links and screenshots are used exactly as given.',
    field: {
      key: 'projects', type: 'repeat', itemLabel: 'project',
      fields: [
        t('name', 'Project name'),
        { key: 'tech', label: 'Tech', type: 'list', hint: 'One per line' },
        { key: 'link', label: 'Live link', type: 'url', half: true },
        { key: 'repo', label: 'Repository', type: 'url', half: true },
        area('notes', 'What it does', { rows: 3 }),
        { key: 'image_asset_id', label: 'Screenshot', type: 'asset' },
      ],
    },
  },
  {
    key: 'contact', label: 'Contact', intro: 'How people reach you.',
    field: {
      key: 'contact', type: 'group', flat: true,
      fields: [
        { key: 'email', label: 'Email', type: 'email' },
        {
          key: 'socials', label: 'Social links', type: 'repeat', itemLabel: 'link', compact: true,
          fields: [t('platform', 'Platform', { placeholder: 'linkedin' }), { key: 'url', label: 'URL', type: 'url' }],
        },
        t('cta_text', 'Call to action', { placeholder: "Let's build something together" }),
      ],
    },
  },
]

/** Drop empty strings/objects, trim text. Returns undefined for "nothing left". */
export function prune(value) {
  if (typeof value === 'string') {
    const s = value.trim()
    return s === '' ? undefined : s
  }
  if (Array.isArray(value)) {
    return value.map(prune).filter((v) => v !== undefined)
  }
  if (value && typeof value === 'object') {
    const out = {}
    for (const [k, v] of Object.entries(value)) {
      const p = prune(v)
      if (p !== undefined) out[k] = p
    }
    return Object.keys(out).length ? out : undefined
  }
  return value
}

/** Clean one raw_input key so autosave never sends half-filled rows the API would reject. */
export function cleanRawInput(key, value) {
  const v = prune(value)
  if (key === 'skills') return (v || []).filter((s) => s.name)
  if (key === 'contact') {
    const c = v || {}
    if (c.socials) c.socials = c.socials.filter((s) => s.platform && s.url)
    return c
  }
  if (key === 'basics') return v || {}
  return v || []
}

export function sectionSummary(section) {
  const c = section.content || {}
  const n = (arr, one, many) => `${arr?.length || 0} ${(arr?.length || 0) === 1 ? one : many}`
  switch (section.type) {
    case 'hero': return [c.name, c.headline].filter(Boolean).join(', ')
    case 'skills': return n(c.groups, 'group', 'groups')
    case 'experience': return n(c.items, 'job', 'jobs')
    case 'projects': return n(c.items, 'project', 'projects')
    default: return c.heading || ''
  }
}
