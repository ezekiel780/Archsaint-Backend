#!/usr/bin/env python3
"""
Interactive demo script for Lipschitz Business Management Platform.
Tests all endpoints and demonstrates platform functionality.
"""

import requests
import json
import time
from typing import Dict, Any, Optional
import sys
import os

# Configuration
BASE_URL = "http://localhost:8000/api/v1"
SWAGGER_URL = "http://localhost:8000/api/docs/"
API_DOCS_URL = "http://localhost:8000/api/schema/"

class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_header(text):
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*70}")
    print(f"{text}")
    print(f"{'='*70}{Colors.ENDC}\n")

def print_success(text):
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")

def print_error(text):
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")

def print_info(text):
    print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")

def print_warning(text):
    print(f"{Colors.WARNING}⚠ {text}{Colors.ENDC}")

def print_response(response: requests.Response, title: str = "Response"):
    """Pretty print API response"""
    print(f"\n{Colors.BOLD}{title}:{Colors.ENDC}")
    print(f"Status Code: {Colors.OKBLUE}{response.status_code}{Colors.ENDC}")
    try:
        data = response.json()
        print(f"Body:\n{json.dumps(data, indent=2)}")
    except:
        print(f"Body: {response.text}")

def test_swagger_ui():
    """Test that Swagger UI is accessible"""
    print_header("TEST 1: API Documentation & Swagger UI")
    print_info(f"Open browser to: {SWAGGER_URL}")
    try:
        response = requests.get(SWAGGER_URL)
        if response.status_code == 200:
            print_success(f"Swagger UI is accessible at {SWAGGER_URL}")
        else:
            print_error(f"Swagger UI returned status {response.status_code}")
    except Exception as e:
        print_error(f"Could not connect to Swagger UI: {e}")

def test_api_connectivity():
    """Test basic API connectivity"""
    print_header("TEST 2: API Connectivity")
    try:
        response = requests.get(f"{BASE_URL}/accounts/auth/register/", timeout=5)
        print_success(f"API is responsive (Status: {response.status_code})")
        return True
    except requests.exceptions.ConnectionError:
        print_error(f"Cannot connect to API at {BASE_URL}")
        print_error("Make sure docker-compose is running: docker-compose up --build")
        return False
    except Exception as e:
        print_error(f"API connectivity test failed: {e}")
        return False

def test_user_registration(email: str, company_name: str) -> Optional[Dict[str, Any]]:
    """Test user registration"""
    print_header("TEST 3: User Registration & Account Creation")
    print_info(f"Registering new company: {company_name}")
    
    url = f"{BASE_URL}/accounts/auth/register/"
    payload = {
        "email": email,
        "password": "TestPassword123!",
        "company_name": company_name,
        "business_type": "retail",
        "country": "NG",
        "currency": "NGN"
    }
    
    try:
        response = requests.post(url, json=payload)
        print_response(response, "Registration Response")
        
        if response.status_code == 201:
            print_success("User registration successful (201 Created)")
            return response.json()
        elif response.status_code == 400:
            print_warning("User may already exist or validation failed")
            return None
        else:
            print_error(f"Registration failed with status {response.status_code}")
            return None
    except Exception as e:
        print_error(f"Error during registration: {e}")
        return None

def test_otp_request(email: str) -> Optional[Dict[str, Any]]:
    """Test OTP request for email verification"""
    print_header("TEST 4: OTP Request for Email Verification")
    print_info(f"Requesting OTP for: {email}")
    
    url = f"{BASE_URL}/accounts/auth/otp/request/"
    payload = {"email": email}
    
    try:
        response = requests.post(url, json=payload)
        print_response(response, "OTP Request Response")
        
        if response.status_code == 202:
            print_success("OTP request successful (202 Accepted)")
            return response.json()
        else:
            print_error(f"OTP request failed with status {response.status_code}")
            return None
    except Exception as e:
        print_error(f"Error requesting OTP: {e}")
        return None

def test_otp_verification(email: str, otp: str) -> Optional[Dict[str, Any]]:
    """Test OTP verification and account activation"""
    print_header("TEST 5: OTP Verification & Account Activation")
    print_info(f"Verifying OTP for {email}")
    
    url = f"{BASE_URL}/accounts/auth/otp/verify/"
    payload = {"email": email, "otp": otp}
    
    try:
        response = requests.post(url, json=payload)
        print_response(response, "OTP Verification Response")
        
        if response.status_code == 200:
            print_success("OTP verified successfully (200 OK)")
            data = response.json()
            if 'data' in data and 'access' in data['data']:
                print_success(f"JWT Access Token received: {data['data']['access'][:50]}...")
                print_success(f"JWT Refresh Token received: {data['data']['refresh'][:50]}...")
                return data
        else:
            print_error(f"OTP verification failed with status {response.status_code}")
            return None
    except Exception as e:
        print_error(f"Error verifying OTP: {e}")
        return None

