import logging
from celery import shared_task
from .models import WebhookEvent
from orders.models import Order
from orders.services import OrderService

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_webhook_async(self, webhook_event_id):
    """
    Asynchronous task to process a webhook event.
    Includes automatic retry logic for failed processing.
    """
    try:
        logger.info(f"Processing webhook event {webhook_event_id} asynchronously")

        # Get the webhook event
        webhook_event = WebhookEvent.objects.get(id=webhook_event_id)

        # Process the webhook
        process_webhook(webhook_event_id)

        logger.info(f"Successfully processed webhook event {webhook_event_id}")

    except WebhookEvent.DoesNotExist:
        logger.error(f"Webhook event {webhook_event_id} not found")
        raise self.retry(countdown=60)  # Retry after 1 minute

    except Exception as e:
        logger.error(f"Error processing webhook event {webhook_event_id}: {str(e)}")

        # Retry with exponential backoff
        if self.request.retries < self.max_retries:
            countdown = 2 ** self.request.retries * 60  # 1min, 2min, 4min
            logger.info(f"Retrying webhook event {webhook_event_id} in {countdown} seconds")
            raise self.retry(countdown=countdown, exc=e)

        # Mark as failed after max retries
        try:
            webhook_event = WebhookEvent.objects.get(id=webhook_event_id)
            webhook_event.mark_as_failed(f"Failed after {self.max_retries} retries: {str(e)}")
        except WebhookEvent.DoesNotExist:
            pass

        raise e


def process_webhook(webhook_event_id):
    """
    Process a webhook event.
    This would typically be run as a background task.
    """
    try:
        webhook_event = WebhookEvent.objects.get(id=webhook_event_id)

        # Process based on event type and platform
        if webhook_event.event_type in ['orders/create', 'order.created']:
            _process_order_webhook(webhook_event)
        elif webhook_event.event_type in ['orders/update', 'order.updated']:
            _process_order_update_webhook(webhook_event)
        else:
            # Unknown event type - just mark as processed
            webhook_event.mark_as_processed()

        logger.info(f"Webhook {webhook_event.id} processed successfully")

    except Exception as e:
        logger.error(f"Error processing webhook {webhook_event_id}: {str(e)}")
        webhook_event.mark_as_failed(str(e))


def _process_order_webhook(webhook_event):
    """Process an order creation webhook"""
    try:
        order_data = _normalize_order_data(webhook_event.payload, webhook_event.platform)

        # Create or update order
        order, _created, _old_status = OrderService.create_or_update_order(
            webhook_event.company,
            order_data,
            source="webhook"
        )

        webhook_event.mark_as_processed(
            processed_data=order_data,
            created_objects=[str(order.id)]
        )

    except Exception as e:
        webhook_event.mark_as_failed(str(e))


def _process_order_update_webhook(webhook_event):
    """Process an order update webhook"""
    try:
        order_data = _normalize_order_data(webhook_event.payload, webhook_event.platform)

        # Update existing order
        order, _created, _old_status = OrderService.create_or_update_order(
            webhook_event.company,
            order_data,
            source="webhook"
        )

        webhook_event.mark_as_processed(
            processed_data=order_data,
            created_objects=[str(order.id)]
        )

    except Exception as e:
        webhook_event.mark_as_failed(str(e))


def _normalize_order_data(payload, platform):
    """Normalize order data from different platforms to a common format"""
    if platform.lower() == 'shopify':
        return _normalize_shopify_order(payload)
    elif platform.lower() == 'woocommerce':
        return _normalize_woocommerce_order(payload)
    else:
        return payload  # Return as-is for unknown platforms


def _normalize_shopify_order(order_data):
    """Normalize Shopify order data"""
    return {
        'order_id': str(order_data.get('id')),
        'platform_order_id': str(order_data.get('id')),
        'platform': 'shopify',
        'platform_data': order_data,
        'customer_email': order_data.get('email'),
        'customer_name': order_data.get('customer', {}).get('first_name', '') + ' ' + order_data.get('customer', {}).get('last_name', ''),
        'order_status': 'pending',
        'payment_status': 'paid' if order_data.get('financial_status') == 'paid' else 'pending',
        'subtotal': float(order_data.get('subtotal_price', 0)),
        'tax_amount': float(order_data.get('total_tax', 0)),
        'shipping_amount': float(order_data.get('total_shipping_price_set', {}).get('shop_money', {}).get('amount', 0)),
        'discount_amount': float(order_data.get('total_discounts', 0)),
        'total_amount': float(order_data.get('total_price', 0)),
        'currency': order_data.get('currency', 'USD'),
        'shipping_address': order_data.get('shipping_address', {}),
        'billing_address': order_data.get('billing_address', {}),
        'items': order_data.get('line_items', []),
        'order_date': order_data.get('created_at'),
    }


