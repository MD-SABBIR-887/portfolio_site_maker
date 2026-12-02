from concurrent.futures import ThreadPoolExecutor

from django.db import transaction
from django.db.models import Max
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from ai import generators

from .builder import build_sections
from .exporter import build_zip
from .models import Portfolio, Section, SectionRevision
from .renderer import render_site
from .schemas import GENERATABLE_TYPES
from .serializers import (
    AssetSerializer,
    EditPromptSerializer,
    GenerateSerializer,
    PortfolioListSerializer,
    PortfolioSerializer,
    ReorderSerializer,
    SectionRevisionSerializer,
    SectionSerializer,
    SectionUpdateSerializer,
)

Source = SectionRevision.Source
AI_ACTIONS = {'generate', 'regenerate', 'edit_prompt'}
EMPTY_INPUT = {'detail': 'Fill in the form first: this portfolio has no raw_input yet.'}


class AIThrottleMixin:
    """AI actions get the 'ai' rate (settings: 30/hour per user)."""

    def get_throttles(self):
        if self.action in AI_ACTIONS:
            self.throttle_scope = 'ai'
            return [ScopedRateThrottle()]
        return super().get_throttles()


def _touch(portfolio):
    portfolio.save(update_fields=['updated_at'])


def _with_revision(section, revision):
    return {**SectionSerializer(section).data, 'revision_id': revision.id}


def _upsert_sections(portfolio, contents, source):
    """Write {type: content}: update the first section of each type, or add it at the end.

    Each write is saved as a revision, so the old text can be restored from History.
    """
    with transaction.atomic():
        existing = {}
        for section in portfolio.sections.filter(type__in=contents).order_by('order', 'id'):
            existing.setdefault(section.type, section)
        top = portfolio.sections.aggregate(m=Max('order'))['m']
        next_order = 0 if top is None else top + 1

        saved = []
        for section_type, content in contents.items():
            section = existing.get(section_type)
            if section is None:
                section = Section.objects.create(
                    portfolio=portfolio, type=section_type, order=next_order, content=content,
                )
                next_order += 1
            else:
                section.content = content
                section.save(update_fields=['content', 'updated_at'])
            section.snapshot(source)
            saved.append(section)
        _touch(portfolio)
    return saved


