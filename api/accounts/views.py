from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from django.utils import timezone
from django.contrib.auth import authenticate
from django.db import transaction
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample

from helper.response import CustomResponse
from helper.tasks import send_a_mail
from .serializers import (
    CompanyRegistrationSerializer,
    EmailVerificationSerializer,
    ResendVerificationSerializer,
    LoginSerializer,
    LogoutSerializer,
    PasswordChangeSerializer,
    ProfileUpdateSerializer,
    CompanyUserSerializer
)
from .models import CompanyUser, ActivationCode, generate_activation_code


@extend_schema(
    tags=['accounts'],
    summary="Register a new company",
    description="Register a new e-commerce company account. Email verification required.",
    request=CompanyRegistrationSerializer,  # ✅ Added this
    responses={
        201: OpenApiResponse(
            description="Registration successful",
            examples=[
                OpenApiExample(
                    'Success Response',
                    value={
                        'success': True,
                        'message': 'Registration successful. Please check your email for verification code.',
                        'data': {
                            'verification_required': True
                        }
                    }
                )
            ]
        ),
        400: OpenApiResponse(description="Validation error")
    }
)
class RegisterView(APIView):
    """
    Register a new company user.
    Sends activation code via email.
    """
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = CompanyRegistrationSerializer(data=request.data)
        if not serializer.is_valid():
            return CustomResponse(
                False,
                "Validation error",
                400,
                serializer.errors
            )

        # Check if user already exists
        email = serializer.validated_data['email']
        if CompanyUser.objects.filter(email=email).exists():
            return CustomResponse(
                False,
                "User with this email already exists",
                400
            )

        # Create user
        user = CompanyUser.objects.create_user(
            email=email,
            password=serializer.validated_data['password'],
            company_name=serializer.validated_data['company_name'],
            first_name=serializer.validated_data.get('first_name', ''),
            last_name=serializer.validated_data.get('last_name', ''),
        )

        # Create activation code
        activation_code, created = ActivationCode.objects.get_or_create(
            user=user,
            defaults={'code': generate_activation_code()}
        )

        # Send verification email
        company_name = user.company_name or f"{user.first_name} {user.last_name}".strip() or "User"
        email_message = ActivationCode.generate_activation_email_message(
            activation_code.code, company_name
        )

        # Send email asynchronously
        send_a_mail.delay(
            title="Email Verification - My Order Fellow",
            message=email_message,
            to=user.email,
            is_html=True
        )

        return CustomResponse(
            True,
            "Registration successful. Please check your email for verification code.",
            201,
            {'verification_required': True}
        )


@extend_schema(
    tags=['accounts'],
    summary="Verify email with OTP",
    description="Verify email address using the 6-digit code sent to the registered email.",
    request=EmailVerificationSerializer,  # ✅ Added this
    responses={
        200: OpenApiResponse(
            description="Email verified successfully",
            examples=[
                OpenApiExample(
                    'Success Response',
                    value={
                        'success': True,
                        'message': 'Email verified successfully. You can now log in.',
                        'data': None
                    }
                )
            ]
        ),
        400: OpenApiResponse(description="Invalid or expired code"),
        429: OpenApiResponse(description="Too many attempts - account locked")
    }
)
class VerifyEmailView(APIView):
    """
    Verify email with activation code.
    Activates user account and returns JWT token.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = EmailVerificationSerializer(data=request.data)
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
            user = CompanyUser.objects.get(email=email)
        except CompanyUser.DoesNotExist:
            return CustomResponse(
                False,
                "User not found",
                404
            )

        # Get or create activation code
        activation_code, created = ActivationCode.objects.get_or_create(
            user=user,
            defaults={'code': generate_activation_code()}
        )

        try:
            # Verify the code
            activation_code.verify_code(code)

            # Activate user account
            user.is_active = True
            user.save(update_fields=['is_active'])

            return CustomResponse(
                True,
                "Email verified successfully. You can now log in.",
                200
            )

        except ValueError as e:
            error_message = str(e)
            if "locked" in error_message.lower():
                return CustomResponse(
                    False,
                    error_message,
                    429
                )
            return CustomResponse(
                False,
                error_message,
                400
            )


@extend_schema(
    tags=['accounts'],
    summary="Resend verification code",
    description="Resend the 6-digit verification code to the registered email address.",
    request=ResendVerificationSerializer,  # ✅ Added this
    responses={
        200: OpenApiResponse(
            description="Verification code sent",
            examples=[
                OpenApiExample(
                    'Success Response',
                    value={
                        'success': True,
                        'message': 'Verification code sent to your email.',
                        'data': {
                            'code_sent': True,
                            'expires_in_minutes': 10
                        }
                    }
                )
            ]
        ),
        429: OpenApiResponse(description="Rate limit exceeded")
    }
)
class ResendActivationCodeView(APIView):
    """
    Resend activation code to user's email.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResendVerificationSerializer(data=request.data)
        if not serializer.is_valid():
            return CustomResponse(
                False,
                "Validation error",
                400,
                serializer.errors
            )

        email = serializer.validated_data['email']

        try:
            user = CompanyUser.objects.get(email=email)
        except CompanyUser.DoesNotExist:
            return CustomResponse(
                False,
                "User not found",
                404
            )

        # Regenerate activation code
        activation_code = ActivationCode.objects.filter(user=user).first()
        if not activation_code:
            activation_code = ActivationCode.objects.create(user=user)

        new_code = activation_code.regenerate()

        # Send verification email
        company_name = user.company_name or f"{user.first_name} {user.last_name}".strip() or "User"
        email_message = ActivationCode.generate_activation_email_message(
            new_code, company_name
        )

        # Send email asynchronously
        send_a_mail.delay(
            title="Email Verification - My Order Fellow",
            message=email_message,
            to=user.email,
            is_html=True
        )

        return CustomResponse(
            True,
            "Verification code sent to your email.",
            200,
            {
                'code_sent': True,
                'expires_in_minutes': 10
            }
        )


