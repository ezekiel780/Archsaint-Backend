"""
Order services module containing business logic for order processing.
"""
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import timedelta
from django.utils import timezone
from django.db import transaction
from django.db.models import Sum, Q, Count
from django.core.exceptions import ValidationError

from .models import Order, OrderStatusHistory, TrackingSubscription
from accounts.models import CompanyUser

logger = logging.getLogger(__name__)


class OrderService:
    """Service class for order business logic"""

    @staticmethod
    def create_or_update_order(
        company: CompanyUser,
        order_data: Dict[str, Any],
        source: str = "webhook"
    ) -> Tuple[Order, bool, Optional[str]]:
        """
        Create or update an order from webhook data.

        Args:
            company: The company that owns the order
            order_data: Validated order data from webhook

        Returns:
            (Order, created, old_status): Order instance, created flag, previous status (if any)

        Raises:
            ValidationError: If order data is invalid
        """
        order_id = order_data.pop('order_id')
        platform = order_data.pop('platform')
        status_note = order_data.pop('status_note', '')
        status_timestamp = order_data.pop('status_timestamp', None)

        with transaction.atomic():
            # Try to get existing order or create new one
            order, created = Order.objects.get_or_create(
                company=company,
                order_id=order_id,
                platform=platform,
                defaults=order_data
            )

            old_status = None
            if not created:
                old_status = order.order_status
                if 'order_status' in order_data:
                    if not Order.is_valid_status_transition(old_status, order_data['order_status']):
                        raise ValidationError(
                            f"Invalid status transition: {old_status} -> {order_data['order_status']}"
                        )
                # Update existing order
                for field, value in order_data.items():
                    setattr(order, field, value)
                order.save()
            else:
                # Ensure required fields for new order
                if not getattr(order, 'total_amount', None):
                    raise ValidationError("total_amount is required for new orders")
                if not getattr(order, 'order_date', None):
                    raise ValidationError("order_date is required for new orders")

            # Record webhook attempt
            order.record_webhook_attempt(success=True)

            # Record status history + notifications
            from notifications.tasks import (
                send_order_created_notifications,
                send_order_status_notifications,
                send_tracking_activated_notifications
            )

            if created:
                order.add_status_history(
                    note="Order created via webhook",
                    source=source,
                    timestamp=status_timestamp
                )
                TrackingSubscription.objects.get_or_create(order=order)
                send_order_created_notifications.delay(str(order.id))
                send_tracking_activated_notifications.delay(str(order.id))
            elif old_status and old_status != order.order_status:
                order.add_status_history(
                    note=status_note or f"Status changed via {source}",
                    source=source,
                    timestamp=status_timestamp
                )
                send_order_status_notifications.delay(str(order.id), old_status, order.order_status)

            logger.info(f"Order {'created' if created else 'updated'}: {order_id} for company {company.email}")

            return order, created, old_status

    @staticmethod
    def update_order_status(order: Order, new_status: str, **kwargs) -> Order:
        """
        Update order status with business logic.

        Args:
            order: The order to update
            new_status: New order status
            **kwargs: Additional fields to update (tracking_number, carrier, etc.)

        Returns:
            Order: Updated order

        Raises:
            ValidationError: If status transition is invalid
        """
        valid_statuses = dict(Order.OrderStatus.choices)
        if new_status not in valid_statuses:
            raise ValidationError(f"Invalid order status: {new_status}")

        with transaction.atomic():
            old_status = order.order_status

            if not Order.is_valid_status_transition(old_status, new_status):
                raise ValidationError(f"Invalid status transition: {old_status} -> {new_status}")

            # Update status
            order.order_status = new_status

            # Handle status-specific logic
            status_timestamp = kwargs.pop('status_timestamp', None)
            status_note = kwargs.pop('status_note', '')

            if new_status == Order.OrderStatus.IN_TRANSIT:
                order.shipped_date = status_timestamp or timezone.now()
                if 'tracking_number' in kwargs:
                    order.tracking_number = kwargs['tracking_number']
                if 'carrier' in kwargs:
                    order.carrier = kwargs['carrier']

            elif new_status == Order.OrderStatus.DELIVERED:
                order.delivered_date = status_timestamp or timezone.now()

            # Update other fields
            for field, value in kwargs.items():
                if hasattr(order, field):
                    setattr(order, field, value)

            order.save()

            if old_status != new_status:
                order.add_status_history(
                    note=status_note or "Status updated",
                    source="system",
                    timestamp=status_timestamp
                )
                from notifications.tasks import send_order_status_notifications
                send_order_status_notifications.delay(str(order.id), old_status, new_status)

            logger.info(f"Order {order.order_id} status updated to {new_status}")

            return order

    @staticmethod
    def get_order_statistics(company: CompanyUser, days: int = 30) -> Dict[str, Any]:
        """
        Get comprehensive order statistics for a company.

        Args:
            company: The company to get statistics for
            days: Number of days to look back

        Returns:
            Dict containing various statistics
        """
        start_date = timezone.now() - timedelta(days=days)

        orders = Order.objects.filter(company=company, created_at__gte=start_date)

        # Basic counts
        total_orders = orders.count()
        paid_orders = orders.filter(payment_status=Order.PaymentStatus.PAID)
        total_revenue = paid_orders.aggregate(
            total=Sum('total_amount')
        )['total'] or 0

        # Status breakdown
        orders_by_status = orders.values('order_status').annotate(
            count=Count('id')
        ).order_by('-count')

        # Platform breakdown
        orders_by_platform = orders.values('platform').annotate(
            count=Count('id')
        ).order_by('-count')

        # Recent orders
        recent_orders = Order.objects.filter(company=company).select_related('company')[:10]

        # Overdue orders
        overdue_orders = orders.filter(
            Q(order_status__in=[Order.OrderStatus.PENDING]) &
            Q(order_date__lt=timezone.now() - timedelta(days=1))
        ).count()

        # Average order value
        avg_order_value = total_revenue / paid_orders.count() if paid_orders.count() > 0 else 0

        # Conversion rate (paid orders / total orders)
        conversion_rate = (paid_orders.count() / total_orders * 100) if total_orders > 0 else 0

        return {
            'total_orders': total_orders,
            'total_revenue': total_revenue,
            'paid_orders_count': paid_orders.count(),
            'orders_by_status': {item['order_status']: item['count'] for item in orders_by_status},
            'orders_by_platform': {item['platform']: item['count'] for item in orders_by_platform},
            'recent_orders': recent_orders,
            'overdue_orders_count': overdue_orders,
            'average_order_value': avg_order_value,
            'conversion_rate': conversion_rate,
            'period_days': days
        }

    @staticmethod
    def bulk_update_orders(company: CompanyUser, order_ids: List[str], update_data: Dict[str, Any]) -> int:
        """
        Bulk update multiple orders.

        Args:
            company: The company owning the orders
            order_ids: List of order UUIDs to update
            update_data: Data to update

        Returns:
            int: Number of orders updated
        """
        # Filter orders by company and IDs
        orders = Order.objects.filter(
            company=company,
            id__in=order_ids
        )

        # Validate update data
        allowed_fields = ['order_status', 'payment_status', 'notes', 'tags']
        invalid_fields = [field for field in update_data.keys() if field not in allowed_fields]

        if invalid_fields:
            raise ValidationError(f'Invalid fields: {", ".join(invalid_fields)}')

        # Perform bulk update
        updated_count = orders.update(**update_data)

        logger.info(f"Bulk updated {updated_count} orders for company {company.email}")

        return updated_count

    @staticmethod
    def validate_webhook_signature(company: CompanyUser, signature: str, payload: str) -> bool:
        """
        Validate webhook signature for a company.

        Args:
            company: The company to validate signature for
            signature: The signature from webhook header
            payload: The raw request payload

        Returns:
            bool: True if signature is valid
        """
        return company.validate_webhook_signature(signature, payload)


