import logging
#from django.core.mail import send_mail as django_send_mail
from django.conf import settings
from .models import NotificationLog, NotificationTemplate, NotificationPreference, NotificationType, NotificationEvent

logger = logging.getLogger(__name__)


class NotificationService:
    """
    Service for sending notifications (email/SMS) to companies.
    """

    def __init__(self, company):
        """
        Initialize notification service for a company.

        Args:
            company: CompanyUser instance
        """
        self.company = company

    def send_notification(self, event, notification_type, context=None, order=None):
        """
        Send a notification for a specific event.

        Args:
            event (str): Notification event
            notification_type (str): Type of notification (email/sms)
            context (dict): Context data for template rendering
            order: Related Order instance (optional)

        Returns:
            NotificationLog: The created notification log
        """
        try:
            # Check if notification is enabled for this company
            if not self._is_notification_enabled(event, notification_type):
                logger.info(f"Notification {event}/{notification_type} disabled for {self.company.email}")
                return None

            # Get notification template
            template = self._get_template(event, notification_type)
            if not template or not template.is_active:
                logger.warning(f"No active template found for {event}/{notification_type}")
                return None

            # Render message and subject
            message = template.render_message(context)
            subject = template.render_subject(context) if notification_type == 'email' else None

            # Get recipient
            recipient = self._get_recipient(notification_type)
            if not recipient:
                logger.warning(f"No recipient found for {notification_type} notifications")
                return None

            # Create notification log
            notification_log = NotificationLog.objects.create(
                company=self.company,
                order=order,
                template=template,
                event=event,
                notification_type=notification_type,
                recipient=recipient,
                subject=subject,
                message=message,
                context_data=context or {}
            )

            # Send notification asynchronously
            if notification_type == 'email':
                self._send_email_async(notification_log)
            elif notification_type == 'sms':
                self._send_sms_async(notification_log)

            return notification_log

        except Exception as e:
            logger.error(f"Error sending notification {event}/{notification_type}: {str(e)}")
            return None

    def _is_notification_enabled(self, event, notification_type):
        """
        Check if notification is enabled for the company.

        Args:
            event (str): Notification event
            notification_type (str): Type of notification

        Returns:
            bool: Whether notification is enabled
        """
        try:
            preferences = self.company.notification_preferences
            return preferences.is_notification_enabled(event, notification_type)
        except NotificationPreference.DoesNotExist:
            # Default to email enabled, SMS disabled
            return notification_type == 'email'

    def _get_template(self, event, notification_type):
        """
        Get notification template for event and type.

        Args:
            event (str): Notification event
            notification_type (str): Type of notification

        Returns:
            NotificationTemplate: Template instance or None
        """
        try:
            return NotificationTemplate.objects.get(
                event=event,
                notification_type=notification_type,
                is_active=True
            )
        except NotificationTemplate.DoesNotExist:
            return None

    def _get_recipient(self, notification_type):
        """
        Get recipient for notification type.

        Args:
            notification_type (str): Type of notification

        Returns:
            str: Recipient email or phone number
        """
        if notification_type == 'email':
            return self.company.email
        elif notification_type == 'sms':
            try:
                return self.company.notification_preferences.sms_phone
            except NotificationPreference.DoesNotExist:
                return None
        return None

    def _send_email_async(self, notification_log):
        """
        Send email notification asynchronously.

        Args:
            notification_log (NotificationLog): Notification log instance
        """
        from .tasks import send_email_notification

        send_email_notification.delay(str(notification_log.id))

    def _send_sms_async(self, notification_log):
        """
        Send SMS notification asynchronously.

        Args:
            notification_log (NotificationLog): Notification log instance
        """
        from .tasks import send_sms_notification

        send_sms_notification.delay(str(notification_log.id))


