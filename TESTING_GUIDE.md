# 🧪 My Order Fellow - Endpoint Testing Guide

Comprehensive guide for testing all API endpoints and enhancing Django admin functionality.

## 📋 Table of Contents

- [Prerequisites](#prerequisites)
- [Testing Environment Setup](#testing-environment-setup)
- [Authentication Endpoints](#authentication-endpoints)
- [KYC Endpoints](#kyc-endpoints)
- [Order Endpoints](#order-endpoints)
- [Webhook Endpoints](#webhook-endpoints)
- [Django Admin Enhancements](#django-admin-enhancements)
- [Testing Tools](#testing-tools)
- [Common Test Scenarios](#common-test-scenarios)

---

## 🛠️ Prerequisites

### Required Tools
- **Docker & Docker Compose** - For running the application
- **Postman** or **Insomnia** - For API testing
- **cURL** - For command-line testing
- **Python** - For running test scripts

### Environment Setup
```bash
# Start the application
cd django-deployment
docker-compose up --build

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser for admin access
docker-compose exec web python manage.py createsuperuser
```

---

## 🧪 Testing Environment Setup

### 1. Access Points
- **API Base URL**: `http://localhost:8000/api/v1/`
- **Admin Panel**: `http://localhost:8000/admin/`
- **Swagger UI**: `http://localhost:8000/api/docs/`
- **ReDoc**: `http://localhost:8000/api/redoc/`

### 2. Test Data Setup
```bash
# Initialize test data
docker-compose exec web python manage.py initialize

# Or create test data manually via admin panel
```

### 3. Postman Collection Setup
Import the OpenAPI schema:
1. Go to `http://localhost:8000/api/schema/`
2. Import into Postman as OpenAPI 3.0
3. Set up environment variables:
   - `baseUrl`: `http://localhost:8000/api/v1`
   - `accessToken`: (will be populated after login)

---

## 🔐 Authentication Endpoints Testing

### 1. User Registration
**Endpoint**: `POST /accounts/register/`

**Test Data**:
```json
{
  "email": "test@example.com",
  "password": "TestPassword123!",
  "password_confirm": "TestPassword123!",
  "company_name": "Test Company",
  "business_type": "retail",
  "country": "NG",
  "currency": "NGN"
}
```

**Expected Response**:
```json
{
  "success": true,
  "message": "Registration successful. Please verify your email.",
  "data": {
    "user_id": "uuid",
    "email": "test@example.com",
    "company_name": "Test Company"
  }
}
```

**Test Scenarios**:
- ✅ Valid registration
- ❌ Duplicate email
- ❌ Invalid email format
- ❌ Password too weak
- ❌ Missing required fields

### 2. Email Verification
**Endpoint**: `POST /accounts/verify-email/`

**Test Data**:
```json
{
  "email": "test@example.com",
  "otp": "123456"
}
```

**Expected Response**:
```json
{
  "success": true,
  "message": "Email verified successfully",
  "data": {
    "access": "jwt_access_token",
    "refresh": "jwt_refresh_token"
  }
}
```

**Test Scenarios**:
- ✅ Valid OTP
- ❌ Invalid OTP
- ❌ Expired OTP
- ❌ Wrong email

### 3. User Login
**Endpoint**: `POST /accounts/login/`

**Test Data**:
```json
{
  "email": "test@example.com",
  "password": "TestPassword123!"
}
```

**Expected Response**:
```json
{
  "success": true,
  "message": "Login successful",
  "data": {
    "access": "jwt_access_token",
    "refresh": "jwt_refresh_token"
  }
}
```

**Test Scenarios**:
- ✅ Valid credentials
- ❌ Invalid password
- ❌ Non-existent user
- ❌ Account not verified

### 4. Password Reset
**Endpoint**: `POST /accounts/password-reset/request/`

**Test Data**:
```json
{
  "email": "test@example.com"
}
```

**Test Scenarios**:
- ✅ Valid email
- ❌ Non-existent email
- ❌ Rate limiting (multiple requests)

---

## 🏢 KYC Endpoints Testing

### 1. KYC Submission
**Endpoint**: `POST /kyc/submit/`

**Headers**: `Authorization: Bearer <access_token>`

**Test Data**:
```json
{
  "business_name": "Test Company Ltd",
  "business_type": "retail",
  "business_registration_number": "RC1234567",
  "tin_number": "TIN123456789",
  "business_address": "123 Business Street, Lagos, Nigeria",
  "business_phone": "+2348012345678",
  "business_email": "contact@testcompany.com",
  "business_website": "https://testcompany.com",
  "contact_person_name": "John Doe",
  "contact_person_position": "CEO",
  "contact_person_email": "john@testcompany.com",
  "contact_person_phone": "+2348012345678"
}
```

**Expected Response**:
```json
{
  "success": true,
  "message": "KYC submission successful",
  "data": {
    "kyc_id": "uuid",
    "status": "PENDING",
    "submitted_at": "2024-01-01T12:00:00Z"
  }
}
```

**Test Scenarios**:
- ✅ Valid KYC submission
- ❌ Missing required fields
- ❌ Invalid business type
- ❌ Duplicate submission

### 2. KYC Status Check
**Endpoint**: `GET /kyc/status/`

**Headers**: `Authorization: Bearer <access_token>`

**Expected Response**:
```json
{
  "success": true,
  "data": {
    "status": "PENDING",
    "submitted_at": "2024-01-01T12:00:00Z",
    "reviewed_at": null,
    "rejection_reason": null
  }
}
```

### 3. Admin KYC Review
**Endpoint**: `POST /kyc/admin/{kyc_id}/review/`

**Headers**: `Authorization: Bearer <admin_access_token>`

**Test Data**:
```json
{
  "action": "APPROVED",
  "reason": "All documents verified successfully",
  "notes": "Business is legitimate and all documents are valid"
}
```

**Test Scenarios**:
- ✅ Approve KYC
- ✅ Reject KYC
- ✅ Request resubmission
- ❌ Invalid action
- ❌ Non-admin user

---

## 📦 Order Endpoints Testing

### 1. Order Creation
**Endpoint**: `POST /orders/`

**Headers**: `Authorization: Bearer <access_token>`

**Test Data**:
```json
{
  "order_id": "ORD-2024-001",
  "platform_order_id": "SHOPIFY-12345",
  "platform": "shopify",
  "order_date": "2024-01-01T12:00:00Z",
  "customer_name": "Jane Doe",
  "customer_email": "jane@example.com",
  "customer_phone": "+2348012345678",
  "customer_address": "123 Customer Street, Lagos, Nigeria",
  "items": [
    {
      "name": "Premium Product",
      "sku": "PROD-001",
      "quantity": 2,
      "price": "1500.00",
      "total": "3000.00"
    }
  ],
  "subtotal": "3000.00",
  "tax_amount": "450.00",
  "shipping_amount": "1000.00",
  "discount_amount": "0.00",
  "total_amount": "4450.00",
  "currency": "NGN",
  "payment_status": "PENDING",
  "order_status": "PENDING"
}
```

**Expected Response**:
```json
{
  "success": true,
  "message": "Order created successfully",
  "data": {
    "id": "uuid",
    "order_id": "ORD-2024-001",
    "customer_name": "Jane Doe",
    "total_amount": "4450.00",
    "currency": "NGN",
    "order_status": "PENDING"
  }
}
```

### 2. Order Status Update
**Endpoint**: `PATCH /orders/{order_id}/update-status/`

**Headers**: `Authorization: Bearer <access_token>`

**Test Data**:
```json
{
  "order_status": "IN_TRANSIT",
  "tracking_number": "TRK123456789",
  "carrier": "DHL Express"
}
```

**Test Scenarios**:
- ✅ Valid status update
- ❌ Invalid status
- ❌ Non-existent order
- ❌ Unauthorized access

### 3. Order Listing
**Endpoint**: `GET /orders/list/`

**Headers**: `Authorization: Bearer <access_token>`

**Query Parameters**:
- `status`: Filter by order status
- `customer_email`: Filter by customer email
- `page`: Page number
- `page_size`: Items per page

**Expected Response**:
```json
{
  "count": 10,
  "next": "http://localhost:8000/api/v1/orders/list/?page=2",
  "previous": null,
  "results": [
    {
      "id": "uuid",
      "order_id": "ORD-2024-001",
      "customer_name": "Jane Doe",
      "customer_email": "jane@example.com",
      "total_amount": "4450.00",
      "currency": "NGN",
      "order_status": "IN_TRANSIT",
      "payment_status": "PAID",
      "tracking_number": "TRK123456789",
      "carrier": "DHL Express",
      "order_date": "2024-01-01T12:00:00Z"
    }
  ]
}
```

---

## 🌐 Webhook Endpoints Testing

### 1. Order Received Webhook
**Endpoint**: `POST /webhooks/order-received/`

**Headers**:
```http
X-Webhook-Signature: sha256=<signature>
Content-Type: application/json
```

**Test Data**:
```json
{
  "event_type": "order_created",
  "platform": "shopify",
  "order_data": {
    "order_id": "SHOPIFY-12345",
    "customer_email": "customer@example.com",
    "customer_name": "John Smith",
    "items": [
      {
        "name": "Test Product",
        "quantity": 1,
        "price": "100.00"
      }
    ],
    "total_amount": "100.00",
    "currency": "USD"
  }
}
```

**Test Scenarios**:
- ✅ Valid webhook with correct signature
- ❌ Invalid signature
- ❌ Missing signature
- ❌ Invalid platform
- ❌ Malformed payload

### 2. Status Update Webhook
**Endpoint**: `POST /webhooks/status-update/`

**Headers**:
```http
X-Webhook-Signature: sha256=<signature>
Content-Type: application/json
```

**Test Data**:
```json
{
  "event_type": "order_status_changed",
  "platform": "shopify",
  "order_id": "SHOPIFY-12345",
  "new_status": "IN_TRANSIT",
  "tracking_number": "TRK123456789",
  "carrier": "DHL Express"
}
```

---

## 👨‍💼 Django Admin Enhancements

### Current Admin Features

#### ✅ **Accounts Admin**
- User management with KYC status
- Email verification tracking
- Failed login attempt monitoring
- Webhook secret management

#### ✅ **KYC Admin**
- Document review interface
- Status tracking with colored badges
- Audit trail for all actions
- CSV export functionality

#### ✅ **Orders Admin**
- Order management with status tracking
- Platform-specific badges
- Overdue order indicators
- Bulk actions for status updates

#### ✅ **Webhooks Admin**
- Event processing monitoring
- Retry mechanism management
- Platform-specific tracking
- Error logging and analysis

### 🔧 Recommended Admin Enhancements

#### 1. **Dashboard Widgets**
Add custom dashboard widgets to show:
- Daily order volume
- KYC approval rates
- Webhook success/failure rates
- User registration trends

#### 2. **Advanced Filtering**
Enhance existing filters with:
- Date range filters for all timestamp fields
- Status transition history
- Platform-specific analytics
- Company performance metrics

#### 3. **Bulk Operations**
Add bulk actions for:
- Bulk KYC approval/rejection
- Bulk order status updates
- Bulk webhook retry operations
- Bulk user activation/deactivation

#### 4. **Analytics Integration**
Add admin views for:
- Order fulfillment metrics
- Customer satisfaction tracking
- Platform performance comparison
- Revenue analytics

#### 5. **Notification Management**
Add admin interface for:
- Email template management
- SMS notification settings
- Notification delivery tracking
- Template testing tools

### 📊 Admin Custom Actions

#### KYC Module Enhancements
```python
# Add to kyc/admin.py

@admin.register(KYCDocument)
class KYCDocumentAdmin(admin.ModelAdmin):
    # ... existing code ...
    
    actions = [
        'bulk_approve_kyc',
        'bulk_reject_kyc', 
        'export_kyc_analytics',
        'send_reminder_emails'
    ]
    
    def bulk_approve_kyc(self, request, queryset):
        """Bulk approve KYC documents"""
        # Implementation
        pass
    
    def send_reminder_emails(self, request, queryset):
        """Send reminder emails for pending KYC"""
        # Implementation
        pass
```

#### Orders Module Enhancements
```python
# Add to orders/admin.py

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    # ... existing code ...
    
    actions = [
        'bulk_update_status',
        'export_order_analytics',
        'send_status_notifications'
    ]
    
    def bulk_update_status(self, request, queryset):
        """Bulk update order status"""
        # Implementation
        pass
```

---

## 🛠️ Testing Tools

### 1. **Postman Collection**
Create a Postman collection with:
- Environment variables for tokens
- Pre-request scripts for token refresh
- Test scripts for response validation
- Collection runner for automated testing

### 2. **cURL Scripts**
Create test scripts for quick testing:
```bash
#!/bin/bash
# test_auth.sh

BASE_URL="http://localhost:8000/api/v1"

echo "Testing User Registration..."
curl -X POST "$BASE_URL/accounts/register/" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "TestPassword123!",
    "password_confirm": "TestPassword123!",
    "company_name": "Test Company"
  }'

echo "Testing Login..."
# Continue with login test
```

### 3. **Python Test Scripts**
Create automated test scripts:
```python
# test_endpoints.py

import requests
import json

BASE_URL = "http://localhost:8000/api/v1"

def test_user_registration():
    """Test user registration endpoint"""
    url = f"{BASE_URL}/accounts/register/"
    data = {
        "email": "test@example.com",
        "password": "TestPassword123!",
        "password_confirm": "TestPassword123!",
        "company_name": "Test Company"
    }
    
    response = requests.post(url, json=data)
    assert response.status_code == 201
    print("✅ User registration test passed")

if __name__ == "__main__":
    test_user_registration()
```

---

## 🧪 Common Test Scenarios

### 1. **Happy Path Testing**
- User registration → Email verification → Login → KYC submission → Order creation → Status updates

### 2. **Error Handling Testing**
- Invalid credentials
- Missing required fields
- Rate limiting scenarios
- Network failures
- Database errors

### 3. **Security Testing**
- JWT token validation
- Rate limiting effectiveness
- Input validation
- SQL injection prevention
- XSS protection

### 4. **Performance Testing**
- Concurrent user registration
- High volume webhook processing
- Large order data handling
- Database query optimization

### 5. **Integration Testing**
- End-to-end order flow
- Email notification delivery
- Webhook signature validation
- Cross-platform compatibility

---

## 📈 Monitoring and Debugging

### 1. **Log Analysis**
Monitor logs for:
```bash
# View application logs
docker-compose logs web

# View Celery worker logs
docker-compose logs celery_worker

# View specific error logs
docker-compose logs web | grep ERROR
```

### 2. **Performance Monitoring**
Track:
- API response times
- Database query performance
- Celery task execution times
- Memory usage patterns

### 3. **Error Tracking**
Set up error tracking with:
- Sentry integration
- Custom error logging
- Performance monitoring
- User activity tracking

---

## 🚀 Production Testing

### 1. **Load Testing**
Use tools like:
- Apache JMeter
- Locust
- Artillery
- k6

### 2. **Staging Environment**
Set up staging environment with:
- Production-like data
- Similar infrastructure
- Automated deployment
- Continuous testing

### 3. **A/B Testing**
Implement A/B testing for:
- New features
- UI changes
- Performance optimizations
- User experience improvements

---

## 📚 Additional Resources

- [Django REST Framework Testing](https://www.django-rest-framework.org/api-guide/testing/)
- [Postman API Testing](https://learning.postman.com/docs/postman/api-documentation/documenting-your-api/)
- [Django Admin Customization](https://docs.djangoproject.com/en/4.2/ref/contrib/admin/)
- [Celery Testing](https://docs.celeryq.dev/en/stable/userguide/testing.html)

---

**Remember**: Always test in development environment first, use proper test data, and follow security best practices when testing APIs.