from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ['email']
    list_display = ['email', 'username', 'gender', 'is_staff', 'date_joined']
    search_fields = ['email', 'username']
    fieldsets = BaseUserAdmin.fieldsets + (('Profile', {'fields': ('gender',)}),)
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'username', 'gender', 'password1', 'password2'),
        }),
    )
