from rest_framework.response import Response
from rest_framework import status


class CustomResponse(Response):
    """
    Custom response wrapper for consistent API responses.
    
    Usage:
        return CustomResponse(
            success=True,
            message="Operation successful",
            status_code=200,
            data={"key": "value"}
        )
    """
    
    def __init__(self, success, message, status_code=200, data=None, **kwargs):
        """
        Initialize custom response.
        
        Args:
            success (bool): Whether the operation was successful
            message (str): Response message
            status_code (int): HTTP status code
            data (dict): Response data (default: None)
            **kwargs: Additional arguments passed to Response
        """
        response_data = {
            'success': success,
            'message': message,
        }
        
        # Only include data key if data is provided
        if data is not None:
            response_data['data'] = data
        else:
            response_data['data'] = None
        
        # Call parent Response class with the formatted data
        super().__init__(data=response_data, status=status_code, **kwargs)


# Convenience helper functions (optional but recommended)
def success_response(message, data=None, status_code=200):
    """Return a successful response"""
    return CustomResponse(
        success=True,
        message=message,
        status_code=status_code,
        data=data
    )


def error_response(message, data=None, status_code=400):
    """Return an error response"""
    return CustomResponse(
        success=False,
        message=message,
        status_code=status_code,
        data=data
    )


def created_response(message, data=None):
    """Return a 201 Created response"""
    return CustomResponse(
        success=True,
        message=message,
        status_code=status.HTTP_201_CREATED,
        data=data
    )


def unauthorized_response(message="Authentication required"):
    """Return a 401 Unauthorized response"""
    return CustomResponse(
        success=False,
        message=message,
        status_code=status.HTTP_401_UNAUTHORIZED
    )


def forbidden_response(message="Permission denied"):
    """Return a 403 Forbidden response"""
    return CustomResponse(
        success=False,
        message=message,
        status_code=status.HTTP_403_FORBIDDEN
    )


def not_found_response(message="Resource not found"):
    """Return a 404 Not Found response"""
    return CustomResponse(
        success=False,
        message=message,
        status_code=status.HTTP_404_NOT_FOUND
    )


def validation_error_response(message, errors=None):
    """Return a 400 Bad Request response with validation errors"""
    return CustomResponse(
        success=False,
        message=message,
        status_code=status.HTTP_400_BAD_REQUEST,
        data={'errors': errors} if errors else None
    )
    