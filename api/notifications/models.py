from django.db import models
from django.utils import timezone
from accounts.models import CompanyUser
from orders.models import Order
import uuid


class NotificationType(models.TextChoices):
    """Types of notifications"""
    EMAIL = 'email', 'Email'
    SMS = 'sms', 'SMS'


class NotificationEvent(models.TextChoices):
    """Events that trigger notifications"""
    ORDER_CREATED = 'order_created', 'Order Created'
    TRACKING_ACTIVATED = 'tracking_activated', 'Tracking Activated'
    ORDER_STATUS_UPDATE = 'order_status_update', 'Order Status Update'
    ORDER_DELIVERED = 'order_delivered', 'Order Delivered'
    ORDER_CANCELLED = 'order_cancelled', 'Order Cancelled'
    ORDER_REFUNDED = 'order_refunded', 'Order Refunded'
    PAYMENT_FAILED = 'payment_failed', 'Payment Failed'
    KYC_APPROVED = 'kyc_approved', 'KYC Approved'
    KYC_REJECTED = 'kyc_rejected', 'KYC Rejected'
    WEBHOOK_FAILED = 'webhook_failed', 'Webhook Failed'


class NotificationTemplate(models.Model):
    """
    Templates for notifications with customizable content.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Template identification
    name = models.CharField(max_length=255, help_text="Template name for identification")
    event = models.CharField(
        max_length=50,
        choices=NotificationEvent.choices,
        help_text="Event that triggers this notification"
    )
    notification_type = models.CharField(
        max_length=20,
        choices=NotificationType.choices,
        help_text="Type of notification (email/SMS)"
    )

    # Content
    subject = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="Email subject (for email notifications)"
    )
    message = models.TextField(help_text="Notification message content")
    is_html = models.BooleanField(default=False, help_text="Whether message is HTML formatted")

    # Template variables (JSON schema for validation)
    variables = models.JSONField(
        default=dict,
        help_text="Available template variables (e.g., {'customer_name': 'Customer Name', 'order_id': 'Order ID'})"
    )

    # Status
    is_active = models.BooleanField(default=True, help_text="Whether this template is active")

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'notification_templates'
        unique_together = ['event', 'notification_type']
        ordering = ['event', 'notification_type']
        verbose_name = 'Notification Template'
        verbose_name_plural = 'Notification Templates'

    def __str__(self):
        return f"{self.event} - {self.notification_type} - {self.name}"

    def render_message(self, context=None):
        """
        Render the message template with provided context.

        Args:
            context (dict): Context variables to substitute

        Returns:
            str: Rendered message
        """
        if not context:
            context = {}

        message = self.message
        for key, value in context.items():
            placeholder = f"{{{key}}}"
            message = message.replace(placeholder, str(value))

        return message

    def render_subject(self, context=None):
        """
        Render the subject template with provided context.

        Args:
            context (dict): Context variables to substitute

        Returns:
            str: Rendered subject
        """
        if not self.subject:
            return ""

        if not context:
            context = {}

        subject = self.subject
        for key, value in context.items():
            placeholder = f"{{{key}}}"
            subject = subject.replace(placeholder, str(value))

        return subject


class NotificationPreference(models.Model):
    """
    User/company preferences for receiving notifications.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Relationships
    company = models.OneToOneField(
        CompanyUser,
        on_delete=models.CASCADE,
        related_name='notification_preferences',
        help_text="Company these preferences belong to"
    )

    # Notification preferences by event and type
    preferences = models.JSONField(
        default=dict,
        help_text="Notification preferences by event (e.g., {'order_created': {'email': True, 'sms': False}})"
    )

    # Global settings
    email_enabled = models.BooleanField(default=True, help_text="Whether email notifications are enabled")
    sms_enabled = models.BooleanField(default=False, help_text="Whether SMS notifications are enabled")

    # Contact information
    sms_phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        help_text="Phone number for SMS notifications"
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'notification_preferences'
        verbose_name = 'Notification Preference'
        verbose_name_plural = 'Notification Preferences'

    def __str__(self):
        return f"Preferences for {self.company.company_name}"

    def is_notification_enabled(self, event, notification_type):
        """
        Check if a specific notification type is enabled for an event.

        Args:
            event (str): Notification event
            notification_type (str): Type of notification (email/sms)

        Returns:
            bool: Whether notification is enabled
        """
        # Check global settings first
        if notification_type == 'email' and not self.email_enabled:
            return False
        if notification_type == 'sms' and not self.sms_enabled:
            return False

        # Check event-specific preferences
        event_prefs = self.preferences.get(event, {})
        return event_prefs.get(notification_type, False)

    def get_default_preferences(self):
        """Get default notification preferences for all events"""
        return {
            event.value: {
                'email': True,
                'sms': False
            }
            for event in NotificationEvent
        }


