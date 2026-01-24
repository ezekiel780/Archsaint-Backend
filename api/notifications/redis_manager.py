import json
import logging
import redis
from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder

logger = logging.getLogger(__name__)


class NotificationRedisManager:
    """
    Redis-based notification manager for triggering notifications.
    Uses Redis pub/sub for decoupling notification triggers from handlers.
    """

    def __init__(self):
        self.redis_client = redis.Redis.from_url(settings.CELERY_BROKER_URL)
        self.notification_channel = 'notifications:events'

    def publish_event(self, event_type, data):
        """
        Publish a notification event to Redis.

        Args:
            event_type (str): Type of event (e.g., 'order_created', 'order_status_changed')
            data (dict): Event data
        """
        try:
            message = {
                'event_type': event_type,
                'data': data,
                'timestamp': data.get('timestamp'),  # Include timestamp if provided
            }

            # Publish to Redis channel
            self.redis_client.publish(
                self.notification_channel,
                json.dumps(message, cls=DjangoJSONEncoder)
            )

            logger.info(f"Published notification event: {event_type}")

        except Exception as e:
            logger.error(f"Failed to publish notification event {event_type}: {str(e)}")

    def trigger_order_created(self, order_id):
        """
        Trigger notification for order creation.

        Args:
            order_id (str): Order UUID
        """
        from django.utils import timezone

        self.publish_event('order_created', {
            'order_id': order_id,
            'timestamp': timezone.now().isoformat(),
        })

    def trigger_order_status_changed(self, order_id, old_status, new_status):
        """
        Trigger notification for order status change.

        Args:
            order_id (str): Order UUID
            old_status (str): Previous status
            new_status (str): New status
        """
        from django.utils import timezone

        self.publish_event('order_status_changed', {
            'order_id': order_id,
            'old_status': old_status,
            'new_status': new_status,
            'timestamp': timezone.now().isoformat(),
        })

    def trigger_kyc_status_changed(self, company_id, approved):
        """
        Trigger notification for KYC status change.

        Args:
            company_id (int): Company user ID
            approved (bool): Whether KYC was approved
        """
        from django.utils import timezone

        self.publish_event('kyc_status_changed', {
            'company_id': company_id,
            'approved': approved,
            'timestamp': timezone.now().isoformat(),
        })

    def trigger_webhook_failed(self, company_id, webhook_event_id, error_message):
        """
        Trigger notification for webhook failure.

        Args:
            company_id (int): Company user ID
            webhook_event_id (str): Webhook event ID
            error_message (str): Error message
        """
        from django.utils import timezone

        self.publish_event('webhook_failed', {
            'company_id': company_id,
            'webhook_event_id': webhook_event_id,
            'error_message': error_message,
            'timestamp': timezone.now().isoformat(),
        })

    def trigger_payment_failed(self, order_id, failure_reason=None):
        """
        Trigger notification for payment failure.

        Args:
            order_id (str): Order UUID
            failure_reason (str): Reason for failure
        """
        from django.utils import timezone

        self.publish_event('payment_failed', {
            'order_id': order_id,
            'failure_reason': failure_reason,
            'timestamp': timezone.now().isoformat(),
        })


# Global instance
notification_manager = NotificationRedisManager()


def get_notification_manager():
    """Get the global notification manager instance."""
    return notification_manager