def test_user_login(email: str) -> Optional[Dict[str, Any]]:
    """Test user login"""
    print_header("TEST 6: User Login & JWT Authentication")
    print_info(f"Logging in with: {email}")
    
    url = f"{BASE_URL}/accounts/auth/login/"
    payload = {"email": email, "password": "TestPassword123!"}
    
    try:
        response = requests.post(url, json=payload)
        print_response(response, "Login Response")
        
        if response.status_code == 200:
            print_success("Login successful (200 OK)")
            data = response.json()
            if 'data' in data and 'access' in data['data']:
                print_success(f"JWT Access Token received: {data['data']['access'][:50]}...")
                return data
        else:
            print_error(f"Login failed with status {response.status_code}")
            return None
    except Exception as e:
        print_error(f"Error during login: {e}")
        return None

def test_kyc_submission(access_token: str, company_name: str) -> Optional[Dict[str, Any]]:
    """Test KYC submission"""
    print_header("TEST 7: KYC Submission & Verification")
    print_info("Submitting KYC documents for company verification")
    
    url = f"{BASE_URL}/kyc/"
    headers = {"Authorization": f"Bearer {access_token}"}
    payload = {
        "business_name": company_name,
        "business_type": "retail",
        "registration_number": f"RC{int(time.time())}",
        "tax_id": f"TIN{int(time.time())}",
        "address": "123 Business Street, Lagos, Nigeria",
        "documents": [
            {
                "document_type": "business_registration",
                "document_url": "https://example.com/business_reg.pdf"
            },
            {
                "document_type": "tax_identification",
                "document_url": "https://example.com/tax_id.pdf"
            }
        ]
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers)
        print_response(response, "KYC Submission Response")
        
        if response.status_code == 201:
            print_success("KYC submission successful (201 Created)")
            return response.json()
        else:
            print_error(f"KYC submission failed with status {response.status_code}")
            return None
    except Exception as e:
        print_error(f"Error submitting KYC: {e}")
        return None

def test_order_creation(access_token: str) -> Optional[Dict[str, Any]]:
    """Test order creation"""
    print_header("TEST 8: Order Creation & Management")
    print_info("Creating a new order")
    
    url = f"{BASE_URL}/orders/"
    headers = {"Authorization": f"Bearer {access_token}"}
    payload = {
        "customer_name": "John Doe",
        "customer_email": "john@example.com",
        "customer_phone": "+2348012345678",
        "customer_address": "123 Customer Street, Lagos, Nigeria",
        "items": [
            {
                "name": "Premium Product",
                "quantity": 2,
                "price": "1500.00"
            },
            {
                "name": "Standard Product",
                "quantity": 1,
                "price": "800.00"
            }
        ],
        "total_amount": "3800.00",
        "currency": "NGN",
        "payment_status": "pending"
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers)
        print_response(response, "Order Creation Response")
        
        if response.status_code == 201:
            print_success("Order created successfully (201 Created)")
            return response.json()
        else:
            print_error(f"Order creation failed with status {response.status_code}")
            return None
    except Exception as e:
        print_error(f"Error creating order: {e}")
        return None

def test_order_status_update(access_token: str, order_id: str) -> Optional[Dict[str, Any]]:
    """Test order status update"""
    print_header("TEST 9: Order Status Updates")
    print_info(f"Updating order status for order: {order_id}")
    
    url = f"{BASE_URL}/orders/{order_id}/"
    headers = {"Authorization": f"Bearer {access_token}"}
    payload = {
        "status": "processing",
        "tracking_number": f"TRK{int(time.time())}",
        "carrier": "DHL Express"
    }
    
    try:
        response = requests.patch(url, json=payload, headers=headers)
        print_response(response, "Order Update Response")
        
        if response.status_code == 200:
            print_success("Order status updated successfully (200 OK)")
            return response.json()
        else:
            print_error(f"Order update failed with status {response.status_code}")
            return None
    except Exception as e:
        print_error(f"Error updating order: {e}")
        return None

def test_webhook_configuration(access_token: str) -> Optional[Dict[str, Any]]:
    """Test webhook configuration"""
    print_header("TEST 10: Webhook Configuration")
    print_info("Setting up webhook for order notifications")
    
    url = f"{BASE_URL}/webhooks/"
    headers = {"Authorization": f"Bearer {access_token}"}
    payload = {
        "url": "https://your-app.com/webhook",
        "events": ["order_created", "order_status_changed", "payment_received"],
        "is_active": True,
        "secret": "your-webhook-secret-key"
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers)
        print_response(response, "Webhook Configuration Response")
        
        if response.status_code == 201:
            print_success("Webhook configured successfully (201 Created)")
            return response.json()
        else:
            print_error(f"Webhook configuration failed with status {response.status_code}")
            return None
    except Exception as e:
        print_error(f"Error configuring webhook: {e}")
        return None

def test_notification_preferences(access_token: str) -> Optional[Dict[str, Any]]:
    """Test notification preferences"""
    print_header("TEST 11: Notification Preferences")
    print_info("Configuring email and SMS notifications")
    
    url = f"{BASE_URL}/notifications/preferences/"
    headers = {"Authorization": f"Bearer {access_token}"}
    payload = {
        "email_enabled": True,
        "sms_enabled": True,
        "sms_phone": "+2348012345678"
    }
    
    try:
        response = requests.put(url, json=payload, headers=headers)
        print_response(response, "Notification Preferences Response")
        
        if response.status_code == 200:
            print_success("Notification preferences updated (200 OK)")
            return response.json()
        else:
            print_error(f"Notification preferences failed with status {response.status_code}")
            return None
    except Exception as e:
        print_error(f"Error updating notification preferences: {e}")
        return None

