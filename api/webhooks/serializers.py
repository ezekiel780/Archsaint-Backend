from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field
from .models import WebhookEvent, WebhookConfiguration


class WebhookEventSerializer(serializers.ModelSerializer):
    """Serializer for WebhookEvent model"""

    company_name = serializers.CharField(source='company.company_name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = WebhookEvent
        fields = [
            'id', 'company', 'company_name', 'event_type', 'platform',
            'status', 'status_display', 'processing_attempts', 'error_message',
            'received_at', 'processed_at', 'created_at'
        ]
        read_only_fields = ['id', 'processing_attempts', 'received_at', 'processed_at', 'created_at']


class WebhookEventDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for WebhookEvent with full data"""

    company_name = serializers.CharField(source='company.company_name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = WebhookEvent
        fields = [
            'id', 'company', 'company_name', 'event_type', 'platform',
            'headers', 'payload', 'signature', 'status', 'status_display',
            'processing_attempts', 'last_attempt_at', 'error_message',
            'processed_data', 'created_objects', 'ip_address', 'user_agent',
            'received_at', 'processed_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'received_at', 'processed_at', 'created_at', 'updated_at']


class WebhookConfigurationSerializer(serializers.ModelSerializer):
    """Serializer for WebhookConfiguration model"""

    company_name = serializers.CharField(source='company.company_name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_name', read_only=True)
    webhook_url_full = serializers.SerializerMethodField()

    class Meta:
        model = WebhookConfiguration
        fields = [
            'id', 'company', 'company_name', 'platform', 'webhook_url',
            'webhook_url_full', 'subscribed_events', 'is_active',
            'max_retry_attempts', 'retry_delay_minutes', 'created_by',
            'created_by_name', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'webhook_url_full', 'created_at', 'updated_at']

    @extend_schema_field(serializers.CharField())
    def get_webhook_url_full(self, obj):
        """Return the full webhook URL"""
        return obj.get_webhook_url()


class WebhookConfigurationCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating WebhookConfiguration"""

    class Meta:
        model = WebhookConfiguration
        fields = [
            'company', 'platform', 'webhook_url', 'secret_key',
            'subscribed_events', 'is_active', 'max_retry_attempts',
            'retry_delay_minutes'
        ]

    def create(self, validated_data):
        """Create webhook configuration with created_by from request"""
        request = self.context.get('request')
        if request and request.user:
            validated_data['created_by'] = request.user
        return super().create(validated_data)
    