def _normalize_woocommerce_order(order_data):
    """Normalize WooCommerce order data"""
    status_map = {
        'processing': 'pending',
        'completed': 'delivered',
        'on-hold': 'pending',
        'cancelled': 'cancelled',
        'refunded': 'refunded',
        'failed': 'pending'
    }
    normalized_status = status_map.get(order_data.get('status', 'pending'), 'pending')
    return {
        'order_id': str(order_data.get('id')),
        'platform_order_id': str(order_data.get('id')),
        'platform': 'woocommerce',
        'platform_data': order_data,
        'customer_email': order_data.get('billing', {}).get('email'),
        'customer_name': order_data.get('billing', {}).get('first_name', '') + ' ' + order_data.get('billing', {}).get('last_name', ''),
        'order_status': normalized_status,
        'payment_status': 'paid' if order_data.get('payment_method') else 'pending',
        'subtotal': float(order_data.get('subtotal', 0)),
        'tax_amount': float(order_data.get('total_tax', 0)),
        'shipping_amount': float(order_data.get('shipping_total', 0)),
        'discount_amount': float(order_data.get('discount_total', 0)),
        'total_amount': float(order_data.get('total', 0)),
        'currency': order_data.get('currency', 'USD'),
        'shipping_address': order_data.get('shipping', {}),
        'billing_address': order_data.get('billing', {}),
        'items': order_data.get('line_items', []),
        'order_date': order_data.get('date_created'),
    }


@shared_task
def retry_failed_webhooks():
    """
    Periodic task to retry failed webhook events.
    Can be run as a scheduled Celery task.
    """
    logger.info("Starting retry of failed webhook events")

    failed_events = WebhookEvent.objects.filter(
        status=WebhookEvent.EventStatus.FAILED
    )

    retry_count = 0
    for event in failed_events:
        if event.can_retry():
            # Mark for retry and queue for processing
            event.mark_for_retry()
            process_webhook_async.delay(str(event.id))
            retry_count += 1

    logger.info(f"Queued {retry_count} failed webhook events for retry")


@shared_task
def cleanup_old_webhook_events(days=90):
    """
    Periodic task to clean up old webhook events.
    Keeps events for the specified number of days.
    """
    from django.utils import timezone
    from datetime import timedelta

    cutoff_date = timezone.now() - timedelta(days=days)

    # Only delete successfully processed events older than cutoff
    deleted_count = WebhookEvent.objects.filter(
        status=WebhookEvent.EventStatus.PROCESSED,
        received_at__lt=cutoff_date
    ).delete()[0]

    logger.info(f"Cleaned up {deleted_count} old webhook events (older than {days} days)")


@shared_task
def send_webhook_health_report():
    """
    Periodic task to send webhook health reports.
    Can include metrics like success rates, failure rates, etc.
    """
    from django.conf import settings
    from notifications.services import EmailService

    # Calculate webhook health metrics
    total_events = WebhookEvent.objects.count()
    processed_events = WebhookEvent.objects.filter(
        status=WebhookEvent.EventStatus.PROCESSED
    ).count()
    failed_events = WebhookEvent.objects.filter(
        status=WebhookEvent.EventStatus.FAILED
    ).count()

    if total_events > 0:
        success_rate = (processed_events / total_events) * 100
    else:
        success_rate = 0

    # Send email report
    subject = "Webhook Health Report"
    message = f"""
    Webhook Health Report
    =====================

    Total Events: {total_events}
    Processed: {processed_events}
    Failed: {failed_events}
    Success Rate: {success_rate:.2f}%

    Recent Failed Events:
    """

    # Add details of recent failed events
    recent_failed = WebhookEvent.objects.filter(
        status=WebhookEvent.EventStatus.FAILED
    ).order_by('-received_at')[:5]

    for event in recent_failed:
        message += f"\n- {event.id}: {event.event_type} ({event.company.company_name}) - {event.error_message[:100]}..."

    try:
        admin_email = settings.ADMINS[0][1] if settings.ADMINS else "admin@example.com"
        EmailService.send_email(
            to_email=admin_email,
            subject=subject,
            message=message,
            is_html=False,
            from_email=settings.DEFAULT_FROM_EMAIL,
        )
        logger.info("Webhook health report sent successfully")
    except Exception as e:
        logger.error(f"Failed to send webhook health report: {str(e)}")
        