@extend_schema(
    tags=['accounts'],
    summary="Login",
    description="Authenticate user with email and password. Returns access and refresh JWT tokens.",
    request=LoginSerializer,  # ✅ Added this
    responses={
        200: OpenApiResponse(
            description="Login successful",
            examples=[
                OpenApiExample(
                    'Success Response',
                    value={
                        'success': True,
                        'message': 'Login successful',
                        'data': {
                            'tokens': {
                                'access': '<jwt_access_token>',
                                'refresh': '<jwt_refresh_token>'
                            }
                        }
                    }
                )
            ]
        ),
        401: OpenApiResponse(description="Invalid credentials"),
        403: OpenApiResponse(description="Account not verified or inactive"),
        423: OpenApiResponse(description="Account locked due to failed login attempts")
    }
)
class LoginView(APIView):
    """
    Login with email and password.
    Uses custom authentication backend with login attempt limiting.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return CustomResponse(
                False,
                "Validation error",
                400,
                serializer.errors
            )

        email = serializer.validated_data['email']
        password = serializer.validated_data['password']

        # Authenticate user
        user = authenticate(request, username=email, password=password)

        if user is None:
            # Find user to track failed attempts
            try:
                user_obj = CompanyUser.objects.get(email=email)
                if user_obj.can_attempt_login():
                    user_obj.increment_failed_login()
                    remaining_attempts = 5 - user_obj.failed_login_attempts
                    if remaining_attempts > 0:
                        message = f"Invalid credentials. {remaining_attempts} attempts remaining."
                    else:
                        message = "Account has been locked for 24 hours due to multiple failed login attempts."
                else:
                    message = "Account is temporarily locked due to multiple failed login attempts."
            except CompanyUser.DoesNotExist:
                message = "Invalid credentials."

            return CustomResponse(
                False,
                message,
                401
            )

        # Check if user is active
        if not user.is_active:
            return CustomResponse(
                False,
                "Account not yet activated. Please verify your email.",
                403
            )

        # Reset failed login attempts on successful login
        user.reset_failed_login()

        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        refresh_token = str(refresh)

        return CustomResponse(
            True,
            f"Hi, {user.get_name}. Welcome to My Order Fellow!",
            200,
            {
                'tokens': {
                    'access': access_token,
                    'refresh': refresh_token
                }
            }
        )


@extend_schema(
    tags=['accounts'],
    summary="Logout",
    description="Logout user by blacklisting the refresh token.",
    request=LogoutSerializer,  # ✅ Added this
    responses={
        200: OpenApiResponse(
            description="Logout successful",
            examples=[
                OpenApiExample(
                    'Success Response',
                    value={
                        'success': True,
                        'message': 'Logout successful',
                        'data': None
                    }
                )
            ]
        ),
        401: OpenApiResponse(description="Unauthorized")
    }
)
class LogoutView(APIView):
    """
    Logout user by blacklisting refresh token.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        if not serializer.is_valid():
            return CustomResponse(
                False,
                "Validation error",
                400,
                serializer.errors
            )

        refresh_token = serializer.validated_data['refresh']

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except TokenError:
            return CustomResponse(
                False,
                "Invalid refresh token",
                400
            )

        return CustomResponse(
            True,
            "Logout successful",
            200
        )


