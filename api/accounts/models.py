import random
import string
from django.db import models
from django.contrib.auth.models import AbstractUser, UserManager
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from datetime import timedelta
from enum import Enum
import secrets


def generate_activation_code():
    """Generate 6-digit activation code"""
    return ''.join(random.choice(string.digits) for _ in range(6))


def default_expiry_date():
    """Default expiry: 10 minutes from now"""
    return timezone.now() + timedelta(minutes=10)


class CustomUserManager(UserManager):
    """Custom user manager for email-based authentication"""
    
    def _create_user(self, email, password, **extra_fields):
        """Create and save a user with the given email and password."""
        if not email:
            raise ValueError('The Email field must be set')
        
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        
        if password:
            user.password = make_password(password)
        
        try:
            user.full_clean()
            user.save(using=self._db)
            return user
        except Exception as e:
            raise e
    
    def create_user(self, email, password=None, **extra_fields):
        """Create a regular user"""
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        extra_fields.setdefault("is_active", False)  # Inactive until email verified
        extra_fields.setdefault("first_name", "")
        extra_fields.setdefault("last_name", "")
        return self._create_user(email, password, **extra_fields)
    
    def create_superuser(self, email, password=None, **extra_fields):
        """Create a superuser"""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        
        return self._create_user(email, password, **extra_fields)


class UserType(Enum):
    """User type enumeration"""
    ADMIN = 1
    COMPANY = 2


