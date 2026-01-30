from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.core.validators import EmailValidator
from drf_spectacular.utils import extend_schema_field
from accounts.models import CompanyUser


class CompanyRegistrationSerializer(serializers.Serializer):
    """Serializer for company registration"""
    company_name = serializers.CharField(
        max_length=255,
        required=True,
        help_text="Official company name"
    )
    email = serializers.EmailField(
        required=True,
        validators=[EmailValidator()],
        help_text="Company business email"
    )
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        validators=[validate_password],
        help_text="Strong password (min 8 characters)"
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        help_text="Confirm password"
    )
    first_name = serializers.CharField(
        max_length=80,
        required=False,
        allow_blank=True,
        help_text="Contact person first name"
    )
    last_name = serializers.CharField(
        max_length=80,
        required=False,
        allow_blank=True,
        help_text="Contact person last name"
    )

    def validate(self, data):
        """Validate that passwords match"""
        if data.get('password') != data.get('password_confirm'):
            raise serializers.ValidationError({
                'password_confirm': 'Passwords do not match.'
            })
        return data


class EmailVerificationSerializer(serializers.Serializer):
    """Serializer for email verification"""
    email = serializers.EmailField(
        required=True,
        help_text="Registered email address"
    )
    code = serializers.CharField(
        max_length=6,
        min_length=6,
        required=True,
        help_text="6-digit verification code sent to email"
    )


class ResendVerificationSerializer(serializers.Serializer):
    """Serializer for resending verification code"""
    email = serializers.EmailField(
        required=True,
        help_text="Registered email address"
    )


class LoginSerializer(serializers.Serializer):
    """Serializer for user login"""
    email = serializers.EmailField(
        required=True,
        help_text="Registered email address"
    )
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        help_text="Account password"
    )


class LogoutSerializer(serializers.Serializer):
    """Serializer for logout"""
    refresh = serializers.CharField(
        required=True,
        help_text="Refresh token to blacklist"
    )


class PasswordChangeSerializer(serializers.Serializer):
    """Serializer for password change"""
    old_password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        help_text="Current password"
    )
    new_password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        validators=[validate_password],
        help_text="New password (min 8 characters)"
    )
    new_password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        help_text="Confirm new password"
    )

    def validate(self, data):
        """Validate that new passwords match"""
        if data.get('new_password') != data.get('new_password_confirm'):
            raise serializers.ValidationError({
                'new_password_confirm': 'Passwords do not match.'
            })
        return data


class PasswordResetRequestSerializer(serializers.Serializer):
    """Serializer for password reset request"""
    email = serializers.EmailField(
        required=True,
        help_text="Registered email address"
    )


class PasswordResetVerifySerializer(serializers.Serializer):
    """Serializer for verifying password reset code"""
    email = serializers.EmailField(
        required=True,
        help_text="Registered email address"
    )
    code = serializers.CharField(
        max_length=6,
        min_length=6,
        required=True,
        help_text="6-digit reset code sent to email"
    )


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Serializer for confirming password reset"""
    email = serializers.EmailField(
        required=True,
        help_text="Registered email address"
    )
    reset_token = serializers.CharField(
        required=True,
        help_text="Reset token from verification step"
    )
    new_password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        validators=[validate_password],
        help_text="New password (min 8 characters)"
    )
    new_password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        help_text="Confirm new password"
    )

    def validate(self, data):
        """Validate that passwords match"""
        if data.get('new_password') != data.get('new_password_confirm'):
            raise serializers.ValidationError({
                'new_password_confirm': 'Passwords do not match.'
            })
        return data


class ProfileUpdateSerializer(serializers.Serializer):
    """Serializer for updating user profile"""
    company_name = serializers.CharField(
        max_length=255,
        required=False,
        help_text="Official company name"
    )
    first_name = serializers.CharField(
        max_length=80,
        required=False,
        allow_blank=True,
        help_text="Contact person first name"
    )
    last_name = serializers.CharField(
        max_length=80,
        required=False,
        allow_blank=True,
        help_text="Contact person last name"
    )


class CompanyUserSerializer(serializers.ModelSerializer):
    """Serializer for company user output"""
    can_use_webhooks = serializers.SerializerMethodField()

    class Meta:
        model = CompanyUser
        fields = [
            'id', 'email', 'company_name', 'first_name', 'last_name',
            'is_kyc_submitted', 'is_kyc_approved', 'can_use_webhooks',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    @extend_schema_field(serializers.BooleanField)
    def get_can_use_webhooks(self, obj):
        return obj.can_use_webhooks()
    