class NotificationLog(models.Model):
    """
    Log of all sent notifications for tracking and debugging.
    """

    class NotificationStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        SENT = 'sent', 'Sent'
        FAILED = 'failed', 'Failed'
        DELIVERED = 'delivered', 'Delivered'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Relationships
    company = models.ForeignKey(
        CompanyUser,
        on_delete=models.CASCADE,
        related_name='notification_logs',
        help_text="Company that received the notification"
    )

    order = models.ForeignKey(
        Order,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications',
        help_text="Related order (if applicable)"
    )

    template = models.ForeignKey(
        NotificationTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='logs',
        help_text="Template used for this notification"
    )

    # Notification details
    event = models.CharField(
        max_length=50,
        choices=NotificationEvent.choices,
        help_text="Event that triggered this notification"
    )
    notification_type = models.CharField(
        max_length=20,
        choices=NotificationType.choices,
        help_text="Type of notification sent"
    )

    # Content
    recipient = models.CharField(max_length=255, help_text="Recipient email/phone")
    subject = models.CharField(max_length=255, blank=True, null=True, help_text="Email subject")
    message = models.TextField(help_text="Notification message content")

    # Status and tracking
    status = models.CharField(
        max_length=20,
        choices=NotificationStatus.choices,
        default=NotificationStatus.PENDING
    )

    # External service tracking
    external_id = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="External service message ID (e.g., SendGrid message ID)"
    )

    # Error handling
    error_message = models.TextField(blank=True, null=True, help_text="Error message if failed")
    retry_count = models.PositiveIntegerField(default=0, help_text="Number of retry attempts")

    # Context data (for debugging)
    context_data = models.JSONField(
        default=dict,
        help_text="Context data used to render the notification"
    )

    # Timestamps
    sent_at = models.DateTimeField(null=True, blank=True, help_text="When notification was sent")
    delivered_at = models.DateTimeField(null=True, blank=True, help_text="When notification was delivered")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'notification_logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['company', 'event']),
            models.Index(fields=['company', 'status']),
            models.Index(fields=['order']),
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
        ]
        verbose_name = 'Notification Log'
        verbose_name_plural = 'Notification Logs'

    def __str__(self):
        return f"{self.event} - {self.notification_type} to {self.recipient}"

    def mark_as_sent(self, external_id=None):
        """Mark notification as sent"""
        self.status = self.NotificationStatus.SENT
        self.sent_at = timezone.now()
        if external_id:
            self.external_id = external_id
        self.save(update_fields=['status', 'sent_at', 'external_id'])

    def mark_as_delivered(self):
        """Mark notification as delivered"""
        self.status = self.NotificationStatus.DELIVERED
        self.delivered_at = timezone.now()
        self.save(update_fields=['status', 'delivered_at'])

    def mark_as_failed(self, error_message):
        """Mark notification as failed"""
        self.status = self.NotificationStatus.FAILED
        self.error_message = error_message
        self.save(update_fields=['status', 'error_message'])

    def can_retry(self):
        """Check if notification can be retried"""
        return (
            self.status == self.NotificationStatus.FAILED and
            self.retry_count < 3  # Max 3 retries
        )

    def increment_retry(self):
        """Increment retry count"""
        self.retry_count += 1
        self.save(update_fields=['retry_count'])
        
