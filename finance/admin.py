from django.contrib import admin
from .models import Component

@admin.register(Component)
class ComponentAdmin(admin.ModelAdmin):
    list_display = ['name', 'department', 'amount', 'created_at']
    list_filter = ['department', 'created_at']
    search_fields = ['name', 'department__name']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Component Information', {
            'fields': ('name', 'department', 'amount')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
