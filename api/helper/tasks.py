from celery import shared_task
from notifications.services import EmailService


@shared_task
def send_a_mail(title, message, to, is_html=False):
    """
    Send email asynchronously using Celery.

    Args:
        title (str): Email subject
        message (str): Email body
        to (str): Recipient email address
        is_html (bool): Whether the message is HTML formatted
    """
    try:
        return EmailService.send_email(
            to_email=to,
            subject=title,
            message=message,
            is_html=is_html,
            from_email=None,  # Uses DEFAULT_FROM_EMAIL from settings
        )
    except Exception as e:
        # Log the error in production
        print(f"Failed to send email to {to}: {str(e)}")
        return False
    
