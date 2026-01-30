import uuid
from django.db import models
from django.utils import timezone
from accounts.models import CompanyUser


class WebhookEvent(models.Model):
    """
    Logs all incoming webhook events for auditing and debugging.
    """

    class EventStatus(models.TextChoices):
        RECEIVED = 'received', 'Received'
        PROCESSED = 'processed', 'Processed'
        FAILED = 'failed', 'Failed'
        RETRIED = 'retried', 'Retried'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Company relationship
    company = models.ForeignKey(
        CompanyUser,
        on_delete=models.CASCADE,
        related_name='webhook_events',
        help_text="The company that received this webhook"
    )

    # Event details
    event_type = models.CharField(
        max_length=100,
        help_text="Type of webhook event (e.g., 'order.created', 'order.updated')"
    )
    platform = models.CharField(
        max_length=50,
        help_text="Source platform (e.g., 'shopify', 'woocommerce')"
    )

    # Request data
    headers = models.JSONField(
        default=dict,
        help_text="HTTP headers from the webhook request"
    )
    payload = models.JSONField(
        help_text="Raw webhook payload data"
    )
    signature = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="Webhook signature for validation"
    )

    # Processing status
    status = models.CharField(
        max_length=20,
        choices=EventStatus.choices,
        default=EventStatus.RECEIVED
    )
    processing_attempts = models.PositiveIntegerField(
        default=0,
        help_text="Number of processing attempts"
    )
    last_attempt_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Last processing attempt timestamp"
    )
    error_message = models.TextField(
        blank=True,
        null=True,
        help_text="Error message if processing failed"
    )

    # Processing results
    processed_data = models.JSONField(
        null=True,
        blank=True,
        help_text="Processed/cleaned data from the webhook"
    )
    created_objects = models.JSONField(
        default=list,
        help_text="IDs of objects created/updated by this webhook"
    )

    # Metadata
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP address of the webhook sender"
    )
    user_agent = models.TextField(
        blank=True,
        null=True,
        help_text="User agent string from the request"
    )

    # Timestamps
    received_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'webhook_events'
        ordering = ['-received_at']
        indexes = [
            models.Index(fields=['company', 'received_at']),
            models.Index(fields=['company', 'status']),
            models.Index(fields=['platform', 'received_at']),
            models.Index(fields=['status', 'received_at']),
            models.Index(fields=['event_type']),
        ]
        verbose_name = 'Webhook Event'
        verbose_name_plural = 'Webhook Events'

    def __str__(self):
        return f"{self.event_type} from {self.platform} for {self.company.company_name}"

    def mark_as_processed(self, processed_data=None, created_objects=None):
        """Mark the webhook event as successfully processed"""
        self.status = self.EventStatus.PROCESSED
        self.processed_at = timezone.now()
        if processed_data:
            self.processed_data = processed_data
        if created_objects:
            self.created_objects = created_objects
        self.save(update_fields=['status', 'processed_at', 'processed_data', 'created_objects'])

    def mark_as_failed(self, error_message):
        """Mark the webhook event as failed"""
        self.status = self.EventStatus.FAILED
        self.error_message = error_message
        self.processing_attempts += 1
        self.last_attempt_at = timezone.now()
        self.save(update_fields=['status', 'error_message', 'processing_attempts', 'last_attempt_at'])

    def mark_for_retry(self):
        """Mark the webhook event for retry"""
        self.status = self.EventStatus.RETRIED
        self.processing_attempts += 1
        self.last_attempt_at = timezone.now()
        self.save(update_fields=['status', 'processing_attempts', 'last_attempt_at'])

    def can_retry(self, max_attempts=5):
        """Check if the webhook can be retried"""
        return (
            self.status in [self.EventStatus.FAILED, self.EventStatus.RETRIED] and
            self.processing_attempts < max_attempts
        )


class WebhookConfiguration(models.Model):
    """
    Configuration for webhook endpoints and settings per company/platform.
    """

    company = models.ForeignKey(
        CompanyUser,
        on_delete=models.CASCADE,
        related_name='webhook_configs',
        help_text="The company this configuration belongs to"
    )

    platform = models.CharField(
        max_length=50,
        help_text="E-commerce platform (e.g., 'shopify', 'woocommerce')"
    )

    # Endpoint configuration
    webhook_url = models.URLField(
        help_text="The webhook URL provided to the platform"
    )
    secret_key = models.CharField(
        max_length=255,
        help_text="Secret key for webhook signature validation"
    )

    # Event subscriptions
    subscribed_events = models.JSONField(
        default=list,
        help_text="List of events this webhook is subscribed to"
    )

    # Processing settings
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this webhook configuration is active"
    )
    max_retry_attempts = models.PositiveIntegerField(
        default=3,
        help_text="Maximum number of retry attempts for failed webhooks"
    )
    retry_delay_minutes = models.PositiveIntegerField(
        default=5,
        help_text="Delay between retry attempts in minutes"
    )

    # Metadata
    created_by = models.ForeignKey(
        CompanyUser,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_webhook_configs',
        help_text="User who created this configuration"
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'webhook_configurations'
        unique_together = ['company', 'platform']
        ordering = ['company', 'platform']
        verbose_name = 'Webhook Configuration'
        verbose_name_plural = 'Webhook Configurations'

    def __str__(self):
        return f"{self.company.company_name} - {self.platform} webhook"

    def get_webhook_url(self):
        """Generate the full webhook URL for this configuration"""
        return f"{self.webhook_url}/{self.company.id}/{self.platform}/"

    def validate_signature(self, payload, signature):
        """
        Validate webhook signature using HMAC-SHA256.

        Args:
            payload: Raw request body (bytes or string)
            signature: Signature from request headers

        Returns:
            bool: True if signature is valid
        """
        import hmac
        import hashlib

        if isinstance(payload, str):
            payload = payload.encode('utf-8')

        expected_signature = hmac.new(
            self.secret_key.encode('utf-8'),
            payload,
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(signature, expected_signature)
    