import jsonschema
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.text import slugify

from .schemas import SCHEMAS
from .themes import preset_theme


def default_theme():
    return preset_theme('minimal')


class Portfolio(models.Model):
    """One portfolio site. A user can have many."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='portfolios'
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    raw_input = models.JSONField(default=dict, blank=True)  # everything from the wizard
    theme = models.JSONField(default=default_theme)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._unique_slug()
        super().save(*args, **kwargs)

    def _unique_slug(self):
        base = slugify(self.title)[:200] or 'portfolio'
        slug, n = base, 2
        while Portfolio.objects.filter(slug=slug).exclude(pk=self.pk).exists():
            slug = f'{base}-{n}'
            n += 1
        return slug


class Section(models.Model):
    """One block of the site. Content is structured JSON, never raw HTML."""

    SECTION_TYPE_CHOICES = (
        ('hero', 'Hero'),
        ('skills', 'Skills'),
        ('experience', 'Experience'),
        ('projects', 'Projects'),
        ('contact', 'Contact'),
        ('custom', 'Custom'),
    )

    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='sections')
    type = models.CharField(max_length=20, choices=SECTION_TYPE_CHOICES)
    order = models.PositiveIntegerField(default=0)
    visible = models.BooleanField(default=True)
    content = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order']
        indexes = [models.Index(fields=['portfolio', 'order'])]

    def __str__(self):
        return f'{self.portfolio} · {self.get_type_display()}'

    def clean(self):
        super().clean()
        validate_section_content(self.type, self.content)

    def snapshot(self, source, prompt=None):
        """Save the current content as a SectionRevision."""
        return self.revisions.create(content=self.content, source=source, prompt=prompt)


def validate_section_content(section_type, content):
    """Raise ValidationError if `content` doesn't match the schema for `section_type`."""
    schema = SCHEMAS.get(section_type)
    if schema is None:
        raise ValidationError({'type': f'Unknown section type "{section_type}".'})
    try:
        jsonschema.validate(content, schema)
    except jsonschema.ValidationError as exc:
        where = '.'.join(str(p) for p in exc.absolute_path) or 'content'
        raise ValidationError({'content': f'{where}: {exc.message}'})


class SectionRevision(models.Model):
    """Snapshot of a section's content each time it changes (history + undo)."""

    class Source(models.TextChoices):
        GENERATE = 'generate', 'Generate'
        REGENERATE = 'regenerate', 'Regenerate'
        PROMPT_EDIT = 'prompt_edit', 'Prompt edit'
        MANUAL = 'manual', 'Manual'
        REVERT = 'revert', 'Revert'
        BUILD = 'build', 'Built from details'

    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name='revisions')
    content = models.JSONField()
    prompt = models.TextField(null=True, blank=True)  # null for manual edits
    source = models.CharField(max_length=20, choices=Source.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.section} · {self.get_source_display()} · {self.created_at:%Y-%m-%d %H:%M}'


class Asset(models.Model):
    """An uploaded image (avatar or project screenshot)."""

    class Kind(models.TextChoices):
        AVATAR = 'avatar', 'Avatar'
        PROJECT = 'project', 'Project'
        OTHER = 'other', 'Other'

    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='assets')
    file = models.ImageField(upload_to='assets/%Y/%m/')
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.OTHER)
    alt_text = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.get_kind_display()} · {self.file.name}'
