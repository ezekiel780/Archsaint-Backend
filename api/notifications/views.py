from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from .models import NotificationTemplate, NotificationPreference, NotificationLog
from .serializers import (
    NotificationTemplateSerializer,
    NotificationPreferenceSerializer,
    NotificationLogSerializer,
    NotificationTemplateTestSerializer
)
from .services import NotificationService


class NotificationTemplateViewSet(viewsets.ModelViewSet):
    """ViewSet for managing notification templates"""

    serializer_class = NotificationTemplateSerializer
    permission_classes = [IsAuthenticated]
    queryset = NotificationTemplate.objects.all()

    def get_queryset(self):
        """Filter templates based on user permissions"""
        queryset = NotificationTemplate.objects.all()

        # Filter by event type if provided
        event = self.request.query_params.get('event')
        if event:
            queryset = queryset.filter(event=event)

        # Filter by notification type if provided
        notification_type = self.request.query_params.get('type')
        if notification_type:
            queryset = queryset.filter(notification_type=notification_type)

        # Filter by active status if provided
        is_active = self.request.query_params.get('active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')

        return queryset.order_by('event', 'notification_type')

    @action(detail=True, methods=['post'])
    def test(self, request, pk=None):
        """Test a notification template with sample context"""
        template = self.get_object()
        serializer = NotificationTemplateTestSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        context = serializer.validated_data['context']

        # Render the template
        try:
            rendered_message = template.render_message(context)
            rendered_subject = template.render_subject(context)

            return Response({
                'template_id': str(template.id),
                'template_name': template.name,
                'rendered_subject': rendered_subject,
                'rendered_message': rendered_message,
                'context_used': context
            })
        except Exception as e:
            return Response(
                {'error': f'Template rendering failed: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )


class NotificationPreferenceViewSet(viewsets.ModelViewSet):
    """ViewSet for managing notification preferences"""

    serializer_class = NotificationPreferenceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filter preferences by company"""
        queryset = NotificationPreference.objects.select_related('company')

        # Company users can only see their own preferences
        if self.request.user.user_type != 1:  # Not admin
            queryset = queryset.filter(company=self.request.user)
        else:
            # Admins can see all preferences
            company_id = self.request.query_params.get('company')
            if company_id:
                queryset = queryset.filter(company_id=company_id)

        return queryset

    def perform_create(self, serializer):
        """Set the company to the current user if not admin"""
        if self.request.user.user_type != 1:  # Not admin
            serializer.save(company=self.request.user)
        else:
            serializer.save()

    @action(detail=True, methods=['post'])
    def reset(self, request, pk=None):
        """Reset preferences to default values"""
        preference = self.get_object()

        # Check permissions
        if request.user.user_type != 1 and preference.company != request.user:
            return Response(
                {'error': 'You can only reset your own preferences'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Reset to default preferences
        preference.preferences = preference.get_default_preferences()
        preference.save()

        serializer = self.get_serializer(preference)
        return Response(serializer.data)


class NotificationLogViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing notification logs"""

    serializer_class = NotificationLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filter logs based on user permissions and query parameters"""
        queryset = NotificationLog.objects.select_related(
            'company', 'order', 'template'
        )

        # Company users can only see their own logs
        if self.request.user.user_type != 1:  # Not admin
            queryset = queryset.filter(company=self.request.user)

        # Filter by event type
        event = self.request.query_params.get('event')
        if event:
            queryset = queryset.filter(event=event)

        # Filter by notification type
        notification_type = self.request.query_params.get('type')
        if notification_type:
            queryset = queryset.filter(notification_type=notification_type)

        # Filter by status
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        # Filter by date range
        start_date = self.request.query_params.get('start_date')
        if start_date:
            queryset = queryset.filter(created_at__date__gte=start_date)

        end_date = self.request.query_params.get('end_date')
        if end_date:
            queryset = queryset.filter(created_at__date__lte=end_date)

        # Filter by order
        order_id = self.request.query_params.get('order')
        if order_id:
            queryset = queryset.filter(order_id=order_id)

        return queryset.order_by('-created_at')

    @action(detail=True, methods=['post'])
    def retry(self, request, pk=None):
        """Retry sending a failed notification"""
        notification_log = self.get_object()

        # Check permissions
        if request.user.user_type != 1 and notification_log.company != request.user:
            return Response(
                {'error': 'You can only retry your own notifications'},
                status=status.HTTP_403_FORBIDDEN
            )

        if not notification_log.can_retry():
            return Response(
                {'error': 'Notification cannot be retried'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Retry the notification
        try:
            service = NotificationService()
            success = service.retry_notification(notification_log)

            if success:
                return Response({'status': 'Notification retry queued'})
            else:
                return Response(
                    {'error': 'Failed to queue notification retry'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        except Exception as e:
            return Response(
                {'error': f'Retry failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        