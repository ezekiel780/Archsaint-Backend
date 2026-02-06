import json
import logging
import redis
from celery import shared_task
from django.conf import settings
from .models import NotificationLog
from .services import EmailService, SMSService
from .redis_manager import get_notification_manager

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def send_email_notification(self, notification_log_id):
    """
    Asynchronous task to send email notification.

    Args:
        notification_log_id (str): UUID of the notification log
    """
    try:
        logger.info(f"Sending email notification {notification_log_id}")

        # Get notification log
        notification_log = NotificationLog.objects.get(id=notification_log_id)

        # Send email
        success = EmailService.send_email(
            to_email=notification_log.recipient,
            subject=notification_log.subject,
            message=notification_log.message,
            is_html=notification_log.template.is_html if notification_log.template else False
        )

        if success:
            notification_log.mark_as_sent()
            logger.info(f"Email notification {notification_log_id} sent successfully")
        else:
            notification_log.mark_as_failed("Email service returned failure")
            logger.error(f"Failed to send email notification {notification_log_id}")

    except NotificationLog.DoesNotExist:
        logger.error(f"Notification log {notification_log_id} not found")
        raise self.retry(countdown=60)

    except Exception as e:
        logger.error(f"Error sending email notification {notification_log_id}: {str(e)}")

        try:
            notification_log = NotificationLog.objects.get(id=notification_log_id)
            if notification_log.can_retry():
                notification_log.increment_retry()
                countdown = 2 ** notification_log.retry_count * 60  # Exponential backoff
                logger.info(f"Retrying email notification {notification_log_id} in {countdown} seconds")
                raise self.retry(countdown=countdown, exc=e)
            else:
                notification_log.mark_as_failed(str(e))
        except NotificationLog.DoesNotExist:
            pass

        raise e


@shared_task(bind=True, max_retries=3)
def send_sms_notification(self, notification_log_id):
    """
    Asynchronous task to send SMS notification.

    Args:
        notification_log_id (str): UUID of the notification log
    """
    try:
        logger.info(f"Sending SMS notification {notification_log_id}")

        # Get notification log
        notification_log = NotificationLog.objects.get(id=notification_log_id)

        # Send SMS
        success = SMSService.send_sms(
            to_phone=notification_log.recipient,
            message=notification_log.message
        )

        if success:
            notification_log.mark_as_sent()
            logger.info(f"SMS notification {notification_log_id} sent successfully")
        else:
            notification_log.mark_as_failed("SMS service returned failure")
            logger.error(f"Failed to send SMS notification {notification_log_id}")

    except NotificationLog.DoesNotExist:
        logger.error(f"Notification log {notification_log_id} not found")
        raise self.retry(countdown=60)

    except Exception as e:
        logger.error(f"Error sending SMS notification {notification_log_id}: {str(e)}")

        try:
            notification_log = NotificationLog.objects.get(id=notification_log_id)
            if notification_log.can_retry():
                notification_log.increment_retry()
                countdown = 2 ** notification_log.retry_count * 60  # Exponential backoff
                logger.info(f"Retrying SMS notification {notification_log_id} in {countdown} seconds")
                raise self.retry(countdown=countdown, exc=e)
            else:
                notification_log.mark_as_failed(str(e))
        except NotificationLog.DoesNotExist:
            pass

        raise e


@shared_task
def retry_failed_notifications():
    """
    Periodic task to retry failed notifications.
    Can be run as a scheduled Celery task.
    """
    logger.info("Starting retry of failed notifications")

    failed_logs = NotificationLog.objects.filter(
        status=NotificationLog.NotificationStatus.FAILED
    )

    retry_count = 0
    for notification_log in failed_logs:
        if notification_log.can_retry():
            notification_log.increment_retry()

            # Queue for retry
            if notification_log.notification_type == 'email':
                send_email_notification.delay(str(notification_log.id))
            elif notification_log.notification_type == 'sms':
                send_sms_notification.delay(str(notification_log.id))

            retry_count += 1

    logger.info(f"Queued {retry_count} failed notifications for retry")


