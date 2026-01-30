from celery import shared_task
from django.core.mail import send_mail as django_send_mail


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
        django_send_mail(
            subject=title,
            message=message if not is_html else '',
            html_message=message if is_html else None,
            from_email=None,  # Uses DEFAULT_FROM_EMAIL from settings
            recipient_list=[to],
            fail_silently=False,
        )
        return True
    except Exception as e:
        # Log the error in production
        print(f"Failed to send email to {to}: {str(e)}")
        return False
    