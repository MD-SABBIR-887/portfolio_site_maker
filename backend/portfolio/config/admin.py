from django.contrib import admin

from .models import Asset, Portfolio, Section, SectionRevision


class SectionInline(admin.TabularInline):
    model = Section
    fields = ['type', 'order', 'visible']
    extra = 0
    show_change_link = True


class AssetInline(admin.TabularInline):
    model = Asset
    fields = ['file', 'kind', 'alt_text']
    extra = 0


@admin.register(Portfolio)
class PortfolioAdmin(admin.ModelAdmin):
    list_display = ['title', 'owner', 'slug', 'updated_at']
    search_fields = ['title', 'slug', 'owner__email', 'owner__username']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [SectionInline, AssetInline]


class SectionRevisionInline(admin.TabularInline):
    model = SectionRevision
    fields = ['source', 'prompt', 'created_at']
    readonly_fields = fields
    extra = 0
    can_delete = False
    show_change_link = True


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ['portfolio', 'type', 'order', 'visible', 'updated_at']
    list_filter = ['type', 'visible']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [SectionRevisionInline]


@admin.register(SectionRevision)
class SectionRevisionAdmin(admin.ModelAdmin):
    list_display = ['section', 'source', 'created_at']
    list_filter = ['source']
    readonly_fields = ['created_at']


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ['portfolio', 'kind', 'file', 'created_at']
    list_filter = ['kind']