class PortfolioViewSet(AIThrottleMixin, viewsets.ModelViewSet):
    """portfolios/ CRUD plus generate, sections, reorder, assets, preview and export."""

    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        return Portfolio.objects.filter(owner=self.request.user).prefetch_related('sections')

    def get_serializer_class(self):
        return PortfolioListSerializer if self.action == 'list' else PortfolioSerializer

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    # -- generation ---------------------------------------------------------

    @action(detail=True, methods=['post'])
    def generate(self, request, pk=None):
        portfolio = self.get_object()
        params = GenerateSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        types = params.validated_data.get('types', GENERATABLE_TYPES)
        if not portfolio.raw_input:
            return Response(EMPTY_INPUT, status=status.HTTP_400_BAD_REQUEST)

        raw_input = portfolio.raw_input
        with ThreadPoolExecutor(max_workers=len(types)) as pool:
            contents = dict(zip(
                types, pool.map(lambda t: generators.generate_section(t, raw_input), types)
            ))

        saved = _upsert_sections(portfolio, contents, Source.GENERATE)
        return Response({'sections': SectionSerializer(saved, many=True).data})

    @action(detail=True, methods=['post'])
    def build(self, request, pk=None):
        """Same as generate, but fills sections straight from raw_input: no AI, no rate limit."""
        portfolio = self.get_object()
        params = GenerateSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        types = params.validated_data.get('types', GENERATABLE_TYPES)

        contents = build_sections(portfolio.raw_input, types)
        if not contents:
            return Response(
                {'detail': 'Your details have nothing to build yet. Fill in at least your name or role.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        saved = _upsert_sections(portfolio, contents, Source.BUILD)
        return Response({
            'sections': SectionSerializer(saved, many=True).data,
            'skipped': [t for t in types if t not in contents],
        })

    # -- sections -----------------------------------------------------------

    @action(detail=True, methods=['get', 'post'])
    def sections(self, request, pk=None):
        portfolio = self.get_object()
        if request.method == 'GET':
            return Response(SectionSerializer(portfolio.sections.all(), many=True).data)

        serializer = SectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.validated_data.get('order')
        if 'order' not in request.data:
            top = portfolio.sections.aggregate(m=Max('order'))['m']
            order = 0 if top is None else top + 1
        with transaction.atomic():
            section = serializer.save(portfolio=portfolio, order=order)
            section.snapshot(Source.MANUAL)
            _touch(portfolio)
        return Response(SectionSerializer(section).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='sections/reorder')
    def reorder(self, request, pk=None):
        portfolio = self.get_object()
        params = ReorderSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        ids = params.validated_data['order']

        sections = {s.id: s for s in portfolio.sections.all()}
        if len(ids) != len(set(ids)) or set(ids) != set(sections):
            return Response(
                {'order': ["Send every section id of this portfolio exactly once."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            for position, section_id in enumerate(ids):
                section = sections[section_id]
                if section.order != position:
                    section.order = position
                    section.save(update_fields=['order', 'updated_at'])
            _touch(portfolio)
        return Response({'sections': [{'id': sid, 'order': i} for i, sid in enumerate(ids)]})

    # -- assets -------------------------------------------------------------

    @action(detail=True, methods=['get', 'post'])
    def assets(self, request, pk=None):
        portfolio = self.get_object()
        if request.method == 'GET':
            assets = portfolio.assets.order_by('-created_at')
            return Response(AssetSerializer(assets, many=True).data)

        serializer = AssetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        asset = serializer.save(portfolio=portfolio)
        return Response(AssetSerializer(asset).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['delete'], url_path=r'assets/(?P<asset_id>\d+)')
    def delete_asset(self, request, pk=None, asset_id=None):
        portfolio = self.get_object()
        asset = get_object_or_404(portfolio.assets, pk=asset_id)
        asset.file.delete(save=False)
        asset.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    # -- preview & export ---------------------------------------------------

    @action(detail=True, methods=['get'])
    def preview(self, request, pk=None):
        portfolio = self.get_object()
        html = render_site(
            portfolio, mode='preview',
            asset_url=lambda a: request.build_absolute_uri(a.file.url),
        )
        return HttpResponse(html, content_type='text/html; charset=utf-8')

    @action(detail=True, methods=['get'])
    def export(self, request, pk=None):
        portfolio = self.get_object()
        return FileResponse(
            build_zip(portfolio),
            as_attachment=True,
            filename=f'{portfolio.slug}.zip',
            content_type='application/zip',
        )


class SectionViewSet(
    AIThrottleMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """sections/{id}/ detail, PATCH, DELETE, plus AI edits and revisions."""

    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        return Section.objects.filter(portfolio__owner=self.request.user).select_related('portfolio')

    def get_serializer_class(self):
        if self.action in ('update', 'partial_update'):
            return SectionUpdateSerializer
        return SectionSerializer

    def perform_update(self, serializer):
        old_content = serializer.instance.content
        with transaction.atomic():
            section = serializer.save()
            if 'content' in serializer.validated_data and section.content != old_content:
                section.snapshot(Source.MANUAL)
            _touch(section.portfolio)

    def perform_destroy(self, instance):
        portfolio = instance.portfolio
        instance.delete()
        _touch(portfolio)

    def _save_content(self, section, content, source, prompt=None):
        with transaction.atomic():
            section.content = content
            section.save(update_fields=['content', 'updated_at'])
            revision = section.snapshot(source, prompt=prompt)
            _touch(section.portfolio)
        return Response(_with_revision(section, revision))

    @action(detail=True, methods=['post'])
    def regenerate(self, request, pk=None):
        section = self.get_object()
        if section.type == 'custom':
            return Response(
                {'detail': "Custom sections are written by hand and can't be regenerated. "
                           "Use edit-prompt instead."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        raw_input = section.portfolio.raw_input
        if not raw_input:
            return Response(EMPTY_INPUT, status=status.HTTP_400_BAD_REQUEST)
        content = generators.generate_section(section.type, raw_input)
        return self._save_content(section, content, Source.REGENERATE)

    @action(detail=True, methods=['post'], url_path='edit-prompt')
    def edit_prompt(self, request, pk=None):
        section = self.get_object()
        params = EditPromptSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        prompt = params.validated_data['prompt']
        content = generators.edit_section(
            section.type, section.content, section.portfolio.raw_input, prompt
        )
        return self._save_content(section, content, Source.PROMPT_EDIT, prompt=prompt)

    @action(detail=True, methods=['get'])
    def revisions(self, request, pk=None):
        section = self.get_object()
        return Response(SectionRevisionSerializer(section.revisions.all(), many=True).data)

    @action(detail=True, methods=['post'], url_path=r'revert/(?P<rev_id>\d+)')
    def revert(self, request, pk=None, rev_id=None):
        section = self.get_object()
        revision = get_object_or_404(section.revisions, pk=rev_id)
        return self._save_content(section, revision.content, Source.REVERT)
