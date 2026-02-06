from rest_framework import serializers
from .models import Order
from accounts.models import CompanyUser


class OrderSerializer(serializers.ModelSerializer):
    """Serializer for Order model with read/write fields"""

    company_name = serializers.CharField(source='company.company_name', read_only=True)
    customer_display_name = serializers.CharField(source='get_customer_display_name', read_only=True)
    days_since_order = serializers.IntegerField(read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'company', 'company_name', 'order_id', 'platform_order_id',
            'platform', 'platform_data', 'customer_email', 'customer_name',
            'customer_phone', 'customer_display_name', 'order_status',
            'payment_status', 'subtotal', 'tax_amount', 'shipping_amount',
            'discount_amount', 'total_amount', 'currency', 'shipping_address',
            'billing_address', 'items', 'tracking_number', 'carrier',
            'order_date', 'shipped_date', 'delivered_date', 'webhook_attempts',
            'last_webhook_attempt', 'webhook_delivered', 'tags', 'notes',
            'days_since_order', 'is_overdue', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'company_name', 'customer_display_name', 'days_since_order',
            'is_overdue', 'webhook_attempts', 'last_webhook_attempt',
            'webhook_delivered', 'created_at', 'updated_at'
        ]

    def validate_total_amount(self, value):
        """Validate that total amount is positive"""
        if value <= 0:
            raise serializers.ValidationError("Total amount must be greater than zero.")
        return value

    def validate_order_date(self, value):
        """Validate that order date is not in the future"""
        from django.utils import timezone
        if value > timezone.now():
            raise serializers.ValidationError("Order date cannot be in the future.")
        return value


class OrderCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new orders"""

    class Meta:
        model = Order
        fields = [
            'order_id', 'platform_order_id', 'platform', 'platform_data',
            'customer_email', 'customer_name', 'customer_phone', 'order_status',
            'payment_status', 'subtotal', 'tax_amount', 'shipping_amount',
            'discount_amount', 'total_amount', 'currency', 'shipping_address',
            'billing_address', 'items', 'tracking_number', 'carrier',
            'order_date', 'shipped_date', 'delivered_date', 'tags', 'notes'
        ]

    def validate(self, data):
        """Validate order data"""
        # Ensure total_amount is provided and valid
        if 'total_amount' not in data or data['total_amount'] <= 0:
            raise serializers.ValidationError({
                'total_amount': 'Total amount is required and must be greater than zero.'
            })

        # Validate order_date is not in future
        from django.utils import timezone
        if 'order_date' in data and data['order_date'] > timezone.now():
            raise serializers.ValidationError({
                'order_date': 'Order date cannot be in the future.'
            })

        return data


class OrderUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating existing orders"""

    class Meta:
        model = Order
        fields = [
            'order_status', 'payment_status', 'tracking_number', 'carrier',
            'shipped_date', 'delivered_date', 'tags', 'notes', 'platform_data'
        ]

    def validate(self, data):
        """Validate update data"""
        instance = self.instance

        if 'order_status' in data:
            if not Order.is_valid_status_transition(instance.order_status, data['order_status']):
                raise serializers.ValidationError({
                    'order_status': f"Invalid status transition: {instance.order_status} -> {data['order_status']}"
                })

        # Prevent updating shipped_date if already set and not shipped
        if 'shipped_date' in data and instance.shipped_date and instance.order_status != Order.OrderStatus.IN_TRANSIT:
            raise serializers.ValidationError({
                'shipped_date': 'Cannot modify shipped date for orders that are not shipped.'
            })

        # Prevent updating delivered_date if already set and not delivered
        if 'delivered_date' in data and instance.delivered_date and instance.order_status != Order.OrderStatus.DELIVERED:
            raise serializers.ValidationError({
                'delivered_date': 'Cannot modify delivered date for orders that are not delivered.'
            })

        return data


class OrderWebhookSerializer(serializers.Serializer):
    """Serializer for incoming webhook data from e-commerce platforms"""

    order_id = serializers.CharField(max_length=255)
    platform_order_id = serializers.CharField(max_length=255, required=False)
    platform = serializers.CharField(max_length=100)
    platform_data = serializers.DictField(default=dict)

    customer_email = serializers.EmailField(required=False)
    customer_name = serializers.CharField(max_length=255, required=False)
    customer_phone = serializers.CharField(max_length=50, required=False)

    order_status = serializers.ChoiceField(
        choices=Order.OrderStatus.choices,
        default=Order.OrderStatus.PENDING
    )
    status_note = serializers.CharField(required=False, allow_blank=True)
    status_timestamp = serializers.DateTimeField(required=False)
    payment_status = serializers.ChoiceField(
        choices=Order.PaymentStatus.choices,
        default=Order.PaymentStatus.PENDING
    )

    subtotal = serializers.DecimalField(max_digits=12, decimal_places=2, default=0)
    tax_amount = serializers.DecimalField(max_digits=12, decimal_places=2, default=0)
    shipping_amount = serializers.DecimalField(max_digits=12, decimal_places=2, default=0)
    discount_amount = serializers.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    currency = serializers.CharField(max_length=3, default='USD')

    shipping_address = serializers.DictField(default=dict)
    billing_address = serializers.DictField(default=dict)
    items = serializers.ListField(default=list)

    tracking_number = serializers.CharField(max_length=255, required=False)
    carrier = serializers.CharField(max_length=100, required=False)

    order_date = serializers.DateTimeField()
    shipped_date = serializers.DateTimeField(required=False)
    delivered_date = serializers.DateTimeField(required=False)

    tags = serializers.ListField(default=list)
    notes = serializers.CharField(required=False)

    def validate_total_amount(self, value):
        """Validate total amount"""
        if value <= 0:
            raise serializers.ValidationError("Total amount must be greater than zero.")
        return value

    def validate_order_date(self, value):
        """Validate order date"""
        from django.utils import timezone
        if value > timezone.now():
            raise serializers.ValidationError("Order date cannot be in the future.")
        return value


class OrderStatsSerializer(serializers.Serializer):
    """Serializer for order statistics"""

    total_orders = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=12, decimal_places=2)
    orders_by_status = serializers.DictField()
    orders_by_platform = serializers.DictField()
    recent_orders = serializers.ListField()
    overdue_orders_count = serializers.IntegerField()


class OrderStatusUpdateWebhookSerializer(serializers.Serializer):
    """Serializer for status update webhook payload"""

    order_id = serializers.CharField(max_length=255)
    platform = serializers.CharField(max_length=100)
    order_status = serializers.ChoiceField(choices=Order.OrderStatus.choices)
    status_note = serializers.CharField(required=False, allow_blank=True)
    status_timestamp = serializers.DateTimeField(required=False)
    
