from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.utils import timezone
from django.shortcuts import get_object_or_404
from datetime import datetime, timedelta
import pytz
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample

from accounts.models import CompanyUser, ActivationCode, generate_activation_code
from helper.response import CustomResponse
from helper.tasks import send_a_mail
from .serializers import (
    PasswordResetRequestSerializer,
    PasswordResetVerifySerializer,
    PasswordResetConfirmSerializer
)


@extend_schema(
    tags=['accounts'],
    summary="Request password reset",
    description="Request a password reset code to be sent to the registered email address.",
    request=PasswordResetRequestSerializer,
    responses={
        200: OpenApiResponse(
            description="Reset code sent successfully",
            examples=[
                OpenApiExample(
                    'Success Response',
                    value={
                        'success': True,
                        'message': 'If an account with this email exists, a password reset code has been sent.',
                        'data': None
                    }
                )
            ]
        ),
        400: OpenApiResponse(description="Validation error")
    }
)
class PasswordResetRequestView(APIView):
    """
    Request password reset token.
    Sends 6-digit code to user's email.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return CustomResponse(
                False,
                "Validation error",
                400,
                serializer.errors
            )

        email = serializer.validated_data['email']

        try:
            user = CompanyUser.objects.get(email=email, is_active=True)
        except CompanyUser.DoesNotExist:
            # Don't reveal if user exists or not for security
            return CustomResponse(
                True,
                "If an account with this email exists, a password reset code has been sent.",
                200
            )

        # Create or update activation code for password reset
        activation_code, created = ActivationCode.objects.get_or_create(
            user=user,
            defaults={'code': generate_activation_code()}
        )

        # Mark as reset code and regenerate
        activation_code.verified = False
        activation_code.count += 1
        activation_code.code = generate_activation_code()
        activation_code.expiry_date = timezone.now() + timedelta(minutes=10)
        activation_code.save()

        # Send password reset email
        company_name = user.company_name or f"{user.first_name} {user.last_name}".strip() or "User"
        email_message = ActivationCode.generate_reset_code_message(
            activation_code.code
        )

        # Send email asynchronously
        send_a_mail.delay(
            title="Password Reset - My Order Fellow",
            message=email_message,
            to=user.email,
            is_html=True
        )

        return CustomResponse(
            True,
            "If an account with this email exists, a password reset code has been sent.",
            200
        )


@extend_schema(
    tags=['accounts'],
    summary="Verify password reset code",
    description="Verify the password reset code and return a temporary reset token.",
    request=PasswordResetVerifySerializer,
    responses={
        200: OpenApiResponse(
            description="Reset code verified successfully",
            examples=[
                OpenApiExample(
                    'Success Response',
                    value={
                        'success': True,
                        'message': 'Reset code verified successfully',
                        'data': {
                            'reset_token': '<temporary_jwt_token>',
                            'expires_in_minutes': 5
                        }
                    }
                )
            ]
        ),
        400: OpenApiResponse(description="Invalid or expired code")
    }
)
class PasswordResetVerifyView(APIView):
    """
    Validate password reset token.
    Returns JWT token if code is valid.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        from rest_framework_simplejwt.tokens import RefreshToken

        serializer = PasswordResetVerifySerializer(data=request.data)
        if not serializer.is_valid():
            return CustomResponse(
                False,
                "Validation error",
                400,
                serializer.errors
            )

        email = serializer.validated_data['email']
        code = serializer.validated_data['code']

        try:
            user = CompanyUser.objects.get(email=email, is_active=True)
        except CompanyUser.DoesNotExist:
            return CustomResponse(
                False,
                "Invalid reset code or email",
                400
            )

        try:
            activation_code = ActivationCode.objects.get(user=user)
        except ActivationCode.DoesNotExist:
            return CustomResponse(
                False,
                "No password reset request found",
                400
            )

        # Check if this is a reset code and verify it
        if activation_code.verified or activation_code.code != code:
            return CustomResponse(
                False,
                "Invalid or expired reset code",
                400
            )

        if activation_code.is_expired():
            return CustomResponse(
                False,
                "Reset code has expired. Please request a new one.",
                400
            )

        # Mark code as used for reset (creates a temporary verified state)
        activation_code.mark_as_used_for_reset()

        # Generate temporary JWT token for password reset (short-lived)
        refresh = RefreshToken.for_user(user)
        # Make access token short-lived for password reset (5 minutes)
        refresh.set_exp(lifetime=timedelta(minutes=5))
        access_token = str(refresh.access_token)

        return CustomResponse(
            True,
            "Reset code verified successfully",
            200,
            {
                'reset_token': access_token,
                'expires_in_minutes': 5
            }
        )


@extend_schema(
    tags=['accounts'],
    summary="Confirm password reset",
    description="Set a new password using the temporary reset token obtained from verification.",
    request=PasswordResetConfirmSerializer,
    responses={
        200: OpenApiResponse(
            description="Password reset successfully",
            examples=[
                OpenApiExample(
                    'Success Response',
                    value={
                        'success': True,
                        'message': 'Password reset successfully. You can now log in with your new password.',
                        'data': None
                    }
                )
            ]
        ),
        400: OpenApiResponse(description="Validation error or verification required"),
        401: OpenApiResponse(description="Unauthorized - Invalid reset token")
    }
)
class PasswordResetConfirmView(APIView):
    """
    Confirm password reset with new password.
    Requires valid JWT token from validate step.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        if not serializer.is_valid():
            return CustomResponse(
                False,
                "Validation error",
                400,
                serializer.errors
            )

        user = request.user

        # Check if user has a recent password reset verification
        try:
            activation_code = ActivationCode.objects.get(user=user)
            if not activation_code.verified:
                return CustomResponse(
                    False,
                    "Password reset verification required",
                    400
                )
        except ActivationCode.DoesNotExist:
            return CustomResponse(
                False,
                "No password reset verification found",
                400
            )

        # Set new password
        user.set_password(serializer.validated_data['new_password'])
        user.save()

        # Clean up the activation code
        activation_code.delete()

        return CustomResponse(
            True,
            "Password reset successfully. You can now log in with your new password.",
            200
        )
    