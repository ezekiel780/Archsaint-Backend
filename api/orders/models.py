from django.db import models
from django.utils import timezone
from accounts.models import CompanyUser
import uuid


class Order(models.Model):
    """
    Order model for tracking orders from e-commerce platforms.
    """

    class OrderStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        IN_TRANSIT = 'in_transit', 'In Transit'
        OUT_FOR_DELIVERY = 'out_for_delivery', 'Out for Delivery'
        DELIVERED = 'delivered', 'Delivered'
        CANCELLED = 'cancelled', 'Cancelled'
        REFUNDED = 'refunded', 'Refunded'

    class PaymentStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PAID = 'paid', 'Paid'
        FAILED = 'failed', 'Failed'
        REFUNDED = 'refunded', 'Refunded'

    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Relationships
    company = models.ForeignKey(
        CompanyUser,
        on_delete=models.CASCADE,
        related_name='orders',
        help_text="The company that owns this order"
    )

    # Order identification
    order_id = models.CharField(
        max_length=255,
        help_text="External order ID from the e-commerce platform"
    )
    platform_order_id = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="Platform-specific order identifier"
    )

    # Platform information
    platform = models.CharField(
        max_length=100,
        help_text="E-commerce platform (e.g., 'shopify', 'woocommerce', 'magento')"
    )
    platform_data = models.JSONField(
        default=dict,
        help_text="Raw platform-specific order data"
    )

    # Customer information
    customer_email = models.EmailField(blank=True, null=True)
    customer_name = models.CharField(max_length=255, blank=True, null=True)
    customer_phone = models.CharField(max_length=50, blank=True, null=True)

    # Order details
    order_status = models.CharField(
        max_length=20,
        choices=OrderStatus.choices,
        default=OrderStatus.PENDING
    )
    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING
    )

    # Financial information
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text="Order subtotal before taxes and shipping"
    )
    tax_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text="Total tax amount"
    )
    shipping_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text="Shipping cost"
    )
    discount_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text="Total discount amount"
    )
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Final order total"
    )
    currency = models.CharField(
        max_length=3,
        default='USD',
        help_text="Currency code (ISO 4217)"
    )

    # Shipping information
    shipping_address = models.JSONField(
        default=dict,
        help_text="Shipping address details"
    )
    billing_address = models.JSONField(
        default=dict,
        help_text="Billing address details"
    )

    # Order items
    items = models.JSONField(
        default=list,
        help_text="Order line items with product details"
    )

    # Tracking information
    tracking_number = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="Shipping tracking number"
    )
    carrier = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Shipping carrier (e.g., 'UPS', 'FedEx', 'USPS')"
    )

    # Dates
    order_date = models.DateTimeField(
        help_text="When the order was placed"
    )
    shipped_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the order was shipped"
    )
    delivered_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the order was delivered"
    )

    # Webhook and notification tracking
    webhook_attempts = models.PositiveIntegerField(
        default=0,
        help_text="Number of webhook delivery attempts"
    )
    last_webhook_attempt = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Last webhook delivery attempt"
    )
    webhook_delivered = models.BooleanField(
        default=False,
        help_text="Whether webhook was successfully delivered"
    )

    # Metadata
    tags = models.JSONField(
        default=list,
        help_text="Custom tags for filtering and organization"
    )
    notes = models.TextField(
        blank=True,
        null=True,
        help_text="Internal notes about the order"
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'orders'
        ordering = ['-order_date']
        unique_together = ['company', 'order_id', 'platform']
        indexes = [
            models.Index(fields=['company', 'order_date']),
            models.Index(fields=['company', 'order_status']),
            models.Index(fields=['company', 'payment_status']),
            models.Index(fields=['platform', 'platform_order_id']),
            models.Index(fields=['order_status']),
            models.Index(fields=['payment_status']),
            models.Index(fields=['webhook_delivered']),
        ]
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'

    def __str__(self):
        return f"Order {self.order_id} - {self.company.company_name}"

    @property
    def is_overdue(self):
        """Check if order is overdue for processing"""
        if self.order_status in [self.OrderStatus.PENDING]:
            # Consider overdue if not processed within 24 hours
            return (timezone.now() - self.order_date).days > 1
        return False

    @property
    def days_since_order(self):
        """Calculate days since order was placed"""
        return (timezone.now() - self.order_date).days

    def mark_as_shipped(self, tracking_number=None, carrier=None):
        """Mark order as in transit/shipped"""
        old_status = self.order_status
        self.order_status = self.OrderStatus.IN_TRANSIT
        self.shipped_date = timezone.now()
        if tracking_number:
            self.tracking_number = tracking_number
        if carrier:
            self.carrier = carrier
        self.save(update_fields=['order_status', 'shipped_date', 'tracking_number', 'carrier'])

        # Trigger Redis notification
        from notifications.redis_manager import get_notification_manager
        manager = get_notification_manager()
        manager.trigger_order_status_changed(str(self.id), old_status, self.order_status)

    def mark_as_delivered(self):
        """Mark order as delivered"""
        old_status = self.order_status
        self.order_status = self.OrderStatus.DELIVERED
        self.delivered_date = timezone.now()
        self.save(update_fields=['order_status', 'delivered_date'])

        # Trigger Redis notification
        from notifications.redis_manager import get_notification_manager
        manager = get_notification_manager()
        manager.trigger_order_status_changed(str(self.id), old_status, self.order_status)

    def cancel_order(self):
        """Cancel the order"""
        old_status = self.order_status
        self.order_status = self.OrderStatus.CANCELLED
        self.save(update_fields=['order_status'])

        # Trigger Redis notification
        from notifications.redis_manager import get_notification_manager
        manager = get_notification_manager()
        manager.trigger_order_status_changed(str(self.id), old_status, self.order_status)

    def update_payment_status(self, status):
        """Update payment status"""
        if status in dict(self.PaymentStatus.choices):
            self.payment_status = status
            self.save(update_fields=['payment_status'])

    def record_webhook_attempt(self, success=False):
        """Record a webhook delivery attempt"""
        self.webhook_attempts += 1
        self.last_webhook_attempt = timezone.now()
        if success:
            self.webhook_delivered = True
        self.save(update_fields=['webhook_attempts', 'last_webhook_attempt', 'webhook_delivered'])

    def get_customer_display_name(self):
        """Get customer display name"""
        if self.customer_name:
            return self.customer_name
        elif self.customer_email:
            return self.customer_email.split('@')[0]
        return "Unknown Customer"

    def add_status_history(self, status=None, note="", source="system", timestamp=None):
        """Record a status change for audit/history."""
        if status is None:
            status = self.order_status
        if timestamp is None:
            timestamp = timezone.now()
        OrderStatusHistory.objects.create(
            order=self,
            status=status,
            note=note,
            source=source,
            timestamp=timestamp
        )

    @staticmethod
    def is_valid_status_transition(old_status, new_status):
        """
        Enforce supported status flow:
        PENDING -> IN_TRANSIT -> OUT_FOR_DELIVERY -> DELIVERED
        Allow CANCELLED/REFUNDED from any state.
        """
        if old_status == new_status:
            return True

        if new_status in [Order.OrderStatus.CANCELLED, Order.OrderStatus.REFUNDED]:
            return True

        flow = [
            Order.OrderStatus.PENDING,
            Order.OrderStatus.IN_TRANSIT,
            Order.OrderStatus.OUT_FOR_DELIVERY,
            Order.OrderStatus.DELIVERED,
        ]

        if old_status in flow and new_status in flow:
            return flow.index(new_status) == flow.index(old_status) + 1

        return False


class OrderStatusHistory(models.Model):
    """
    Historical record of order status changes for audit and tracking.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='status_history'
    )

    status = models.CharField(
        max_length=20,
        choices=Order.OrderStatus.choices
    )
    timestamp = models.DateTimeField(default=timezone.now)
    note = models.TextField(blank=True, default="")
    source = models.CharField(
        max_length=30,
        default="system",
        help_text="Source of status change (system/webhook/manual)"
    )

    class Meta:
        db_table = 'order_status_history'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['order', 'timestamp']),
            models.Index(fields=['status']),
        ]
        verbose_name = 'Order Status History'
        verbose_name_plural = 'Order Status History'

    def __str__(self):
        return f"{self.order.order_id} - {self.status} @ {self.timestamp}"


class TrackingSubscription(models.Model):
    """
    Tracks whether an order has active tracking for notifications.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name='tracking_subscription'
    )
    active = models.BooleanField(default=True)
    activated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'tracking_subscriptions'
        ordering = ['-activated_at']
        verbose_name = 'Tracking Subscription'
        verbose_name_plural = 'Tracking Subscriptions'

    def __str__(self):
        return f"Tracking for {self.order.order_id} ({'active' if self.active else 'inactive'})"
    
