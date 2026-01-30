from rest_framework import permissions


class IsKYCOwner(permissions.BasePermission):
    """
    Custom permission to only allow owners of a KYC document to view/edit it.
    """

    def has_object_permission(self, request, view, obj):
        # Only the owner of the KYC document can view/edit it
        return obj.user == request.user


class IsAdminOrKYCOwner(permissions.BasePermission):
    """
    Custom permission to allow admins to access any KYC document,
    or owners to access their own KYC document.
    """

    def has_object_permission(self, request, view, obj):
        # Admins can access any KYC document
        if request.user.user_type == 1:  # Assuming 1 is admin user type
            return True

        # Users can only access their own KYC document
        return obj.user == request.user


class CanReviewKYC(permissions.BasePermission):
    """
    Custom permission to only allow admin users to review KYC documents.
    """

    def has_permission(self, request, view):
        # Only admin users can review KYC documents
        return request.user.is_authenticated and request.user.user_type == 1

    def has_object_permission(self, request, view, obj):
        # Only admin users can review specific KYC documents
        return request.user.is_authenticated and request.user.user_type == 1


class CanSubmitKYC(permissions.BasePermission):
    """
    Custom permission to allow authenticated company users to submit KYC.
    """

    def has_permission(self, request, view):
        # Only authenticated company users can submit KYC
        return request.user.is_authenticated and request.user.user_type == 2  # Assuming 2 is company user type

    def has_object_permission(self, request, view, obj):
        # Company users can only access their own KYC submissions
        return obj.user == request.user


class CanViewAllKYC(permissions.BasePermission):
    """
    Custom permission to allow admin users to view all KYC documents.
    """

    def has_permission(self, request, view):
        # Only admin users can view all KYC documents
        return request.user.is_authenticated and request.user.user_type == 1


class IsAdminUser(permissions.BasePermission):
    """
    Custom permission to only allow admin users.
    """

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.user_type == 1

    def has_object_permission(self, request, view, obj):
        return request.user.is_authenticated and request.user.user_type == 1
    