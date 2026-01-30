from django.utils import timezone
from django.contrib.auth import get_user_model


def authenticate(username=None, password=None):
    """
    Custom authentication backend using email instead of username.
    Implements login attempt limiting (5 failed attempts = 24 hour lockout).
    """
    msg = "Invalid credentials."
    UserModel = get_user_model()
    
    # Try to find user by email
    try:
        user = UserModel.objects.get(email=username)
    except UserModel.DoesNotExist:
        return None, msg
    
    # Check if account is active
    if not user.is_active:
        return None, "Account not yet activated. Please verify your email."
    
    # Check if account is locked due to failed login attempts
    if user.failed_login_attempts >= 5 and user.last_failed_login_attempt is not None:
        elapsed_time = timezone.now() - user.last_failed_login_attempt
        
        # Check if 24 hours have passed since last failed attempt
        if elapsed_time.total_seconds() >= 24 * 60 * 60:
            # Reset failed login attempts
            user.failed_login_attempts = 0
            user.login_limit = False
        else:
            # Account still locked
            user.login_limit = True
            msg = "Account has been disabled for 24 hours due to multiple failed login attempts."
            user.save()
            return None, msg
    
    # Verify password
    if user.check_password(password):
        # Successful login - reset failed attempts
        user.failed_login_attempts = 0
        user.login_limit = False
        user.save()
        return user, f"Hi, {user.get_name}. Welcome to My Order Fellow!"
    else:
        # Failed login - increment counter
        user.failed_login_attempts += 1
        user.last_failed_login_attempt = timezone.now()
        
        remaining_attempts = 5 - user.failed_login_attempts
        if remaining_attempts > 0:
            msg = f"Invalid credentials. {remaining_attempts} attempts remaining."
        else:
            msg = "Account has been locked for 24 hours due to multiple failed login attempts."
            user.login_limit = True
        
        user.save()
        return None, msg
      
      