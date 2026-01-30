from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import Order


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """Admin interface for Order model"""

    # Display configuration
    list_display = [
        'order_id',
        'company_name',
        'customer_display_name',
        'platform_badge',
        'order_status_badge',
        'payment_status_badge',
        'total_amount_display',
        'order_date',
        'days_since_order',
        'is_overdue_indicator'
    ]

    list_filter = [
        'order_status',
        'payment_status',
        'platform',
        'company',
        'order_date',
        'webhook_delivered',
        'carrier'
    ]

    search_fields = [
        'order_id',
        'platform_order_id',
        'customer_email',
        'customer_name',
        'company__company_name',
        'company__email'
    ]

    # Field organization
    fieldsets = (
        ('Order Information', {
            'fields': (
                'company',
                'order_id',
                'platform_order_id',
                'platform',
                'order_date'
            )
        }),
        ('Customer Information', {
            'fields': (
                'customer_name',
                'customer_email',
                'customer_phone'
            )
        }),
        ('Order Status', {
            'fields': (
                'order_status',
                'payment_status',
                'webhook_delivered',
                'webhook_attempts',
                'last_webhook_attempt'
            )
        }),
        ('Financial Information', {
            'fields': (
                'subtotal',
                'tax_amount',
                'shipping_amount',
                'discount_amount',
                'total_amount',
                'currency'
            )
        }),
        ('Shipping Information', {
            'fields': (
                'shipping_address',
                'billing_address',
                'tracking_number',
                'carrier',
                'shipped_date',
                'delivered_date'
            )
        }),
        ('Order Items & Data', {
            'fields': (
                'items',
                'platform_data'
            ),
            'classes': ('collapse',)
        }),
        ('Additional Information', {
            'fields': (
                'tags',
                'notes'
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
        'webhook_attempts',
        'last_webhook_attempt',
        'days_since_order'
    ]

    # Ordering
    ordering = ['-order_date']

    # Actions
    actions = [
        'mark_as_in_transit',
        'mark_as_out_for_delivery',
        'mark_as_delivered',
        'cancel_orders',
        'export_selected_orders'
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
            'prestashop': '#df0067'
        }
        color = colors.get(obj.platform.lower(), '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; '
            'border-radius: 3px; font-size: 12px; font-weight: bold;">{}</span>',
            color,
            obj.platform.title()
        )
    platform_badge.short_description = 'Platform'

    def order_status_badge(self, obj):
        """Display order status as colored badge"""
        colors = {
            Order.OrderStatus.PENDING: '#ffc107',
            Order.OrderStatus.IN_TRANSIT: '#17a2b8',
            Order.OrderStatus.OUT_FOR_DELIVERY: '#007bff',
            Order.OrderStatus.DELIVERED: '#28a745',
            Order.OrderStatus.CANCELLED: '#dc3545',
            Order.OrderStatus.REFUNDED: '#e83e8c'
        }
        color = colors.get(obj.order_status, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; '
            'border-radius: 3px; font-size: 12px; font-weight: bold;">{}</span>',
            color,
            obj.get_order_status_display()
        )
    order_status_badge.short_description = 'Order Status'

    def payment_status_badge(self, obj):
        """Display payment status as colored badge"""
        colors = {
            Order.PaymentStatus.PENDING: '#ffc107',
            Order.PaymentStatus.PAID: '#28a745',
            Order.PaymentStatus.FAILED: '#dc3545',
            Order.PaymentStatus.REFUNDED: '#6f42c1'
        }
        color = colors.get(obj.payment_status, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; '
            'border-radius: 3px; font-size: 12px; font-weight: bold;">{}</span>',
            color,
            obj.get_payment_status_display()
        )
    payment_status_badge.short_description = 'Payment Status'

    def total_amount_display(self, obj):
        """Display total amount with currency"""
        return f"{obj.currency} {obj.total_amount}"
    total_amount_display.short_description = 'Total'
    total_amount_display.admin_order_field = 'total_amount'

    def customer_display_name(self, obj):
        """Display customer name with fallback to email"""
        return obj.get_customer_display_name()
    customer_display_name.short_description = 'Customer'

    def is_overdue_indicator(self, obj):
        """Display overdue indicator"""
        if obj.is_overdue:
            return format_html('<span style="color: red; font-weight: bold;">⚠️ Overdue</span>')
        return format_html('<span style="color: green;">✓ On Time</span>')
    is_overdue_indicator.short_description = 'Status'

    # Custom queryset optimization
    def get_queryset(self, request):
        """Optimize queries by selecting related company"""
        return super().get_queryset(request).select_related('company')

    # Custom actions
    def mark_as_confirmed(self, request, queryset):
        """Mark selected orders as confirmed"""
        updated = queryset.filter(order_status=Order.OrderStatus.PENDING).update(
            order_status=Order.OrderStatus.CONFIRMED
        )
        self.message_user(request, f'{updated} order(s) marked as confirmed.')
    mark_as_confirmed.short_description = 'Mark as Confirmed'

    def mark_as_processing(self, request, queryset):
        """Mark selected orders as processing"""
        updated = queryset.filter(order_status__in=[
            Order.OrderStatus.PENDING,
            Order.OrderStatus.CONFIRMED
        ]).update(order_status=Order.OrderStatus.PROCESSING)
        self.message_user(request, f'{updated} order(s) marked as processing.')
    mark_as_processing.short_description = 'Mark as Processing'

    def mark_as_in_transit(self, request, queryset):
        """Mark selected orders as in transit"""
        updated = queryset.filter(order_status=Order.OrderStatus.PENDING).update(
            order_status=Order.OrderStatus.IN_TRANSIT
        )
        self.message_user(request, f'{updated} order(s) marked as in transit.')
    mark_as_in_transit.short_description = 'Mark as In Transit'

    def mark_as_out_for_delivery(self, request, queryset):
        """Mark selected orders as out for delivery"""
        updated = queryset.filter(order_status=Order.OrderStatus.IN_TRANSIT).update(
            order_status=Order.OrderStatus.OUT_FOR_DELIVERY
        )
        self.message_user(request, f'{updated} order(s) marked as out for delivery.')
    mark_as_out_for_delivery.short_description = 'Mark as Out for Delivery'

    def mark_as_delivered(self, request, queryset):
        """Mark selected orders as delivered"""
        updated = queryset.filter(order_status__in=[
            Order.OrderStatus.OUT_FOR_DELIVERY,
            Order.OrderStatus.IN_TRANSIT
        ]).update(order_status=Order.OrderStatus.DELIVERED)
        self.message_user(request, f'{updated} order(s) marked as delivered.')
    mark_as_delivered.short_description = 'Mark as Delivered'

    def cancel_orders(self, request, queryset):
        """Cancel selected orders"""
        updated = queryset.exclude(order_status__in=[
            Order.OrderStatus.DELIVERED,
            Order.OrderStatus.CANCELLED,
            Order.OrderStatus.REFUNDED
        ]).update(order_status=Order.OrderStatus.CANCELLED)
        self.message_user(request, f'{updated} order(s) cancelled.')
    cancel_orders.short_description = 'Cancel Orders'

    def export_selected_orders(self, request, queryset):
        """Export selected orders to CSV"""
        import csv
        from django.http import HttpResponse

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="orders_export.csv"'

        writer = csv.writer(response)
        writer.writerow([
            'Order ID', 'Company', 'Customer Email', 'Platform', 'Status',
            'Payment Status', 'Total Amount', 'Currency', 'Order Date'
        ])

        for order in queryset:
            writer.writerow([
                order.order_id,
                order.company.company_name or order.company.email,
                order.customer_email or '',
                order.platform,
                order.order_status,
                order.payment_status,
                str(order.total_amount),
                order.currency,
                order.order_date.strftime('%Y-%m-%d %H:%M:%S')
            ])

        return response
    export_selected_orders.short_description = 'Export to CSV'

    # Custom permissions
    def has_change_permission(self, request, obj=None):
        """Allow admins to change orders, restrict others"""
        if request.user.is_superuser:
            return True
        # Could add company-specific permissions here
        return request.user.user_type == 1  # Admin user type

    def has_delete_permission(self, request, obj=None):
        """Restrict deletion to superusers only"""
        return request.user.is_superuser
    