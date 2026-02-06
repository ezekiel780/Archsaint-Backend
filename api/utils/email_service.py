import resend
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class EmailService:
    """Service for sending emails using Resend API"""
    
    def __init__(self):
        resend.api_key = settings.RESEND_API_KEY
    
    def send_email(self, to_email, subject, html_content, from_email=None):
        """
        Send email using Resend API
        
        Args:
            to_email: Recipient email (string or list)
            subject: Email subject
            html_content: HTML content of email
            from_email: Sender email (optional)
        
        Returns:
            dict: Response from Resend API
        """
        if from_email is None:
            from_email = settings.DEFAULT_FROM_EMAIL
        
        try:
            # Ensure to_email is a list
            if isinstance(to_email, str):
                to_email = [to_email]
            
            params = {
                "from": from_email,
                "to": to_email,
                "subject": subject,
                "html": html_content,
            }
            
            response = resend.Emails.send(params)
            logger.info(f"Email sent successfully to {to_email}: {response}")
            return response
            
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {str(e)}")
            raise


email_service = EmailService()