@shared_task
def send_order_status_notifications(order_id, old_status, new_status):
    """
    Send notifications when order status changes.

    Args:
        order_id (str): UUID of the order
        old_status (str): Previous order status
        new_status (str): New order status
    """
    from orders.models import Order

    try:
        order = Order.objects.get(id=order_id)
        logger.info(f"Sending notifications for order {order.order_id} status change: {old_status} -> {new_status}")

        # Determine notification event based on status change
        event = None
        if new_status == Order.OrderStatus.DELIVERED:
            event = 'order_delivered'
        elif new_status == Order.OrderStatus.CANCELLED:
            event = 'order_cancelled'
        elif new_status == Order.OrderStatus.REFUNDED:
            event = 'order_refunded'
        elif old_status != new_status:  # Any other status change
            event = 'order_status_update'

        if event:
            from .services import send_order_notification
            context = {
                'old_status': old_status,
                'new_status': new_status,
                'tracking_number': order.tracking_number,
                'carrier': order.carrier,
            }
            send_order_notification(order, event, context)

    except Order.DoesNotExist:
        logger.error(f"Order {order_id} not found for status notification")
    except Exception as e:
        logger.error(f"Error sending order status notifications for {order_id}: {str(e)}")


@shared_task
def send_order_created_notifications(order_id):
    """
    Send notifications when a new order is created.

    Args:
        order_id (str): UUID of the order
    """
    from orders.models import Order

    try:
        order = Order.objects.get(id=order_id)
        logger.info(f"Sending order created notifications for {order.order_id}")

        from .services import send_order_notification
        send_order_notification(order, 'order_created')

    except Order.DoesNotExist:
        logger.error(f"Order {order_id} not found for creation notification")
    except Exception as e:
        logger.error(f"Error sending order creation notifications for {order_id}: {str(e)}")


@shared_task
def send_tracking_activated_notifications(order_id):
    """
    Send notifications when tracking is activated for an order.
    """
    try:
        order = Order.objects.get(id=order_id)
        logger.info(f"Sending tracking activated notifications for {order.order_id}")
        from .services import send_order_notification
        send_order_notification(order, 'tracking_activated')
    except Order.DoesNotExist:
        logger.error(f"Order {order_id} not found for tracking activation notification")
    except Exception as e:
        logger.error(f"Error sending tracking activation notifications for {order_id}: {str(e)}")


@shared_task
def send_payment_failed_notifications(order_id, failure_reason=None):
    """
    Send notifications when payment fails.

    Args:
        order_id (str): UUID of the order
        failure_reason (str): Reason for payment failure
    """
    from orders.models import Order

    try:
        order = Order.objects.get(id=order_id)
        logger.info(f"Sending payment failed notifications for {order.order_id}")

        from .services import send_order_notification
        context = {
            'failure_reason': failure_reason or 'Unknown payment failure',
        }
        send_order_notification(order, 'payment_failed', context)

    except Order.DoesNotExist:
        logger.error(f"Order {order_id} not found for payment failure notification")
    except Exception as e:
        logger.error(f"Error sending payment failure notifications for {order_id}: {str(e)}")


@shared_task
def send_kyc_status_notifications(company_id, approved=True):
    """
    Send notifications when KYC status changes.

    Args:
        company_id (int): Company user ID
        approved (bool): Whether KYC was approved or rejected
    """
    from accounts.models import CompanyUser

    try:
        company = CompanyUser.objects.get(id=company_id)
        event = 'kyc_approved' if approved else 'kyc_rejected'
        logger.info(f"Sending KYC {event} notifications for {company.email}")

        from .services import send_company_notification
        context = {
            'kyc_status': 'approved' if approved else 'rejected',
        }
        send_company_notification(company, event, context)

    except CompanyUser.DoesNotExist:
        logger.error(f"Company {company_id} not found for KYC notification")
    except Exception as e:
        logger.error(f"Error sending KYC notifications for {company_id}: {str(e)}")


