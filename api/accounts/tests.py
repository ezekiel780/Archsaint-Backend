from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework import status
from datetime import timedelta
from .models import CompanyUser, OTPVerification


class CompanyUserModelTest(TestCase):
    """
    Test cases for CompanyUser model
    """

    def setUp(self):
        self.user_data = {
            'username': 'testcompany',
            'company_name': 'Test Company Ltd',
            'business_email': 'test@company.com',
            'password': 'testpass123'
        }

    def test_create_company_user(self):
        """Test creating a company user"""
        user = CompanyUser.objects.create_user(**self.user_data)
        self.assertEqual(user.company_name, 'Test Company Ltd')
        self.assertEqual(user.business_email, 'test@company.com')
        self.assertFalse(user.is_email_verified)
        self.assertEqual(user.kyc_status, 'pending')

    def test_kyc_workflow(self):
        """Test KYC submission, approval, and rejection"""
        user = CompanyUser.objects.create_user(**self.user_data)

        # Submit KYC
        user.submit_kyc()
        self.assertEqual(user.kyc_status, 'pending')
        self.assertIsNotNone(user.kyc_submitted_at)

        # Approve KYC
        user.approve_kyc('Approved by admin')
        self.assertEqual(user.kyc_status, 'approved')
        self.assertIsNotNone(user.kyc_reviewed_at)
        self.assertEqual(user.kyc_review_notes, 'Approved by admin')

        # Reject KYC
        user.reject_kyc('Rejected by admin')
        self.assertEqual(user.kyc_status, 'rejected')


class OTPVerificationModelTest(TestCase):
    """
    Test cases for OTPVerification model
    """

    def test_otp_creation_and_validation(self):
        """Test OTP creation and expiry validation"""
        otp = OTPVerification.objects.create(
            email='test@example.com',
            otp_code='123456',
            expires_at=timezone.now() + timedelta(minutes=5),
            otp_type='email_verification'
        )

        self.assertFalse(otp.is_expired())
        self.assertFalse(otp.is_used)

        # Test expiry
        otp.expires_at = timezone.now() - timedelta(minutes=1)
        otp.save()
        self.assertTrue(otp.is_expired())

        # Test marking as used
        otp.is_used = True
        otp.save()
        self.assertTrue(otp.is_used)


class CompanyRegistrationAPITest(APITestCase):
    """
    Test cases for company registration API
    """

    def test_company_registration(self):
        """Test successful company registration"""
        url = reverse('company-register')
        data = {
            'username': 'testcompany',
            'company_name': 'Test Company Ltd',
            'business_email': 'test@company.com',
            'password': 'testpass123',
            'password_confirm': 'testpass123'
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('user_id', response.data)
        self.assertEqual(response.data['email'], 'test@company.com')

        # Check user was created
        user = CompanyUser.objects.get(business_email='test@company.com')
        self.assertEqual(user.company_name, 'Test Company Ltd')
        self.assertFalse(user.is_email_verified)

    def test_duplicate_email_registration(self):
        """Test registration with duplicate email fails"""
        # Create first user
        CompanyUser.objects.create_user(
            username='test1',
            company_name='Test Company 1',
            business_email='test@company.com',
            password='testpass123'
        )

        url = reverse('company-register')
        data = {
            'username': 'test2',
            'company_name': 'Test Company 2',
            'business_email': 'test@company.com',  # Same email
            'password': 'testpass123',
            'password_confirm': 'testpass123'
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('business_email', response.data)


class OTPVerificationAPITest(APITestCase):
    """
    Test cases for OTP verification API
    """

    def setUp(self):
        self.user = CompanyUser.objects.create_user(
            username='testcompany',
            company_name='Test Company Ltd',
            business_email='test@company.com',
            password='testpass123'
        )

    def test_otp_request(self):
        """Test OTP request"""
        url = reverse('otp-request')
        data = {'email': 'test@company.com'}

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)

        # Check OTP was created
        otp = OTPVerification.objects.get(email='test@company.com')
        self.assertEqual(len(otp.otp_code), 6)
        self.assertFalse(otp.is_used)

    def test_otp_verification_success(self):
        """Test successful OTP verification"""
        # Create OTP
        otp = OTPVerification.objects.create(
            email='test@company.com',
            otp_code='123456',
            expires_at=timezone.now() + timedelta(minutes=5),
            otp_type='email_verification'
        )

        url = reverse('otp-verify')
        data = {
            'email': 'test@company.com',
            'otp': '123456'
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Check user was verified
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_email_verified)
        self.assertIsNotNone(self.user.email_verified_at)

        # Check OTP was marked as used
        otp.refresh_from_db()
        self.assertTrue(otp.is_used)

    def test_invalid_otp(self):
        """Test verification with invalid OTP"""
        url = reverse('otp-verify')
        data = {
            'email': 'test@company.com',
            'otp': '000000'  # Invalid OTP
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data['error'], 'Invalid OTP')

    def test_expired_otp(self):
        """Test verification with expired OTP"""
        # Create expired OTP
        OTPVerification.objects.create(
            email='test@company.com',
            otp_code='123456',
            expires_at=timezone.now() - timedelta(minutes=1),  # Already expired
            otp_type='email_verification'
        )

        url = reverse('otp-verify')
        data = {
            'email': 'test@company.com',
            'otp': '123456'
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data['error'], 'OTP has expired')


class KYCSubmissionAPITest(APITestCase):
    """
    Test cases for KYC submission API
    """

    def setUp(self):
        self.user = CompanyUser.objects.create_user(
            username='testcompany',
            company_name='Test Company Ltd',
            business_email='test@company.com',
            password='testpass123',
            is_email_verified=True
        )
        self.client.force_authenticate(user=self.user)

    def test_kyc_submission(self):
        """Test successful KYC submission"""
        url = reverse('kyc-submit')
        data = {
            'business_registration_number': 'REG123456',
            'business_address': '123 Business St, Business City, BC 12345',
            'contact_person_details': 'John Doe, CEO, +1-555-0123'
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Check user was updated
        self.user.refresh_from_db()
        self.assertEqual(self.user.business_registration_number, 'REG123456')
        self.assertEqual(self.user.kyc_status, 'pending')
        self.assertIsNotNone(self.user.kyc_submitted_at)


class CompanyProfileAPITest(APITestCase):
    """
    Test cases for company profile API
    """

    def setUp(self):
        self.user = CompanyUser.objects.create_user(
            username='testcompany',
            company_name='Test Company Ltd',
            business_email='test@company.com',
            password='testpass123',
            is_email_verified=True
        )
        self.client.force_authenticate(user=self.user)

    def test_get_profile(self):
        """Test getting company profile"""
        url = reverse('company-profile')

        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['company_name'], 'Test Company Ltd')
        self.assertEqual(response.data['business_email'], 'test@company.com')
        self.assertTrue(response.data['is_email_verified'])
        