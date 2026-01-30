from django.db import models
from django.utils import timezone
from accounts.models import CompanyUser, UserType


class KYCStatus(models.TextChoices):
    """KYC application status"""
    PENDING = 'PENDING', 'Pending Review'
    UNDER_REVIEW = 'UNDER_REVIEW', 'Under Review'
    APPROVED = 'APPROVED', 'Approved'
    REJECTED = 'REJECTED', 'Rejected'
    RESUBMISSION_REQUIRED = 'RESUBMISSION_REQUIRED', 'Resubmission Required'


class KYCDocument(models.Model):
    """
    KYC documents submitted by e-commerce companies.
    Each company can only have one active KYC submission.
    """
    user = models.OneToOneField(
        CompanyUser,
        on_delete=models.CASCADE,
        related_name='kyc_document'
    )

    # Business Information
    business_name = models.CharField(
        max_length=255,
        default="",
        blank=True,
        help_text="Legal business name"
    )
    business_registration_number = models.CharField(
        max_length=100,
        help_text="Official business registration/tax ID number"
    )
    business_address = models.TextField(
        help_text="Complete business address"
    )
    business_type = models.CharField(
        max_length=50,
        blank=True,
        default="",
        help_text="e.g., LLC, Corporation, Sole Proprietorship"
    )

    # Contact Person Details
    contact_person_name = models.CharField(max_length=255)
    contact_person_phone = models.CharField(max_length=20)
    contact_person_email = models.EmailField()
    contact_person_position = models.CharField(
        max_length=100,
        blank=True,
        default="",
        help_text="e.g., CEO, Operations Manager"
    )

    # Document Uploads
    cac_certificate = models.FileField(
        upload_to='kyc/cac_certificates/',
        blank=True,
        null=True,
        help_text="CAC Certificate document"
    )
    valid_id = models.FileField(
        upload_to='kyc/valid_ids/',
        blank=True,
        null=True,
        help_text="Valid ID document"
    )
    utility_bill = models.FileField(
        upload_to='kyc/utility_bills/',
        blank=True,
        null=True,
        help_text="Utility bill document"
    )
    tax_clearance = models.FileField(
        upload_to='kyc/tax_clearance/',
        blank=True,
        null=True,
        help_text="Tax clearance document"
    )

    # Status and Tracking
    status = models.CharField(
        max_length=30,
        choices=KYCStatus.choices,
        default=KYCStatus.PENDING
    )

    # Timestamps
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Review Details
    reviewed_by = models.ForeignKey(
        CompanyUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_kyc_documents',
        limit_choices_to={'user_type': UserType.ADMIN.value}
    )
    rejection_reason = models.TextField(blank=True, default="")
    admin_notes = models.TextField(
        blank=True,
        default="",
        help_text="Internal notes by admin reviewer"
    )

    class Meta:
        db_table = 'kyc_documents'
        ordering = ['-submitted_at']
        verbose_name = 'KYC Document'
        verbose_name_plural = 'KYC Documents'

    def __str__(self):
        business_display = self.business_name or self.user.company_name or self.user.email
        return f"KYC for {business_display} - {self.status}"

    def approve(self, admin_user, notes=""):
        """Approve KYC submission"""
        self.status = KYCStatus.APPROVED
        self.reviewed_by = admin_user
        self.reviewed_at = timezone.now()
        self.admin_notes = notes
        self.save()

        # Update user account
        self.user.approve_kyc(admin_user)

        return True

    def reject(self, admin_user, reason, notes=""):
        """Reject KYC submission"""
        self.status = KYCStatus.REJECTED
        self.reviewed_by = admin_user
        self.reviewed_at = timezone.now()
        self.rejection_reason = reason
        self.admin_notes = notes
        self.save()

        # Update user account
        self.user.reject_kyc()

        return True

    def request_resubmission(self, admin_user, reason, notes=""):
        """Request additional information or corrections"""
        self.status = KYCStatus.RESUBMISSION_REQUIRED
        self.reviewed_by = admin_user
        self.reviewed_at = timezone.now()
        self.rejection_reason = reason
        self.admin_notes = notes
        self.save()

        return True

    def can_be_reviewed(self):
        """Check if KYC can be reviewed"""
        return self.status in [KYCStatus.PENDING, KYCStatus.UNDER_REVIEW]

    def can_be_edited(self):
        """Check if company can edit/resubmit"""
        return self.status in [KYCStatus.REJECTED, KYCStatus.RESUBMISSION_REQUIRED]


class KYCReviewHistory(models.Model):
    """
    Track all review actions on KYC documents.
    Useful for audit trail and accountability.
    """
    kyc_document = models.ForeignKey(
        KYCDocument,
        on_delete=models.CASCADE,
        related_name='review_history'
    )
    reviewer = models.ForeignKey(
        CompanyUser,
        on_delete=models.SET_NULL,
        null=True,
        related_name='kyc_reviews'
    )
    action = models.CharField(
        max_length=30,
        choices=KYCStatus.choices
    )
    notes = models.TextField(blank=True, default="")
    reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'kyc_review_history'
        ordering = ['-created_at']
        verbose_name = 'KYC Review History'
        verbose_name_plural = 'KYC Review Histories'

    def __str__(self):
        return f"{self.action} by {self.reviewer} on {self.created_at}"
    