class EmailService:
    """
    Service for sending emails using Resend API.
    """

    @staticmethod
    def send_email(to_email, subject, message, is_html=False, from_email=None):
        """
        Send email using Resend API.

        Args:
            to_email (str): Recipient email
            subject (str): Email subject
            message (str): Email message
            is_html (bool): Whether message is HTML
            from_email (str | None): Sender email (optional)

        Returns:
            bool: Success status
        """
        try:
            from utils.email_service import email_service
            
           
            if is_html:
                html_content = message
            else:
                
                html_content = f"<html><body><pre style='font-family: Arial, sans-serif; white-space: pre-wrap;'>{message}</pre></body></html>"
            
            
            email_service.send_email(
                to_email=to_email,
                subject=subject,
                html_content=html_content,
                from_email=from_email
            )
            
            logger.info(f"Email sent successfully to {to_email} via Resend")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email to {to_email} via Resend: {str(e)}")
            return False

class SMSService:
    """
    Service for sending SMS notifications.
    Note: This is a placeholder implementation. In production, integrate with
    SMS providers like Twilio, AWS SNS, etc.
    """

    @staticmethod
    def send_sms(to_phone, message):
        """
        Send SMS message.

        Args:
            to_phone (str): Recipient phone number
            message (str): SMS message

        Returns:
            bool: Success status
        """
        try:
            # Placeholder implementation
            # In production, integrate with SMS provider
            logger.info(f"SMS would be sent to {to_phone}: {message[:50]}...")

            # Example integration with Twilio (uncomment and configure):
            # from twilio.rest import Client
            # client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
            # message = client.messages.create(
            #     body=message,
            #     from_=settings.TWILIO_PHONE_NUMBER,
            #     to=to_phone
            # )
            # return True

            return True  # Placeholder success
        except Exception as e:
            logger.error(f"Failed to send SMS to {to_phone}: {str(e)}")
            return False


def send_order_notification(order, event, context=None):
    """
    Send notification for order-related events.

    Args:
        order (Order): Order instance
        event (str): Notification event
        context (dict): Additional context data
    """
    service = NotificationService(order.company)
    default_context = {
        'order_id': order.order_id,
        'customer_name': order.get_customer_display_name(),
        'customer_email': order.customer_email,
        'order_status': order.get_order_status_display(),
        'total_amount': str(order.total_amount),
        'currency': order.currency,
        'company_name': order.company.company_name,
    }

    if context:
        default_context.update(context)

    # Send email/SMS notifications to the company (preferences apply)
    service.send_notification(event, 'email', default_context, order)
    service.send_notification(event, 'sms', default_context, order)

    # Always notify end customer by email if available
    customer_email = order.customer_email
    if customer_email:
        subject_map = {
            'order_created': f"Order {order.order_id} confirmed",
            'tracking_activated': f"Tracking activated for order {order.order_id}",
            'order_status_update': f"Order {order.order_id} status update",
            'order_delivered': f"Order {order.order_id} delivered",
            'order_cancelled': f"Order {order.order_id} cancelled",
            'order_refunded': f"Order {order.order_id} refunded",
            'payment_failed': f"Payment issue for order {order.order_id}",
        }
        subject = subject_map.get(event, f"Order {order.order_id} update")
        message = (
            f"Hello {order.get_customer_display_name()},\n\n"
            f"Your order {order.order_id} is now {order.get_order_status_display()}.\n"
            f"Total: {order.total_amount} {order.currency}\n\n"
            "Thank you for shopping with us."
        )

        # Log notification
        log = NotificationLog.objects.create(
            company=order.company,
            order=order,
            template=None,
            event=event,
            notification_type=NotificationType.EMAIL,
            recipient=customer_email,
            subject=subject,
            message=message,
            context_data=default_context
        )

        success = EmailService.send_email(customer_email, subject, message, is_html=False)
        if success:
            log.mark_as_sent()
        else:
            log.mark_as_failed("Email service returned failure")


def send_company_notification(company, event, context=None):
    """
    Send notification for company-related events.

    Args:
        company (CompanyUser): Company instance
        event (str): Notification event
        context (dict): Additional context data
    """
    service = NotificationService(company)
    default_context = {
        'company_name': company.company_name,
        'company_email': company.email,
        'first_name': company.first_name,
        'last_name': company.last_name,
    }

    if context:
        default_context.update(context)

    # Send email notification
    service.send_notification(event, 'email', default_context)

    # Send SMS notification (if enabled)
    service.send_notification(event, 'sms', default_context)
    