class CompanyUser(AbstractUser):
    """
    Custom user model for My Order Fellow.
    E-commerce companies register as users.
    """
    username = None  # Remove username, use email instead
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128, blank=True, null=True)

    # Override groups and user_permissions to avoid reverse accessor clashes
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        related_name='company_users',
        related_query_name='company_user',
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        related_name='company_users',
        related_query_name='company_user',
    )

    # Company-specific fields
    company_name = models.CharField(max_length=255, blank=True, default="")

    # Name fields
    first_name = models.CharField(max_length=80, blank=True, default="")
    last_name = models.CharField(max_length=80, blank=True, default="")

    # KYC fields
    is_kyc_submitted = models.BooleanField(default=False)
    is_kyc_approved = models.BooleanField(default=False)

    # Webhook secret (generated after KYC approval)
    webhook_secret = models.CharField(max_length=64, blank=True, null=True)

    # Security fields
    fcm_token = models.CharField(max_length=300, blank=True, default="")
    failed_login_attempts = models.PositiveIntegerField(default=0)
    last_failed_login_attempt = models.DateTimeField(null=True, blank=True)
    login_limit = models.BooleanField(default=False)

    # User type
    user_type = models.PositiveSmallIntegerField(
        choices=[(user_type.value, user_type.name) for user_type in UserType],
        default=UserType.COMPANY.value
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = CustomUserManager()
    
    class Meta:
        db_table = 'company_users'
        ordering = ['-id']
        verbose_name = 'Company User'
        verbose_name_plural = 'Company Users'
    
    def __str__(self):
        return f"{self.email}"
    
    @property
    def role(self):
        """Get user role as string"""
        user_type_mapping = {
            UserType.ADMIN.value: 'System Administrator',
            UserType.COMPANY.value: 'E-commerce Company',
        }
        return user_type_mapping.get(self.user_type, 'Unknown')
    
    @property
    def get_name(self):
        """Get full name"""
        if self.first_name or self.last_name:
            return f"{self.first_name} {self.last_name}".strip()
        return self.company_name
    
    def generate_webhook_secret(self):
        """Generate webhook secret key"""
        if not self.webhook_secret:
            self.webhook_secret = secrets.token_urlsafe(32)
            self.save(update_fields=['webhook_secret'])
        return self.webhook_secret
    
    def can_use_webhooks(self):
        """Check if company can use webhooks"""
        return self.is_active and self.is_kyc_approved

    def validate_webhook_signature(self, signature, payload):
        """
        Validate webhook request signature.

        Args:
            signature: The signature from request headers
            payload: The raw request body (bytes or string)

        Returns:
            bool: True if signature is valid
        """
        import hmac
        import hashlib

        if not self.webhook_secret:
            return False

        if isinstance(payload, str):
            payload = payload.encode('utf-8')

        expected_signature = hmac.new(
            self.webhook_secret.encode('utf-8'),
            payload,
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(signature, expected_signature)

    def increment_failed_login(self):
        """Track failed login attempts and lock account if needed"""
        self.failed_login_attempts += 1
        self.last_failed_login_attempt = timezone.now()

        # Lock account after 5 failed attempts for 30 minutes
        if self.failed_login_attempts >= 5:
            self.login_limit = True

        self.save(update_fields=['failed_login_attempts', 'last_failed_login_attempt', 'login_limit'])

    def reset_failed_login(self):
        """Reset failed login attempts after successful login"""
        self.failed_login_attempts = 0
        self.last_failed_login_attempt = None
        self.login_limit = False
        self.save(update_fields=['failed_login_attempts', 'last_failed_login_attempt', 'login_limit'])

    def can_attempt_login(self):
        """Check if user can attempt login (not locked out)"""
        if not self.login_limit:
            return True

        # Auto-unlock after 30 minutes
        if self.last_failed_login_attempt:
            unlock_time = self.last_failed_login_attempt + timedelta(minutes=30)
            if timezone.now() >= unlock_time:
                self.reset_failed_login()
                return True

        return False

    def approve_kyc(self, admin_user):
        """
        Approve KYC and generate webhook secret.
        Called when admin approves KYC.
        """
        old_approved = self.is_kyc_approved
        self.is_kyc_approved = True
        self.is_kyc_submitted = True
        self.is_active = True  # Ensure account is active

        # Generate webhook secret if doesn't exist
        if not self.webhook_secret:
            self.generate_webhook_secret()

        self.save(update_fields=['is_kyc_approved', 'is_kyc_submitted', 'is_active', 'webhook_secret'])

        # Trigger Redis notification if status changed
        if not old_approved:
            from notifications.redis_manager import get_notification_manager
            manager = get_notification_manager()
            manager.trigger_kyc_status_changed(self.id, approved=True)

    def reject_kyc(self):
        """
        Reject KYC application.
        Called when admin rejects KYC.
        """
        old_approved = self.is_kyc_approved
        self.is_kyc_approved = False
        self.is_kyc_submitted = False
        self.save(update_fields=['is_kyc_approved', 'is_kyc_submitted'])

        # Trigger Redis notification if status changed
        if old_approved:
            from notifications.redis_manager import get_notification_manager
            manager = get_notification_manager()
            manager.trigger_kyc_status_changed(self.id, approved=False)


class ActivationCode(models.Model):
    """
    Email verification and password reset codes.
    """

    user = models.OneToOneField(
        CompanyUser,
        on_delete=models.CASCADE,
        related_name="activation_code"
    )
    code = models.CharField(max_length=6, default=generate_activation_code)
    count = models.IntegerField(default=0)  # Number of times code was generated
    verified = models.BooleanField(default=False)
    verification_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    expiry_date = models.DateTimeField(default=default_expiry_date)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'activation_codes'
        verbose_name = 'Activation Code'
        verbose_name_plural = 'Activation Codes'
    
    def __str__(self):
        return f"Activation code for {self.user.email}"
    
    def is_expired(self):
        """Check if code is expired"""
        return timezone.now() > self.expiry_date
    
    def is_valid(self):
        """Check if code is valid"""
        return self.verified and not self.is_expired()
    
    def calculate_lock_until(self):
        """Calculate remaining lock time"""
        if self.locked_until:
            time_remaining = self.locked_until - timezone.now()
            hours_remaining = time_remaining.total_seconds() / 3600
            duration = int(hours_remaining)
            
            if duration > 0:
                return f"Too many attempts. Please try again in {duration} hours."
        return None
    
    @staticmethod
    def generate_activation_code():
        """Generate 6-digit activation code"""
        return ''.join(random.choice(string.digits) for _ in range(6))

    @staticmethod
    def default_expiry_date():
        """Default expiry: 10 minutes from now"""
        return timezone.now() + timedelta(minutes=10)

    def regenerate(self):
        """Regenerate activation code"""
        self.code = self.generate_activation_code()
        self.expiry_date = self.default_expiry_date()
        self.count += 1
        self.verified = True
        self.updated_at = timezone.now()
        self.save()
        return self.code
    
    @staticmethod
    def generate_activation_email_message(code, company_name):
        """Generate email activation message"""
        return f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2c3e50;">Email Verification</h2>
                <p>Dear {company_name},</p>
                <p>Thank you for registering with My Order Fellow!</p>
                
                <div style="background-color: #f8f9fa; padding: 20px; border-radius: 5px; text-align: center; margin: 20px 0;">
                    <h1 style="color: #3498db; margin: 0; font-size: 36px; letter-spacing: 5px;">{code}</h1>
                    <p style="color: #7f8c8d; font-size: 14px;">This code will expire in 10 minutes</p>
                </div>
                
                <p>If you didn't request this, please ignore this email.</p>
                
                <hr style="border: none; border-top: 1px solid #ecf0f1; margin: 20px 0;">
                <p style="color: #7f8c8d; font-size: 12px;">
                    Best regards,<br>
                    My Order Fellow Team
                </p>
            </div>
        </body>
        </html>
        """
    
    @staticmethod
    def generate_reset_code_message(code):
        """Generate password reset email message"""
        return f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2c3e50;">Password Reset Request</h2>
                <p>Dear User,</p>
                <p>We have received a request to reset your password. To proceed with the password reset, please use the following code:</p>

                <div style="background-color: #f8f9fa; padding: 20px; border-radius: 5px; text-align: center; margin: 20px 0;">
                    <h1 style="color: #e74c3c; margin: 0; font-size: 36px; letter-spacing: 5px;">{code}</h1>
                    <p style="color: #7f8c8d; font-size: 14px;">This code will expire in 10 minutes</p>
                </div>

                <p>If you did not request this password reset, you can disregard this email.</p>

                <hr style="border: none; border-top: 1px solid #ecf0f1; margin: 20px 0;">
                <p style="color: #7f8c8d; font-size: 12px;">
                    Best regards,<br>
                    My Order Fellow Team
                </p>
            </div>
        </body>
        </html>
        """

    def verify_code(self, input_code):
        """
        Verify activation code with rate limiting.
        Raises ValueError if verification fails.
        """
        # Check if account is locked
        if self.locked_until and timezone.now() < self.locked_until:
            raise ValueError(self.calculate_lock_until())

        # Check if code has expired
        if self.is_expired():
            raise ValueError("Verification code has expired. Please request a new one.")

        # Check maximum attempts (lock after 5 failed attempts)
        if self.verification_attempts >= 5:
            self.locked_until = timezone.now() + timedelta(hours=1)
            self.save(update_fields=['locked_until'])
            raise ValueError("Too many failed attempts. Account locked for 1 hour.")

        # Verify the code
        if self.code != input_code:
            self.verification_attempts += 1
            self.save(update_fields=['verification_attempts'])
            remaining = 5 - self.verification_attempts
            raise ValueError(f"Invalid verification code. {remaining} attempts remaining.")

        # Success - mark as verified
        self.verified = True
        self.verification_attempts = 0
        self.locked_until = None
        self.save(update_fields=['verified', 'verification_attempts', 'locked_until'])
        return True

    def reset_lock(self):
        """Reset lock and verification attempts (admin action)"""
        self.locked_until = None
        self.verification_attempts = 0
        self.save(update_fields=['locked_until', 'verification_attempts'])

    def is_reset_code(self):
        """Check if this is a password reset code"""
        return not self.verified and self.count > 0

    def mark_as_used_for_reset(self):
        """Mark code as used for password reset"""
        self.verified = True
        self.save(update_fields=['verified'])
        