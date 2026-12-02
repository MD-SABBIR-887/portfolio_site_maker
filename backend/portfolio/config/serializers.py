import copy

import jsonschema
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Asset, Portfolio, Section, SectionRevision, default_theme, validate_section_content
from .schemas import GENERATABLE_TYPES, RAW_INPUT_SCHEMA, THEME_SCHEMA
from .themes import PRESETS, preset_theme

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


def _check_schema(value, schema):
    try:
        jsonschema.validate(value, schema)
    except jsonschema.ValidationError as exc:
        where = '.'.join(str(p) for p in exc.absolute_path)
        raise serializers.ValidationError(f'{where}: {exc.message}' if where else exc.message)


# ---------------------------------------------------------------- sections

class SectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Section
        fields = ['id', 'type', 'order', 'visible', 'content', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate(self, attrs):
        section_type = attrs.get('type', getattr(self.instance, 'type', None))
        if self.instance is not None and 'type' in attrs and attrs['type'] != self.instance.type:
            raise serializers.ValidationError({'type': "A section's type can't be changed."})
        if 'content' in attrs:
            try:
                validate_section_content(section_type, attrs['content'])
            except DjangoValidationError as exc:
                raise serializers.ValidationError(exc.message_dict)
        elif self.instance is None:
            raise serializers.ValidationError({'content': 'This field is required.'})
        return attrs


class SectionUpdateSerializer(SectionSerializer):
    """PATCH sections/{id}/: only content and visible can change."""

    class Meta(SectionSerializer.Meta):
        read_only_fields = ['id', 'type', 'order', 'created_at', 'updated_at']


class SectionRevisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = SectionRevision
        fields = ['id', 'source', 'prompt', 'content', 'created_at']


class ReorderSerializer(serializers.Serializer):
    order = serializers.ListField(child=serializers.IntegerField(), allow_empty=False)


class GenerateSerializer(serializers.Serializer):
    types = serializers.ListField(
        child=serializers.ChoiceField(choices=GENERATABLE_TYPES),
        required=False,
        allow_empty=False,
    )

    def validate_types(self, value):
        # unique, in page order
        return [t for t in GENERATABLE_TYPES if t in value]


class EditPromptSerializer(serializers.Serializer):
    prompt = serializers.CharField(max_length=1000, trim_whitespace=True)


# ---------------------------------------------------------------- portfolios

class PortfolioListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Portfolio
        fields = ['id', 'title', 'slug', 'theme', 'created_at', 'updated_at']


class PortfolioSerializer(serializers.ModelSerializer):
    sections = SectionSerializer(many=True, read_only=True)

    class Meta:
        model = Portfolio
        fields = ['id', 'title', 'slug', 'raw_input', 'theme', 'sections', 'created_at', 'updated_at']
        read_only_fields = ['id', 'slug', 'sections', 'created_at', 'updated_at']

    def validate_raw_input(self, value):
        """PATCH merges by top-level key, so each wizard step can autosave on its own."""
        if not isinstance(value, dict):
            raise serializers.ValidationError('Must be an object.')
        merged = {**(self.instance.raw_input if self.instance else {}), **value}
        _check_schema(merged, RAW_INPUT_SCHEMA)
        return merged

    def validate_theme(self, value):
        """Partial theme updates are merged. Changing `preset` resets colors and
        fonts to that preset's defaults, unless they're sent in the same request."""
        if not isinstance(value, dict):
            raise serializers.ValidationError('Must be an object.')
        current = copy.deepcopy(self.instance.theme) if self.instance else default_theme()

        preset = value.get('preset')
        if preset is not None:
            if preset not in PRESETS:
                raise serializers.ValidationError(
                    f'Unknown preset "{preset}". Choose one of: {", ".join(PRESETS)}.'
                )
            if preset != current.get('preset'):
                current = preset_theme(preset)

        for key, val in value.items():
            if key == 'colors' and isinstance(val, dict):
                current['colors'] = {**current.get('colors', {}), **val}
            elif key != 'preset':
                current[key] = val
        _check_schema(current, THEME_SCHEMA)
        return current


# ---------------------------------------------------------------- assets

class AssetSerializer(serializers.ModelSerializer):
    file = serializers.ImageField(write_only=True)
    url = serializers.SerializerMethodField()

    class Meta:
        model = Asset
        fields = ['id', 'kind', 'url', 'alt_text', 'file', 'created_at']
        read_only_fields = ['id', 'url', 'created_at']

    def get_url(self, obj):
        return obj.file.url

    def validate_file(self, value):
        if value.size > MAX_UPLOAD_BYTES:
            raise serializers.ValidationError('Images must be 5 MB or smaller.')
        return value