def test_rate_limiting(email: str):
    """Test OTP rate limiting"""
    print_header("TEST 12: Rate Limiting (3 requests per 10 minutes)")
    print_info(f"Testing rate limits for {email}")
    
    url = f"{BASE_URL}/accounts/auth/otp/request/"
    payload = {"email": email}
    
    for i in range(4):
        try:
            response = requests.post(url, json=payload)
            if response.status_code == 202:
                print_success(f"Request {i+1}/4: Accepted (202)")
            elif response.status_code == 429:
                data = response.json()
                retry_after = data.get('data', {}).get('retry_after_seconds', 'unknown')
                print_warning(f"Request {i+1}/4: Rate limited (429) - Retry after {retry_after}s")
            else:
                print_error(f"Request {i+1}/4: Unexpected status {response.status_code}")
        except Exception as e:
            print_error(f"Request {i+1}/4: Error - {e}")
        time.sleep(0.5)

def interactive_demo():
    """Run interactive demo"""
    print(f"\n{Colors.BOLD}{Colors.HEADER}")
    print("╔════════════════════════════════════════════════════════════════╗")
    print("║   Lipschitz Business Management Platform - Interactive Demo    ║")
    print("╚════════════════════════════════════════════════════════════════╝")
    print(f"{Colors.ENDC}\n")
    
    # Test connectivity
    if not test_api_connectivity():
        return
    
    # Test Swagger UI
    test_swagger_ui()
    
    # Get test company details
    company_name = input(f"\n{Colors.BOLD}Enter company name for testing (default: Demo Company Ltd):{Colors.ENDC} ").strip()
    if not company_name:
        company_name = "Demo Company Ltd"
    
    email = input(f"{Colors.BOLD}Enter email for testing (default: demo@company.com):{Colors.ENDC} ").strip()
    if not email:
        email = "demo@company.com"
    
    print_info(f"Using company: {company_name}")
    print_info(f"Using email: {email}")
    
    # Store tokens and IDs for subsequent tests
    registration_data = None
    login_data = None
    kyc_data = None
    order_data = None
    webhook_data = None
    
    # 1. User Registration
    registration_data = test_user_registration(email, company_name)
    if not registration_data:
        print_warning("Registration failed or user already exists. Proceeding with existing user.")
    
    # 2. OTP Request
    otp_response = test_otp_request(email)
    if otp_response:
        otp = input(f"\n{Colors.BOLD}Enter the OTP you received (check Celery logs):{Colors.ENDC} ").strip()
        if otp:
            # 3. OTP Verification
            login_data = test_otp_verification(email, otp)
        else:
            print_warning("Skipping OTP verification (no OTP provided)")
    else:
        print_warning("OTP request failed. Trying login with existing account...")
        # Try login anyway in case account exists
        login_data = test_user_login(email)
    
    # If we have login data, proceed with authenticated tests
    if login_data and 'data' in login_data:
        access_token = login_data['data'].get('access')
        print_success(f"Proceeding with authenticated tests using token: {access_token[:20]}...")
        
        # 4. KYC Submission
        kyc_data = test_kyc_submission(access_token, company_name)
        
        # 5. Order Creation
        order_data = test_order_creation(access_token)
        if order_data and 'data' in order_data:
            order_id = order_data['data'].get('id')
            if order_id:
                # 6. Order Status Update
                test_order_status_update(access_token, order_id)
        
        # 7. Webhook Configuration
        webhook_data = test_webhook_configuration(access_token)
        
        # 8. Notification Preferences
        test_notification_preferences(access_token)
    else:
        print_warning("No valid access token available. Skipping authenticated tests.")
    
    # 9. Rate Limiting Test
    rate_limit_email = f"ratelimit-{int(time.time())}@example.com"
    test_rate_limiting(rate_limit_email)
    
    print_header("Demo Complete!")
    print_info(f"Swagger UI: {SWAGGER_URL}")
    print_info(f"API Base URL: {BASE_URL}")
    print_info("Check docker-compose logs for Celery task execution")
    print_info("Monitor Redis and Celery worker logs for async processing")
    
    # Summary of created data
    print_header("Demo Summary")
    if registration_data:
        print_success("✓ User Registration completed")
    if login_data:
        print_success("✓ Authentication successful")
    if kyc_data:
        print_success("✓ KYC submission completed")
    if order_data:
        print_success("✓ Order creation completed")
    if webhook_data:
        print_success("✓ Webhook configuration completed")
    print_success("✓ Rate limiting tested")

if __name__ == "__main__":
    try:
        interactive_demo()
    except KeyboardInterrupt:
        print(f"\n{Colors.WARNING}Demo interrupted by user{Colors.ENDC}")
        sys.exit(0)
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        sys.exit(1)