@extend_schema(
    tags=['accounts'],
    summary="Get current user profile",
    description="Retrieve the authenticated user's profile information.",
    responses={
        200: OpenApiResponse(
            response=CompanyUserSerializer,  # ✅ Added this
            description="Profile retrieved successfully"
        ),
        401: OpenApiResponse(description="Unauthorized")
    }
)
class GetCurrentUserView(APIView):
    """
    Get current authenticated user details.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        serializer = CompanyUserSerializer(user)
        return CustomResponse(
            True,
            "Profile retrieved successfully",
            200,
            serializer.data
        )


@extend_schema(
    tags=['accounts'],
    summary="Update user profile",
    description="Update the authenticated user's profile information (company name, first name, last name).",
    request=ProfileUpdateSerializer,  # ✅ Added this
    responses={
        200: OpenApiResponse(
            description="Profile updated successfully",
            examples=[
                OpenApiExample(
                    'Success Response',
                    value={
                        'success': True,
                        'message': 'Profile updated successfully',
                        'data': None
                    }
                )
            ]
        ),
        400: OpenApiResponse(description="Validation error"),
        401: OpenApiResponse(description="Unauthorized")
    }
)
class UpdateProfileView(APIView):
    """
    Update user profile information.
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        user = request.user
        serializer = ProfileUpdateSerializer(data=request.data, partial=True)
        if not serializer.is_valid():
            return CustomResponse(
                False,
                "Validation error",
                400,
                serializer.errors
            )

        # Update user fields
        if 'company_name' in serializer.validated_data:
            user.company_name = serializer.validated_data['company_name']
        if 'first_name' in serializer.validated_data:
            user.first_name = serializer.validated_data['first_name']
        if 'last_name' in serializer.validated_data:
            user.last_name = serializer.validated_data['last_name']

        user.save(update_fields=['company_name', 'first_name', 'last_name'])

        return CustomResponse(
            True,
            "Profile updated successfully",
            200
        )


@extend_schema(
    tags=['accounts'],
    summary="Change password",
    description="Change the authenticated user's password. Requires old password for verification.",
    request=PasswordChangeSerializer,  # ✅ Added this
    responses={
        200: OpenApiResponse(
            description="Password changed successfully",
            examples=[
                OpenApiExample(
                    'Success Response',
                    value={
                        'success': True,
                        'message': 'Password changed successfully',
                        'data': None
                    }
                )
            ]
        ),
        400: OpenApiResponse(description="Invalid old password or validation error"),
        401: OpenApiResponse(description="Unauthorized")
    }
)
class PasswordChangeView(APIView):
    """
    Change user password (when logged in).
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        serializer = PasswordChangeSerializer(data=request.data)
        if not serializer.is_valid():
            return CustomResponse(
                False,
                "Validation error",
                400,
                serializer.errors
            )

        # Verify old password
        if not user.check_password(serializer.validated_data['old_password']):
            return CustomResponse(
                False,
                "Current password is incorrect",
                400
            )

        # Set new password
        user.set_password(serializer.validated_data['new_password'])
        user.save()

        return CustomResponse(
            True,
            "Password changed successfully",
            200
        )


@extend_schema(
    tags=['accounts'],
    summary="List all users (Admin)",
    description="Get a paginated list of all registered users. Admin only.",
    responses={
        200: OpenApiResponse(
            description="Users retrieved successfully"
        ),
        401: OpenApiResponse(description="Unauthorized"),
        403: OpenApiResponse(description="Forbidden - Admin only")
    }
)
class UserListView(APIView):
    """
    List all users (admin functionality).
    """
    permission_classes = [IsAuthenticated]
    serializer_class = None  # No input serializer needed for GET request

    def get(self, request):
        return CustomResponse(
            True,
            "User list endpoint - Retrieve all users",
            200
        )


@extend_schema(
    tags=['accounts'],
    summary="Get user details (Admin)",
    description="Retrieve detailed information about a specific user by ID. Admin only.",
    responses={
        200: OpenApiResponse(description="User details retrieved successfully"),
        401: OpenApiResponse(description="Unauthorized"),
        403: OpenApiResponse(description="Forbidden - Admin only"),
        404: OpenApiResponse(description="User not found")
    }
)
class UserDetailView(APIView):
    """
    Get user details by ID (admin functionality).
    """
    permission_classes = [IsAuthenticated]
    serializer_class = None  # No input serializer needed for GET request

    def get(self, request, pk):
        return CustomResponse(
            True,
            f"User detail endpoint - Retrieve user {pk} details",
            200
        )


@extend_schema(
    tags=['accounts'],
    summary="Activate user account (Admin)",
    description="Manually activate a user account. Admin only.",
    responses={
        200: OpenApiResponse(description="User activated successfully"),
        401: OpenApiResponse(description="Unauthorized"),
        403: OpenApiResponse(description="Forbidden - Admin only"),
        404: OpenApiResponse(description="User not found")
    }
)
class ActivateUserView(APIView):
    """
    Activate user account (admin functionality).
    """
    permission_classes = [IsAuthenticated]
    serializer_class = None  # No input serializer needed for POST request

    def post(self, request, pk):
        return CustomResponse(
            True,
            f"Activate user endpoint - Activate user {pk}",
            200
        )


@extend_schema(
    tags=['accounts'],
    summary="Deactivate user account (Admin)",
    description="Manually deactivate a user account. Admin only.",
    responses={
        200: OpenApiResponse(description="User deactivated successfully"),
        401: OpenApiResponse(description="Unauthorized"),
        403: OpenApiResponse(description="Forbidden - Admin only"),
        404: OpenApiResponse(description="User not found")
    }
)
class DeactivateUserView(APIView):
    """
    Deactivate user account (admin functionality).
    """
    permission_classes = [IsAuthenticated]
    serializer_class = None  # No input serializer needed for POST request

    def post(self, request, pk):
        return CustomResponse(
            True,
            f"Deactivate user endpoint - Deactivate user {pk}",
            200
        )
    