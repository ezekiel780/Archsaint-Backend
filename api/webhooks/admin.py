from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import WebhookEvent, WebhookConfiguration


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    """Admin interface for WebhookEvent model"""

    # Display configuration
    list_display = [
        'id',
        'company_name',
        'event_type',
        'platform_badge',
        'status_badge',
        'processing_attempts',
        'received_at',
        'processed_at',
        'is_recent'
    ]

    list_filter = [
        'status',
        'platform',
        'event_type',
        'received_at',
        'processed_at',
        'company'
    ]

    search_fields = [
        'id',
        'event_type',
        'platform',
        'company__company_name',
        'company__email',
        'error_message'
    ]

    # Field organization
    fieldsets = (
        ('Event Information', {
            'fields': (
                'id',
                'company',
                'event_type',
                'platform',
                'received_at'
            )
        }),
        ('Processing Status', {
            'fields': (
                'status',
                'processing_attempts',
                'last_attempt_at',
                'error_message',
                'processed_at'
            )
        }),
        ('Request Data', {
            'fields': (
                'headers',
                'payload',
                'signature'
            ),
            'classes': ('collapse',)
        }),
        ('Processing Results', {
            'fields': (
                'processed_data',
                'created_objects'
            ),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': (
                'ip_address',
                'user_agent'
            ),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': (
                'created_at',
                'updated_at'
            ),
            'classes': ('collapse',)
        })
    )

    # Read-only fields
    readonly_fields = [
        'id',
        'created_at',
        'updated_at',
        'received_at',
        'processed_at',
        'last_attempt_at',
        'processing_attempts'
    ]

    # Ordering
    ordering = ['-received_at']

    # Actions
    actions = [
        'mark_as_processed',
        'retry_failed_events',
        'export_selected_events'
    ]

    # Custom methods for display
    def company_name(self, obj):
        """Display company name with link"""
        url = reverse('admin:accounts_companyuser_change', args=[obj.company.id])
        return format_html('<a href="{}">{}</a>', url, obj.company.company_name or obj.company.email)
    company_name.short_description = 'Company'
    company_name.admin_order_field = 'company__company_name'

    def platform_badge(self, obj):
        """Display platform as colored badge"""
        colors = {
            'shopify': '#96bf48',
            'woocommerce': '#96588a',
            'magento': '#f26322',
            'bigcommerce': '#343d47',
            'stripe': '#635bff',
            'paypal': '#0070ba'
        }
        color = colors.get(obj.platform.lower(), '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; '
            'border-radius: 3px; font-size: 12px; font-weight: bold;">{}</span>',
            color,
            obj.platform.title()
        )
    platform_badge.short_description = 'Platform'

    def status_badge(self, obj):
        """Display status as colored badge"""
        colors = {
            WebhookEvent.EventStatus.RECEIVED: '#ffc107',
            WebhookEvent.EventStatus.PROCESSED: '#28a745',
            WebhookEvent.EventStatus.FAILED: '#dc3545',
            WebhookEvent.EventStatus.RETRIED: '#17a2b8'
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; '
            'border-radius: 3px; font-size: 12px; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'

    def is_recent(self, obj):
        """Display if the webhook is recent (last 24 hours)"""
        if obj.received_at and (timezone.now() - obj.received_at).days < 1:
            return format_html('<span style="color: green;">✓ Recent</span>')
        return format_html('<span style="color: gray;">-</span>')
    is_recent.short_description = 'Recent'
    is_recent.boolean = True

    # Custom queryset optimization
    def get_queryset(self, request):
        """Optimize queries by selecting related company"""
        return super().get_queryset(request).select_related('company')

    # Custom actions
    def mark_as_processed(self, request, queryset):
        """Mark selected events as processed"""
        updated = 0
        for event in queryset.filter(status__in=[
            WebhookEvent.EventStatus.RECEIVED,
            WebhookEvent.EventStatus.FAILED,
            WebhookEvent.EventStatus.RETRIED
        ]):
            event.mark_as_processed()
            updated += 1
        self.message_user(request, f'{updated} webhook event(s) marked as processed.')
    mark_as_processed.short_description = 'Mark as Processed'

    def retry_failed_events(self, request, queryset):
        """Retry processing of failed events"""
        updated = 0
        for event in queryset.filter(status=WebhookEvent.EventStatus.FAILED):
            if event.can_retry():
                event.mark_for_retry()
                updated += 1
        self.message_user(request, f'{updated} webhook event(s) marked for retry.')
    retry_failed_events.short_description = 'Retry Failed Events'

    def export_selected_events(self, request, queryset):
        """Export selected webhook events to CSV"""
        import csv
        from django.http import HttpResponse

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="webhook_events_export.csv"'

        writer = csv.writer(response)
        writer.writerow([
            'ID', 'Company', 'Event Type', 'Platform', 'Status',
            'Received At', 'Processed At', 'Error Message'
        ])

        for event in queryset:
            writer.writerow([
                str(event.id),
                event.company.company_name or event.company.email,
                event.event_type,
                event.platform,
                event.status,
                event.received_at.strftime('%Y-%m-%d %H:%M:%S') if event.received_at else '',
                event.processed_at.strftime('%Y-%m-%d %H:%M:%S') if event.processed_at else '',
                event.error_message or ''
            ])

        return response
    export_selected_events.short_description = 'Export to CSV'


@admin.register(WebhookConfiguration)
class WebhookConfigurationAdmin(admin.ModelAdmin):
    """Admin interface for WebhookConfiguration model"""

    # Display configuration
    list_display = [
        'company_name',
        'platform_badge',
        'webhook_url',
        'is_active',
        'max_retry_attempts',
        'created_by_name',
        'created_at'
    ]

    list_filter = [
        'platform',
        'is_active',
        'company',
        'created_at'
    ]

    search_fields = [
        'company__company_name',
        'company__email',
        'platform',
        'webhook_url'
    ]

    # Field organization
    fieldsets = (
        ('Configuration', {
            'fields': (
                'company',
                'platform',
                'webhook_url',
                'secret_key'
            )
        }),
        ('Event Subscriptions', {
            'fields': (
                'subscribed_events',
                'is_active'
            )
        }),
        ('Processing Settings', {
            'fields': (
                'max_retry_attempts',
                'retry_delay_minutes'
            )
        }),
        ('Metadata', {
            'fields': (
                'created_by',
                'created_at',
                'updated_at'
            ),
            'classes': ('collapse',)
        })
    )

    # Read-only fields
    readonly_fields = [
        'created_at',
        'updated_at'
    ]

    # Ordering
    ordering = ['-created_at']

    # Custom methods for display
    def company_name(self, obj):
        """Display company name with link"""
        url = reverse('admin:accounts_companyuser_change', args=[obj.company.id])
        return format_html('<a href="{}">{}</a>', url, obj.company.company_name or obj.company.email)
    company_name.short_description = 'Company'
    company_name.admin_order_field = 'company__company_name'

    def platform_badge(self, obj):
        """Display platform as colored badge"""
        colors = {
            'shopify': '#96bf48',
            'woocommerce': '#96588a',
            'magento': '#f26322',
            'bigcommerce': '#343d47',
            'stripe': '#635bff',
            'paypal': '#0070ba'
        }
        color = colors.get(obj.platform.lower(), '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; '
            'border-radius: 3px; font-size: 12px; font-weight: bold;">{}</span>',
            color,
            obj.platform.title()
        )
    platform_badge.short_description = 'Platform'

    def created_by_name(self, obj):
        """Display creator name"""
        if obj.created_by:
            return obj.created_by.get_name()
        return '-'
    created_by_name.short_description = 'Created By'
    created_by_name.admin_order_field = 'created_by__company_name'

    # Custom queryset optimization
    def get_queryset(self, request):
        """Optimize queries by selecting related fields"""
        return super().get_queryset(request).select_related('company', 'created_by')
    