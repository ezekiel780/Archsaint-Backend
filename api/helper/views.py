from rest_framework_simplejwt.tokens import RefreshToken


def generate_token_for(user, request=None):


    refresh = RefreshToken.for_user(user)

    # Add custom claims if needed
    refresh['user_id'] = user.id
    refresh['email'] = user.email
    refresh['user_type'] = user.user_type

    return refresh


def generate_login_data_for(user, token):
    """
    Generate login response data with user info and tokens.

    Args:
        user: User instance
        token: JWT token object

    Returns:
        dict: Login data dictionary
    """
    return {
        'user': {
            'id': user.id,
            'email': user.email,
            'company_name': user.company_name,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'is_active': user.is_active,
            'is_kyc_submitted': user.is_kyc_submitted,
            'is_kyc_approved': user.is_kyc_approved,
            'user_type': user.user_type,
            'role': user.role,
            'full_name': user.get_name,
        },
        'tokens': {
            'refresh': str(token),
            'access': str(token.access_token),
        }
    }
