# Webhook Integration Guide

This guide explains how to properly set up and use the webhook endpoints in My Order Fellow.

## Overview

My Order Fellow provides two webhook endpoints for receiving order data from e-commerce platforms:

1. **Orders Webhook** (`/orders/webhook/`) - Simple webhook for order data
2. **Orders Status Webhook** (`/orders/status-webhook/`) - Status updates only
3. **Webhooks App** (`/webhooks/{company_id}/{platform}/`) - Advanced webhook with configuration management

## Authentication

Both webhook endpoints require signature authentication for security.

### Orders Webhook Authentication

The orders webhook uses a simple signature-based authentication:

- **Header**: `X-Webhook-Signature`
- **Header**: `X-Company-ID`
- **Value**: The company's UUID
- **Value**: HMAC-SHA256 signature of the raw request body using the company's webhook secret key
- **Algorithm**: HMAC-SHA256

#### Getting Your Webhook Secret

1. Create a company user account
2. Complete and get KYC approval
3. Generate webhook secret:
   - Via Django admin: Edit the company user and click "Generate Webhook Secret"
   - Via code: `company.generate_webhook_secret()`

### Webhooks App Authentication

The webhooks app supports platform-specific signatures:

- **Shopify**: `X-Shopify-Hmac-SHA256` header
- **GitHub**: `X-Hub-Signature-256` header
- **Generic**: `X-Hub-Signature-256` header

## Webhook Endpoints

### 1. Orders Webhook

**URL**: `http://127.0.0.1:8000/orders/webhook/`

**Method**: `POST`

**Headers**:
```
Content-Type: application/json
X-Company-ID: your_company_uuid_here
X-Webhook-Signature: hmac_sha256_signature_here
```

**Request Body**:
```json
{
    "order_id": "ORD-12345",
    "platform": "shopify",
    "customer_name": "John Doe",
    "customer_email": "john@example.com",
    "total_amount": 99.99,
    "order_status": "pending",
    "payment_status": "pending",
    "order_date": "2024-01-01T10:00:00Z",
    "currency": "USD",
    "items": [
        {
            "product_id": "PROD-001",
            "product_name": "Sample Product",
            "quantity": 2,
            "price": 49.99
        }
    ]
}
```

**Response**:
```json
{
    "message": "Order processed successfully",
    "order_id": "550e8400-e29b-41d4-a716-446655440000",
    "created": true
}
```

### 2. Webhooks App

**URL**: `http://127.0.0.1:8000/webhooks/{company_id}/{platform}/`

**Method**: `POST`

**Headers**:
```
Content-Type: application/json
X-Shopify-Hmac-SHA256: shopify_hmac_signature_here
# OR
X-Hub-Signature-256: github_hmac_signature_here
```

**Request Body**: Platform-specific payload

### 2. Orders Status Webhook

**URL**: `http://127.0.0.1:8000/orders/status-webhook/`

**Method**: `POST`

**Headers**:
```
Content-Type: application/json
X-Company-ID: your_company_uuid_here
X-Webhook-Signature: hmac_sha256_signature_here
```

**Request Body**:
```json
{
  "order_id": "ORD-12345",
  "platform": "shopify",
  "order_status": "in_transit",
  "status_timestamp": "2024-01-01T12:00:00Z",
  "status_note": "Package scanned at Lagos hub"
}
```

This script will:
- Show available webhook secrets
- Test the orders webhook with valid signature
- Demonstrate proper request format

### Manual Testing with curl

```bash
# Replace with your actual webhook secret
WEBHOOK_SECRET="your_webhook_secret_here"
COMPANY_ID="your_company_uuid_here"

# Generate signature (optional, the test script can do this)
echo -n '{"order_id":"TEST-123","platform":"shopify","customer_name":"Test","customer_email":"test@example.com","total_amount":99.99,"order_status":"pending","payment_status":"pending"}' | openssl dgst -sha256 -hmac "$WEBHOOK_SECRET"

# Make the request
curl -X POST http://127.0.0.1:8000/orders/webhook/ \
  -H "Content-Type: application/json" \
  -H "X-Company-ID: $COMPANY_ID" \
  -H "X-Webhook-Signature: <signature_from_openssl>" \
  -d '{
    "order_id": "TEST-123",
    "platform": "shopify",
    "customer_name": "Test Customer",
    "customer_email": "test@example.com",
    "total_amount": 99.99,
    "order_status": "pending",
    "payment_status": "pending"
  }'
```

### Using Postman

1. Create a new POST request
2. Set URL to `http://127.0.0.1:8000/orders/webhook/`
3. Add headers:
   - `Content-Type: application/json`
   - `X-Company-ID: your_company_uuid`
   - `X-Webhook-Signature: hmac_sha256_signature`
4. Set body to raw JSON with your order data
5. Send the request

## Common Issues

### "Missing webhook signature" Error

**Cause**: The `X-Webhook-Signature` or `X-Company-ID` header is missing or empty.

**Solution**: Include the webhook secret in the header:
```
X-Company-ID: your_company_uuid_here
X-Webhook-Signature: hmac_sha256_signature_here
```

### "Invalid webhook signature" Error

**Cause**: The signature doesn't match the expected value.

**Solutions**:
1. Verify you're using the correct webhook secret
2. Ensure the payload is exactly the same as what was signed
3. Check that you're using the correct signing algorithm (HMAC-SHA256)

### "Company not authorized for webhooks" Error

**Cause**: The company account is not active or KYC is not approved.

**Solutions**:
1. Ensure the company account is active
2. Complete the KYC process
3. Get KYC approval from an admin

## Platform Integration Examples

### Shopify Integration

Shopify automatically includes the HMAC signature in the `X-Shopify-Hmac-SHA256` header.

```python
import hmac
import hashlib

def verify_shopify_webhook(request):
    signature = request.headers.get('X-Shopify-Hmac-SHA256')
    payload = request.body
    
    # Shopify uses the shared secret from your app settings
    secret = "your_shopify_shared_secret"
    
    expected_signature = hmac.new(
        secret.encode('utf-8'),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(signature, expected_signature)
```

### WooCommerce Integration

WooCommerce uses a webhook secret that you configure in the admin panel.

```python
import hmac
import hashlib

def verify_woocommerce_webhook(request):
    signature = request.headers.get('X-WC-Webhook-Signature')
    payload = request.body
    
    # Use your WooCommerce webhook secret
    secret = "your_woocommerce_webhook_secret"
    
    expected_signature = hmac.new(
        secret.encode('utf-8'),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(signature, expected_signature)
```

## Security Best Practices

1. **Keep webhook secrets secure**: Never commit them to version control
2. **Use HTTPS in production**: Always use HTTPS for webhook endpoints
3. **Validate payload structure**: Always validate incoming data
4. **Rate limiting**: Implement rate limiting to prevent abuse
5. **Logging**: Log webhook requests for debugging and security monitoring

## Troubleshooting

### Debug Mode

Enable debug logging to see webhook processing details:

```python
# In settings.py
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        'webhooks': {
            'handlers': ['console'],
            'level': 'DEBUG',
        },
        'orders': {
            'handlers': ['console'],
            'level': 'DEBUG',
        },
    },
}
```

### Common Error Codes

- `400`: Invalid request data
- `401`: Missing or invalid signature
- `403`: Company not authorized
- `404`: Webhook configuration not found
- `500`: Internal server error

## Support

For additional help with webhook integration:

1. Check the Django admin panel for webhook configurations
2. Review the webhook event logs
3. Use the test script to verify setup
4. Check the application logs for detailed error messages
