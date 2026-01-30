from rest_framework import permissions


class CanViewWebhookEvents(permissions.BasePermission):
    """
    Custom permission to allow users to view webhook events.
    Admins can view all events, company users can view their own.
    """

    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Admins can view all webhook events
        if request.user.user_type == 1:  # Admin user type
            return True

        # Company users can only view their own webhook events
        return obj.company == request.user


class CanManageWebhookConfigurations(permissions.BasePermission):
    """
    Custom permission to allow users to manage webhook configurations.
    Admins can manage all configurations, company users can manage their own.
    """

    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Admins can manage all webhook configurations
        if request.user.user_type == 1:  # Admin user type
            return True

        # Company users can only manage their own webhook configurations
        return obj.company == request.user


class IsWebhookOwnerOrAdmin(permissions.BasePermission):
    """
    Custom permission for webhook-related objects.
    Allows access to webhook owners or admins.
    """

    def has_object_permission(self, request, view, obj):
        # Admins have access to all webhooks
        if request.user.user_type == 1:
            return True

        # Check if the object has a company attribute
        if hasattr(obj, 'company'):
            return obj.company == request.user

        return False
    