from rest_framework import serializers
from .models import NotificationTemplate, NotificationPreference, NotificationLog


class NotificationTemplateSerializer(serializers.ModelSerializer):
    """Serializer for NotificationTemplate model"""

    event_display = serializers.CharField(source='get_event_display', read_only=True)
    notification_type_display = serializers.CharField(source='get_notification_type_display', read_only=True)

    class Meta:
        model = NotificationTemplate
        fields = [
            'id', 'name', 'event', 'event_display', 'notification_type',
            'notification_type_display', 'subject', 'message', 'is_html',
            'variables', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    """Serializer for NotificationPreference model"""

    company_name = serializers.CharField(source='company.company_name', read_only=True)

    class Meta:
        model = NotificationPreference
        fields = [
            'id', 'company', 'company_name', 'preferences', 'email_enabled',
            'sms_enabled', 'sms_phone', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class NotificationLogSerializer(serializers.ModelSerializer):
    """Serializer for NotificationLog model"""

    company_name = serializers.CharField(source='company.company_name', read_only=True)
    event_display = serializers.CharField(source='get_event_display', read_only=True)
    notification_type_display = serializers.CharField(source='get_notification_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    order_id = serializers.UUIDField(source='order.id', read_only=True)
    template_name = serializers.CharField(source='template.name', read_only=True)

    class Meta:
        model = NotificationLog
        fields = [
            'id', 'company', 'company_name', 'order', 'order_id', 'template',
            'template_name', 'event', 'event_display', 'notification_type',
            'notification_type_display', 'recipient', 'subject', 'message',
            'status', 'status_display', 'external_id', 'error_message',
            'retry_count', 'context_data', 'sent_at', 'delivered_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'sent_at', 'delivered_at', 'created_at', 'updated_at'
        ]


class NotificationTemplateTestSerializer(serializers.Serializer):
    """Serializer for testing notification templates"""

    context = serializers.JSONField(help_text="Context variables for template rendering")

    def validate_context(self, value):
        """Validate that context is a dictionary"""
        if not isinstance(value, dict):
            raise serializers.ValidationError("Context must be a dictionary")
        return value
    