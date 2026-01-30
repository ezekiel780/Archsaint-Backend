# kyc/admin.py

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import KYCDocument, KYCReviewHistory, KYCStatus


@admin.register(KYCDocument)
class KYCDocumentAdmin(admin.ModelAdmin):
    """Admin interface for KYC documents"""

    list_display = [
        'id',
        'business_name',
        'user_email',
        'status_badge',
        'submitted_at',
        'reviewed_by_email',
        'action_buttons'
    ]

    list_filter = [
        'status',
        'business_type',
        'submitted_at',
        'reviewed_at'
    ]

    search_fields = [
        'business_name',
        'business_registration_number',
        'user__email',
        'user__company_name',
        'contact_person_name',
        'contact_person_email'
    ]

    readonly_fields = [
        'user',
        'submitted_at',
        'reviewed_at',
        'reviewed_by',
        'updated_at',
        'document_previews'
    ]

    fieldsets = (
        ('User Information', {
            'fields': ('user', 'submitted_at', 'updated_at')
        }),
        ('Business Information', {
            'fields': (
                'business_registration_number',
                'tin_number',
                'business_name',
                'business_type',
                'business_address',
                'business_phone',
                'business_email',
                'business_website'
            )
        }),
        ('Contact Person', {
            'fields': (
                'contact_person_name',
                'contact_person_position',
                'contact_person_email',
                'contact_person_phone'
            )
        }),
        ('Documents', {
            'fields': (
                'document_previews',
                'cac_certificate',
                'valid_id',
                'utility_bill',
                'tax_clearance'
            )
        }),
        ('Review Status', {
            'fields': (
                'status',
                'reviewed_at',
                'reviewed_by',
                'rejection_reason',
                'admin_notes'
            )
        })
    )

    def user_email(self, obj):
        """Display user email with link"""
        url = reverse('admin:accounts_companyuser_change', args=[obj.user.id])
        return format_html('<a href="{}">{}</a>', url, obj.user.email)
    user_email.short_description = 'User Email'

    def reviewed_by_email(self, obj):
        """Display reviewer email"""
        if obj.reviewed_by:
            return obj.reviewed_by.email
        return '-'
    reviewed_by_email.short_description = 'Reviewed By'

    def status_badge(self, obj):
        """Display status as colored badge"""
        colors = {
            KYCStatus.PENDING: '#ffc107',
            KYCStatus.UNDER_REVIEW: '#17a2b8',
            KYCStatus.APPROVED: '#28a745',
            KYCStatus.REJECTED: '#dc3545',
            KYCStatus.RESUBMISSION_REQUIRED: '#fd7e14'
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 5px 10px; '
            'border-radius: 3px; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'

    def document_previews(self, obj):
        """Display document download links"""
        html = '<div style="line-height: 2;">'

        if obj.cac_certificate:
            html += f'<div>📄 CAC Certificate: <a href="{obj.cac_certificate.url}" target="_blank">View/Download</a></div>'
        else:
            html += '<div>📄 CAC Certificate: <span style="color: red;">Not uploaded</span></div>'

        if obj.valid_id:
            html += f'<div>🪪 Valid ID: <a href="{obj.valid_id.url}" target="_blank">View/Download</a></div>'
        else:
            html += '<div>🪪 Valid ID: <span style="color: red;">Not uploaded</span></div>'

        if obj.utility_bill:
            html += f'<div>💡 Utility Bill: <a href="{obj.utility_bill.url}" target="_blank">View/Download</a></div>'
        else:
            html += '<div>💡 Utility Bill: <span style="color: red;">Not uploaded</span></div>'

        if obj.tax_clearance:
            html += f'<div>📋 Tax Clearance: <a href="{obj.tax_clearance.url}" target="_blank">View/Download</a></div>'
        else:
            html += '<div>📋 Tax Clearance: <span style="color: gray;">Optional - Not uploaded</span></div>'

        html += '</div>'
        return mark_safe(html)
    document_previews.short_description = 'Uploaded Documents'

    def action_buttons(self, obj):
        """Quick action buttons"""
        if obj.can_be_reviewed():
            return format_html(
                '<a class="button" href="{}">Review</a>',
                reverse('admin:kyc_kycdocument_change', args=[obj.id])
            )
        return '-'
    action_buttons.short_description = 'Actions'

    def get_queryset(self, request):
        """Optimize queries"""
        qs = super().get_queryset(request)
        return qs.select_related('user', 'reviewed_by')

    # Admin actions
    actions = ['mark_under_review', 'export_to_csv']

    def mark_under_review(self, request, queryset):
        """Mark selected KYC as under review"""
        updated = queryset.filter(status=KYCStatus.PENDING).update(
            status=KYCStatus.UNDER_REVIEW
        )
        self.message_user(request, f'{updated} KYC document(s) marked as under review.')
    mark_under_review.short_description = 'Mark as Under Review'

    def export_to_csv(self, request, queryset):
        """Export selected KYC to CSV"""
        import csv
        from django.http import HttpResponse

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="kyc_documents.csv"'

        writer = csv.writer(response)
        writer.writerow([
            'ID', 'Business Name', 'Email', 'Status',
            'Registration Number', 'Submitted At'
        ])

        for kyc in queryset:
            writer.writerow([
                kyc.id,
                kyc.business_name,
                kyc.user.email,
                kyc.status,
                kyc.business_registration_number,
                kyc.submitted_at
            ])

        return response
    export_to_csv.short_description = 'Export to CSV'


@admin.register(KYCReviewHistory)
class KYCReviewHistoryAdmin(admin.ModelAdmin):
    """Admin interface for KYC review history"""

    list_display = [
        'id',
        'kyc_business_name',
        'action_badge',
        'reviewer_email',
        'created_at'
    ]

    list_filter = [
        'action',
        'created_at'
    ]

    search_fields = [
        'kyc_document__business_name',
        'reviewer__email',
        'notes',
        'reason'
    ]

    readonly_fields = [
        'kyc_document',
        'reviewer',
        'action',
        'notes',
        'reason',
        'created_at'
    ]

    fieldsets = (
        ('Review Information', {
            'fields': (
                'kyc_document',
                'reviewer',
                'action',
                'created_at'
            )
        }),
        ('Review Details', {
            'fields': (
                'notes',
                'reason'
            )
        })
    )

    def kyc_business_name(self, obj):
        """Display business name"""
        return obj.kyc_document.business_name
    kyc_business_name.short_description = 'Business Name'

    def reviewer_email(self, obj):
        """Display reviewer email"""
        if obj.reviewer:
            return obj.reviewer.email
        return '-'
    reviewer_email.short_description = 'Reviewer'

    def action_badge(self, obj):
        """Display action as colored badge"""
        colors = {
            KYCStatus.APPROVED: '#28a745',
            KYCStatus.REJECTED: '#dc3545',
            KYCStatus.RESUBMISSION_REQUIRED: '#fd7e14',
            KYCStatus.UNDER_REVIEW: '#17a2b8'
        }
        color = colors.get(obj.action, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 5px 10px; '
            'border-radius: 3px; font-weight: bold;">{}</span>',
            color,
            obj.get_action_display()
        )
    action_badge.short_description = 'Action'

    def get_queryset(self, request):
        """Optimize queries"""
        qs = super().get_queryset(request)
        return qs.select_related('kyc_document', 'reviewer')

    def has_add_permission(self, request):
        """Disable manual addition - only created via API"""
        return False

    def has_change_permission(self, request, obj=None):
        """Make read-only"""
        return False

    def has_delete_permission(self, request, obj=None):
        """Disable deletion - keep audit trail"""
        return False
    