@shared_task
def send_webhook_failure_notifications(company_id, webhook_event_id, error_message):
    """
    Send notifications when webhook delivery fails.

    Args:
        company_id (int): Company user ID
        webhook_event_id (str): Webhook event ID
        error_message (str): Webhook failure error message
    """
    from accounts.models import CompanyUser

    try:
        company = CompanyUser.objects.get(id=company_id)
        logger.info(f"Sending webhook failure notifications for {company.email}")

        from .services import send_company_notification
        context = {
            'webhook_event_id': webhook_event_id,
            'error_message': error_message,
            'webhook_url': company.webhook_url if hasattr(company, 'webhook_url') else 'N/A',
        }
        send_company_notification(company, 'webhook_failed', context)

    except CompanyUser.DoesNotExist:
        logger.error(f"Company {company_id} not found for webhook failure notification")
    except Exception as e:
        logger.error(f"Error sending webhook failure notifications for {company_id}: {str(e)}")


@shared_task
def cleanup_old_notification_logs(days=90):
    """
    Periodic task to clean up old notification logs.
    Keeps logs for the specified number of days.
    """
    from django.utils import timezone
    from datetime import timedelta

    cutoff_date = timezone.now() - timedelta(days=days)

    # Only delete successfully sent/delivered logs older than cutoff
    deleted_count = NotificationLog.objects.filter(
        status__in=[
            NotificationLog.NotificationStatus.SENT,
            NotificationLog.NotificationStatus.DELIVERED
        ],
        created_at__lt=cutoff_date
    ).delete()[0]

    logger.info(f"Cleaned up {deleted_count} old notification logs (older than {days} days)")


@shared_task
def process_redis_notifications():
    """
    Redis listener task that processes notification events from Redis pub/sub.
    This task should run continuously to listen for notification events.
    """
    logger.info("Starting Redis notification listener")

    try:
        redis_client = redis.Redis.from_url(settings.CELERY_BROKER_URL)
        pubsub = redis_client.pubsub()
        pubsub.subscribe('notifications:events')

        logger.info("Subscribed to notifications:events channel")

        for message in pubsub.listen():
            if message['type'] == 'message':
                try:
                    # Parse the message
                    data = json.loads(message['data'].decode('utf-8'))
                    event_type = data.get('event_type')
                    event_data = data.get('data', {})

                    logger.info(f"Received notification event: {event_type}")

                    # Process the event
                    _process_notification_event(event_type, event_data)

                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse notification message: {str(e)}")
                except Exception as e:
                    logger.error(f"Error processing notification event: {str(e)}")

    except Exception as e:
        logger.error(f"Redis notification listener error: {str(e)}")
        raise


def _process_notification_event(event_type, event_data):
    """
    Process a notification event received from Redis.

    Args:
        event_type (str): Type of event
        event_data (dict): Event data
    """
    try:
        if event_type == 'order_created':
            order_id = event_data.get('order_id')
            if order_id:
                send_order_created_notifications.delay(order_id)
                send_tracking_activated_notifications.delay(order_id)

        elif event_type == 'order_status_changed':
            order_id = event_data.get('order_id')
            old_status = event_data.get('old_status')
            new_status = event_data.get('new_status')
            if order_id and old_status and new_status:
                send_order_status_notifications.delay(order_id, old_status, new_status)

        elif event_type == 'kyc_status_changed':
            company_id = event_data.get('company_id')
            approved = event_data.get('approved')
            if company_id is not None:
                send_kyc_status_notifications.delay(company_id, approved)

        elif event_type == 'webhook_failed':
            company_id = event_data.get('company_id')
            webhook_event_id = event_data.get('webhook_event_id')
            error_message = event_data.get('error_message')
            if company_id and error_message:
                send_webhook_failure_notifications.delay(company_id, webhook_event_id, error_message)

        elif event_type == 'payment_failed':
            order_id = event_data.get('order_id')
            failure_reason = event_data.get('failure_reason')
            if order_id:
                send_payment_failed_notifications.delay(order_id, failure_reason)

        else:
            logger.warning(f"Unknown notification event type: {event_type}")

    except Exception as e:
        logger.error(f"Error processing {event_type} event: {str(e)}")
        