class WebhookService:
    """Service for handling webhook operations"""

    @staticmethod
    def process_incoming_webhook(signature: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process an incoming webhook from an e-commerce platform.

        Args:
            signature: Webhook signature from headers
            payload: Webhook payload data

        Returns:
            Dict with processing result
        """
        try:
            # Find company by webhook secret
            company = CompanyUser.objects.get(webhook_secret=signature)

            # Check if company can use webhooks
            if not company.can_use_webhooks():
                return {
                    'success': False,
                    'error': 'Company not authorized to receive webhooks'
                }

            # Create/update order
            order, created, _old_status = OrderService.create_or_update_order(company, payload, source="webhook")

            return {
                'success': True,
                'order_id': str(order.id),
                'created': created,
                'message': 'Order processed successfully'
            }

        except CompanyUser.DoesNotExist:
            return {
                'success': False,
                'error': 'Invalid webhook signature'
            }
        except Exception as e:
            logger.error(f"Webhook processing error: {e}")
            return {
                'success': False,
                'error': 'Internal processing error'
            }


class NotificationService:
    """Service for handling order notifications"""

    @staticmethod
    def send_order_notification(order: Order, notification_type: str) -> bool:
        """
        Send notification for order events.

        Args:
            order: The order that triggered the notification
            notification_type: Type of notification (created, shipped, delivered, etc.)

        Returns:
            bool: True if notification was sent successfully
        """
        # This would integrate with email/SMS/push notification services
        # For now, just log the notification
        logger.info(f"Notification sent: {notification_type} for order {order.order_id}")

        # TODO: Implement actual notification sending
        # - Email notifications
        # - SMS notifications
        # - Push notifications
        # - Webhook notifications to external services

        return True
    
