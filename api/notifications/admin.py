from django.contrib import admin
from .models import NotificationTemplate, NotificationPreference, NotificationLog


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'event', 'notification_type', 'is_active', 'created_at']
    list_filter = ['event', 'notification_type', 'is_active', 'created_at']
    search_fields = ['name', 'event', 'subject', 'message']
    ordering = ['event', 'notification_type']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'event', 'notification_type', 'is_active')
        }),
        ('Content', {
            'fields': ('subject', 'message', 'is_html', 'variables')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = ['company', 'email_enabled', 'sms_enabled', 'sms_phone', 'created_at']
    list_filter = ['email_enabled', 'sms_enabled', 'created_at']
    search_fields = ['company__company_name', 'company__email', 'sms_phone']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('Company', {
            'fields': ('company',)
        }),
        ('Global Settings', {
            'fields': ('email_enabled', 'sms_enabled')
        }),
        ('SMS Settings', {
            'fields': ('sms_phone',)
        }),
        ('Event Preferences', {
            'fields': ('preferences',),
            'classes': ('collapse',),
            'description': 'JSON object defining preferences for each notification event'
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ['event', 'notification_type', 'recipient', 'status', 'sent_at', 'company']
    list_filter = ['event', 'notification_type', 'status', 'created_at', 'sent_at']
    search_fields = ['recipient', 'subject', 'company__company_name', 'company__email']
    readonly_fields = ['id', 'created_at', 'updated_at', 'sent_at', 'delivered_at']
    ordering = ['-created_at']

    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'company', 'order', 'template')
        }),
        ('Notification Details', {
            'fields': ('event', 'notification_type', 'recipient', 'subject')
        }),
        ('Content', {
            'fields': ('message',),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('status', 'external_id', 'error_message', 'retry_count')
        }),
        ('Context', {
            'fields': ('context_data',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('sent_at', 'delivered_at', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def has_add_permission(self, request):
        # Don't allow manual creation of notification logs
        return False

    def has_change_permission(self, request, obj=None):
        # Only allow status updates for failed notifications
        if obj and obj.status == NotificationLog.NotificationStatus.FAILED:
            return True
        return False

    def has_delete_permission(self, request, obj=None):
        # Don't allow deletion of notification logs
        return False
    