from rest_framework import serializers
from .models import KYCDocument, KYCReviewHistory, KYCStatus


class KYCDocumentSerializer(serializers.ModelSerializer):
    """Serializer for KYC document submission"""
    contact_person_name = serializers.CharField(max_length=255, required=True)
    contact_person_phone = serializers.CharField(max_length=20, required=True)
    contact_person_email = serializers.EmailField(required=True)
    contact_person_position = serializers.CharField(max_length=100, required=False, allow_blank=True)

    business_registration_number = serializers.CharField(max_length=100, required=True)
    business_address = serializers.CharField(required=True)
    business_type = serializers.CharField(max_length=50, required=False, allow_blank=True)

    class Meta:
        model = KYCDocument
        fields = [
            'id', 'business_registration_number', 'business_address', 'business_type',
            'contact_person_name', 'contact_person_phone', 'contact_person_email',
            'contact_person_position', 'status', 'submitted_at', 'reviewed_at',
            'rejection_reason', 'admin_notes'
        ]
        read_only_fields = ['id', 'status', 'submitted_at', 'reviewed_at', 'rejection_reason', 'admin_notes']

    def create(self, validated_data):
        # Get the current user
        user = self.context['request'].user

        # Check if user already has a KYC submission
        if hasattr(user, 'kyc_document'):
            if user.kyc_document.can_be_edited():
                # Update existing submission
                for attr, value in validated_data.items():
                    setattr(user.kyc_document, attr, value)
                user.kyc_document.status = KYCStatus.PENDING
                user.kyc_document.submitted_at = serializers.timezone.now()
                user.kyc_document.save()
                return user.kyc_document
            else:
                raise serializers.ValidationError("You already have an active KYC submission.")

        # Create new KYC submission
        validated_data['user'] = user
        return super().create(validated_data)


class KYCStatusUpdateSerializer(serializers.Serializer):
    """Serializer for admin KYC status updates"""
    action = serializers.ChoiceField(choices=['approve', 'reject', 'request_resubmission'])
    reason = serializers.CharField(required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate(self, data):
        action = data.get('action')
        reason = data.get('reason', '')

        if action in ['reject', 'request_resubmission'] and not reason.strip():
            raise serializers.ValidationError("Reason is required for rejection or resubmission requests.")

        return data


class KYCReviewHistorySerializer(serializers.ModelSerializer):
    """Serializer for KYC review history"""
    reviewer_name = serializers.CharField(source='reviewer.get_name', read_only=True)
    reviewer_email = serializers.CharField(source='reviewer.email', read_only=True)

    class Meta:
        model = KYCReviewHistory
        fields = [
            'id', 'action', 'notes', 'reason', 'reviewer_name',
            'reviewer_email', 'created_at'
        ]
        read_only_fields = ['id', 'reviewer_name', 'reviewer_email', 'created_at']


class KYCAdminListSerializer(serializers.ModelSerializer):
    """Serializer for admin KYC list view"""
    company_name = serializers.CharField(source='user.company_name', read_only=True)
    company_email = serializers.CharField(source='user.email', read_only=True)
    contact_person_name = serializers.CharField(read_only=True)
    submitted_days_ago = serializers.SerializerMethodField()

    class Meta:
        model = KYCDocument
        fields = [
            'id', 'company_name', 'company_email', 'contact_person_name',
            'business_registration_number', 'status', 'submitted_at',
            'submitted_days_ago', 'reviewed_at'
        ]

    def get_submitted_days_ago(self, obj):
        from django.utils import timezone
        delta = timezone.now() - obj.submitted_at
        return delta.days


class KYCAdminDetailSerializer(serializers.ModelSerializer):
    """Serializer for admin KYC detail view"""
    company_name = serializers.CharField(source='user.company_name', read_only=True)
    company_email = serializers.CharField(source='user.email', read_only=True)
    first_name = serializers.CharField(source='user.first_name', read_only=True)
    last_name = serializers.CharField(source='user.last_name', read_only=True)

    reviewer_name = serializers.CharField(source='reviewed_by.get_name', read_only=True)
    reviewer_email = serializers.CharField(source='reviewed_by.email', read_only=True)

    review_history = KYCReviewHistorySerializer(many=True, read_only=True)

    class Meta:
        model = KYCDocument
        fields = [
            'id', 'company_name', 'company_email', 'first_name', 'last_name',
            'business_registration_number', 'business_address', 'business_type',
            'contact_person_name', 'contact_person_phone', 'contact_person_email',
            'contact_person_position', 'status', 'submitted_at', 'reviewed_at',
            'reviewer_name', 'reviewer_email', 'rejection_reason', 'admin_notes',
            'review_history'
        ]


class KYCStatsSerializer(serializers.Serializer):
    """Serializer for KYC statistics"""
    total_submissions = serializers.IntegerField()
    pending = serializers.IntegerField()
    under_review = serializers.IntegerField()
    approved = serializers.IntegerField()
    rejected = serializers.IntegerField()
    resubmission_required = serializers.IntegerField()
    approval_rate = serializers.FloatField()
    