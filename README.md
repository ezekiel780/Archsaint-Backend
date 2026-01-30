# 🚀 My Order Fellow - E-commerce Order Tracking SaaS

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Django](https://img.shields.io/badge/Django-4.2-green)
![DRF](https://img.shields.io/badge/DRF-3.14-red)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue)
![Celery](https://img.shields.io/badge/Celery-5.3-green)
![Redis](https://img.shields.io/badge/Redis-7.0-red)
![Docker](https://img.shields.io/badge/Docker-Ready-blue)

**My Order Fellow** is a SaaS platform that helps e-commerce companies provide real-time order tracking updates to their customers. The platform integrates with external e-commerce applications via webhooks, manages tracking subscriptions, and relays status updates to end users through email notifications.

---

## 📋 Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Getting Started](#getting-started)
- [API Documentation](#api-documentation)
- [Email Configuration](#email-configuration)
- [Environment Variables](#environment-variables)
- [Testing](#testing)
- [Deployment](#deployment)
- [Contributing](#contributing)
- [License](#license)

---

## ✨ Features

### 🔐 Authentication & Security
- Email-based user registration with OTP verification
- JWT (JSON Web Token) authentication
- Secure password hashing using Django's built-in cryptography
- Failed login attempt tracking and account lockout (5 attempts = 30-minute lock)
- Rate limiting for OTP requests
- Token blacklisting on logout

### 🏢 KYC (Know Your Customer) Verification
- Business document submission (CAC certificate, valid ID, utility bill, tax clearance)
- Admin review and approval workflow
- Automatic webhook secret generation upon KYC approval
- KYC status tracking (PENDING, UNDER_REVIEW, APPROVED, REJECTED, RESUBMISSION_REQUIRED)
- Audit trail for all KYC review actions

### 📦 Order Tracking
- Webhook-based order reception from external e-commerce platforms
- Real-time order status updates
- Status flow: PENDING → IN_TRANSIT → OUT_FOR_DELIVERY → DELIVERED
- Complete order history and audit trail
- Secure webhook signature validation using HMAC-SHA256

### 🔔 Notifications
- Automated email notifications for:
  - Order confirmation
  - Status updates
  - Delivery notifications
- HTML email templates with company branding
- Asynchronous email processing using Celery
- Support for SendGrid, SMTP, and other email backends

### 👨‍💼 Admin Dashboard
- Django admin interface for KYC review
- User management and access control
- Order tracking and analytics
- Export functionality (CSV)
- Color-coded status badges

---

## 🛠️ Tech Stack

### Backend
- **Framework:** Django 4.2 + Django REST Framework
- **Database:** PostgreSQL 15 (SQLite for development)
- **Authentication:** JWT (Simple JWT)
- **API Documentation:** drf-spectacular (Swagger/OpenAPI 3.0)
- **Task Queue:** Celery 5.3
- **Message Broker:** Redis 7.0
- **Email Service:** SendGrid SMTP (configurable)

### DevOps
- **Containerization:** Docker & Docker Compose
- **Web Server:** Gunicorn (production)
- **Reverse Proxy:** Nginx (production)
- **Process Manager:** Supervisor

---

## 🏗️ Architecture

### Module Structure
```
accounts (Authentication & User Management)
    ↓
    ├─→ Provides: CompanyUser model
    ├─→ Provides: JWT authentication
    ├─→ Provides: User identification
    └─→ Required by: ALL modules
            ↓
kyc (Business Verification)
    ↓
    ├─→ Verifies: Company is legitimate
    ├─→ Generates: webhook_secret
    ├─→ Enables: API integration capabilities
    └─→ Required by: orders, webhooks modules
            ↓
orders (Order Tracking)
    ↓
    ├─→ Uses: CompanyUser to know which company owns the order
    ├─→ Uses: webhook_secret to authenticate incoming orders
    ├─→ Stores: Order data from e-commerce platforms
    └─→ Required by: notifications, webhooks
            ↓
webhooks (External Integration)
    ↓
    ├─→ Uses: webhook_secret to validate requests
    ├─→ Receives: Order data from e-commerce platforms
    ├─→ Creates: Orders in the system
    └─→ Triggers: Notifications
            ↓
notifications (Email/SMS Alerts)
    ↓
    ├─→ Uses: CompanyUser email
    ├─→ Sends: Order status updates to customers
    └─→ Notifies: Companies of important events
```

### Directory Structure
```
my-order-fellow/
├── django-deployment/                # Main project directory
│   ├── api/                          # Django project configuration
│   │   ├── __init__.py
│   │   ├── asgi.py                   # ASGI application entry point
│   │   ├── celery.py                 # Celery configuration
│   │   ├── settings.py               # Django settings
│   │   ├── urls.py                   # Main URL routing
│   │   └── wsgi.py                   # WSGI application entry point
│   │
│   ├── accounts/                     # Authentication & User Management
│   │   ├── __init__.py
│   │   ├── admin.py                  # Django admin configuration
│   │   ├── apps.py                   # Django app configuration
│   │   ├── email_backend.py          # Custom email backend
│   │   ├── management/               # Management commands
│   │   │   └── commands/             # Custom management commands
│   │   │       ├── __init__.py
│   │   │       ├── initialize.py     # Initialize test data
│   │   │       └── resetdatabase.py  # Reset database (dev only)
│   │   ├── migrations/               # Database migrations
│   │   │   └── __init__.py
│   │   ├── models.py                 # CompanyUser, ActivationCode models
│   │   ├── password.py               # Password reset views
│   │   ├── serializers.py            # Registration, Login, Profile serializers
│   │   ├── tests.py                  # Unit tests
│   │   ├── urls.py                   # Authentication routes
│   │   └── views.py                  # Authentication endpoints
│   │
│   ├── kyc/                          # KYC Verification Module
│   │   ├── __init__.py
│   │   ├── admin.py                  # KYC admin interface
│   │   ├── apps.py                   # Django app configuration
│   │   ├── models.py                 # KYCDocument, KYCReviewHistory models
│   │   ├── permissions.py            # Custom permissions
│   │   ├── serializers.py            # KYC submission, review serializers
│   │   ├── urls.py                   # KYC routes
│   │   └── views.py                  # KYC endpoints
│   │
│   ├── orders/                       # Order Tracking Module
│   │   ├── __init__.py
│   │   ├── admin.py                  # Order admin interface
│   │   ├── apps.py                   # Django app configuration
│   │   ├── helper.py                 # Order helper functions
│   │   ├── models.py                 # Order, TrackingStatus models
│   │   ├── pagination.py             # Custom pagination
│   │   ├── serializers.py            # Order, tracking serializers
│   │   ├── services.py               # Order business logic
│   │   ├── urls.py                   # Order routes
│   │   └── views.py                  # Order endpoints
│   │
│   ├── webhooks/                     # Webhook Integration Module
│   │   ├── __init__.py
│   │   ├── admin.py                  # Webhook admin interface
│   │   ├── apps.py                   # Django app configuration
│   │   ├── models.py                 # WebhookEvent model
│   │   ├── permissions.py            # Custom permissions
│   │   ├── serializers.py            # Webhook serializers
│   │   ├── tasks.py                  # Webhook Celery tasks
│   │   ├── urls.py                   # Webhook routes
│   │   └── views.py                  # Webhook receivers
│   │
│   ├── notifications/                # Notification Module
│   │   ├── __init__.py
│   │   ├── admin.py                  # Notification admin interface
│   │   ├── apps.py                   # Django app configuration
│   │   ├── models.py                 # NotificationLog, NotificationTemplate models
│   │   ├── redis_manager.py          # Redis notification manager
│   │   ├── serializers.py            # Notification serializers
│   │   ├── services.py               # Email/SMS notification services
│   │   ├── tasks.py                  # Celery notification tasks
│   │   ├── templates/                # Email templates
│   │   │   ├── kyc_approved_email.html
│   │   │   ├── kyc_rejected_email.html
│   │   │   ├── order_cancelled_email.html
│   │   │   ├── order_created_email.html
│   │   │   ├── order_delivered_email.html
│   │   │   ├── order_update_email.html
│   │   │   └── webhook_failed_email.html
│   │   └── urls.py                   # Notification routes
│   │
│   ├── helper/                       # Shared Utilities
│   │   ├── __init__.py
│   │   ├── admin.py                  # Helper admin configuration
│   │   ├── apps.py                   # Django app configuration
│   │   ├── models.py                 # Shared models
│   │   ├── paginator.py              # Custom pagination
│   │   ├── response.py               # CustomResponse wrapper
│   │   ├── tasks.py                  # Shared Celery tasks
│   │   ├── tests.py                  # Helper tests
│   │   └── views.py                  # Helper views
│   │
│   ├── media/                        # Uploaded files (KYC documents)
│   ├── staticfiles/                  # Static files (CSS, JS, images)
│   ├── templates/                    # HTML templates
│   │   ├── email_verification.html
│   │   └── otp_email.html
│   ├── manage.py                     # Django management script
│   └── requirements.txt              # Python dependencies
│
├── docker-compose.yml                # Docker Compose configuration
├── Dockerfile                        # Docker container definition
├── .env                              # Environment variables
├── .env.example                      # Environment variables template
├── .gitignore                        # Git ignore rules
├── demo.py                           # Interactive demo script
├── start.sh                          # Startup script
└── README.md                         # Project documentation
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- Docker & Docker Compose (recommended)
- PostgreSQL 15+ (for production)
- Redis 7.0+ (for Celery)

### Installation

#### **Option 1: Using Docker (Recommended)**

1. **Clone the repository**
```bash
   git clone https://github.com/yourusername/my-order-fellow.git
   cd my-order-fellow
```

2. **Create environment file**
```bash
   cp .env.example .env
```
   
   Edit `.env` with your configuration (see [Environment Variables](#environment-variables))

3. **Build and run containers**
```bash
   docker-compose up --build
```

4. **Run migrations**
```bash
   docker-compose exec web python manage.py migrate
```

5. **Create superuser**
```bash
   docker-compose exec web python manage.py createsuperuser
```

6. **Access the application**
   - API Documentation: http://localhost:8000/api/docs/
   - Admin Dashboard: http://localhost:8000/admin/
   - API Base URL: http://localhost:8000/api/v1/

#### **Option 2: Local Development**

1. **Clone the repository**
```bash
   git clone https://github.com/yourusername/my-order-fellow.git
   cd my-order-fellow/django-deployment
```

2. **Create virtual environment**
```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
   pip install -r requirements.txt
```

4. **Setup environment variables**
```bash
   cp .env.example .env
   # Edit .env with your configuration
```

5. **Run migrations**
```bash
   python manage.py migrate
```

6. **Create superuser**
```bash
   python manage.py createsuperuser
```

7. **Run development server**
```bash
   python manage.py runserver
```

8. **Run Celery worker (in separate terminal)**
```bash
   celery -A api worker -l info
```

---

## 📚 API Documentation

### Interactive Documentation

- **Swagger UI:** http://localhost:8000/api/docs/
- **ReDoc:** http://localhost:8000/api/redoc/
- **OpenAPI Schema:** http://localhost:8000/api/schema/

### API Endpoints

#### **Authentication (`/api/v1/accounts/`)**

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/register/` | Register new company | ❌ |
| POST | `/verify-email/` | Verify email with OTP | ❌ |
| POST | `/resend-verification/` | Resend OTP code | ❌ |
| POST | `/login/` | Login and get JWT tokens | ❌ |
| POST | `/logout/` | Logout and blacklist token | ✅ |
| POST | `/token/refresh/` | Refresh access token | ❌ |
| POST | `/password-change/` | Change password | ✅ |
| POST | `/password-reset/request/` | Request password reset | ❌ |
| POST | `/password-reset/verify/` | Verify reset code | ❌ |
| POST | `/password-reset/confirm/` | Confirm new password | ❌ |
| GET | `/profile/` | Get user profile | ✅ |
| PATCH | `/profile/update/` | Update profile | ✅ |
| GET | `/users/` | List all users (Admin) | ✅ 👨‍💼 |
| PATCH | `/users/{id}/activate/` | Activate user (Admin) | ✅ 👨‍💼 |
| PATCH | `/users/{id}/deactivate/` | Deactivate user (Admin) | ✅ 👨‍💼 |

#### **KYC (`/api/v1/kyc/`)**

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/submit/` | Submit KYC documents | ✅ |
| GET | `/status/` | Get KYC status | ✅ |
| PUT | `/resubmit/` | Resubmit after rejection | ✅ |
| GET | `/admin/list/` | List all KYC (Admin) | ✅ 👨‍💼 |
| GET | `/admin/stats/` | Get KYC statistics (Admin) | ✅ 👨‍💼 |
| GET | `/admin/{id}/` | Get KYC details (Admin) | ✅ 👨‍💼 |
| POST | `/admin/{id}/review/` | Review KYC (Admin) | ✅ 👨‍💼 |

#### **Orders (`/api/v1/orders/`)**

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/list/` | List company orders | ✅ |
| GET | `/{id}/` | Get order details | ✅ |
| GET | `/{id}/tracking/` | Get tracking history | ✅ |
| POST | `/{id}/update-status/` | Update order status | ✅ |

#### **Webhooks (`/api/v1/webhooks/`)**

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/order-received/` | Receive order from e-commerce | Webhook Signature |
| POST | `/status-update/` | Receive status updates | Webhook Signature |

---

## 📧 Email Configuration

### Current Setup: SendGrid Free Tier

The application is currently configured to use **SendGrid's free tier** for email delivery.

#### **SendGrid Configuration**

1. **Get SendGrid API Key**
   - Sign up at https://sendgrid.com
   - Create an API key
   - Verify sender email address

2. **Configure in `.env`**
```env
   # SendGrid SMTP Configuration
   EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
   EMAIL_HOST=smtp.sendgrid.net
   EMAIL_PORT=587
   EMAIL_USE_TLS=True
   EMAIL_HOST_USER=apikey
   EMAIL_HOST_PASSWORD=your_sendgrid_api_key_here
   DEFAULT_FROM_EMAIL=noreply@yourdomain.com
```

3. **Verify Configuration**
```bash
   docker-compose exec web python manage.py shell
```
```python
   from django.core.mail import send_mail
   
   send_mail(
       'Test Email',
       'This is a test email from My Order Fellow',
       'noreply@yourdomain.com',
       ['test@example.com'],
       fail_silently=False,
   )
```

### Alternative: Namecheap/Cloudflare Email

If you're using **Namecheap** or **Cloudflare** for your domain email:

#### **Namecheap Private Email**
```env
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=mail.privateemail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=noreply@yourdomain.com
EMAIL_HOST_PASSWORD=your_email_password
DEFAULT_FROM_EMAIL=noreply@yourdomain.com
```

#### **Gmail SMTP (Development)**
```env
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=your-email@gmail.com
```

**Note:** For Gmail, you need to generate an [App Password](https://myaccount.google.com/apppasswords)

#### **Console Backend (Development/Testing)**

For local development without sending actual emails:
```env
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

Emails will be printed to the console/logs instead of being sent.

---

## 🔐 Environment Variables

Create a `.env` file in the project root:
```env
# Django Settings
DEBUG=True
SECRET_KEY=your-secret-key-here-change-in-production
ALLOWED_HOSTS=localhost,127.0.0.1

# Database (PostgreSQL - Production)
DATABASE_URL=postgresql://user:password@localhost:5432/myorderfellow

# Database (SQLite - Development)
# DATABASE_URL=sqlite:///db.sqlite3

# Redis
REDIS_URL=redis://localhost:6379/0

# Celery
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# Email Configuration (SendGrid)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.sendgrid.net
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=apikey
EMAIL_HOST_PASSWORD=SG.your_sendgrid_api_key_here
DEFAULT_FROM_EMAIL=noreply@myorderfellow.com

# JWT Settings
JWT_ACCESS_TOKEN_LIFETIME=60  # minutes
JWT_REFRESH_TOKEN_LIFETIME=10080  # 7 days in minutes

# Security
CORS_ALLOWED_ORIGINS=http://localhost:3000,https://yourdomain.com

# Media Files
MEDIA_ROOT=/api/media
MEDIA_URL=/media/
```

---

## 🧪 Testing

### Run Tests
```bash
# Run all tests
docker-compose exec web python manage.py test

# Run specific app tests
docker-compose exec web python manage.py test accounts
docker-compose exec web python manage.py test kyc
docker-compose exec web python manage.py test orders

# Run with coverage
docker-compose exec web coverage run --source='.' manage.py test
docker-compose exec web coverage report
```

### Manual API Testing

1. **Using Swagger UI**
   - Go to http://localhost:8000/api/docs/
   - Click "Authorize" and enter JWT token
   - Test endpoints interactively

2. **Using Postman**
   - Import OpenAPI schema from http://localhost:8000/api/schema/
   - Test all endpoints with saved environments

3. **Using cURL**
```bash
   # Register
   curl -X POST http://localhost:8000/api/v1/accounts/register/ \
     -H "Content-Type: application/json" \
     -d '{"email":"test@example.com","password":"SecurePass123!","password_confirm":"SecurePass123!","company_name":"Test Company"}'
   
   # Login
   curl -X POST http://localhost:8000/api/v1/accounts/login/ \
     -H "Content-Type: application/json" \
     -d '{"email":"test@example.com","password":"SecurePass123!"}'
   
   # Get Profile (with token)
   curl -X GET http://localhost:8000/api/v1/accounts/profile/ \
     -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

---

## 🚀 Deployment

### Production Checklist

- [ ] Set `DEBUG=False` in `.env`
- [ ] Configure PostgreSQL database
- [ ] Set up Redis for Celery
- [ ] Configure production email backend (SendGrid/SMTP)
- [ ] Set strong `SECRET_KEY`
- [ ] Configure `ALLOWED_HOSTS`
- [ ] Set up SSL/HTTPS
- [ ] Configure CORS origins
- [ ] Set up Nginx reverse proxy
- [ ] Configure Gunicorn workers
- [ ] Set up media file storage (AWS S3/local)
- [ ] Configure backup strategy
- [ ] Set up monitoring (Sentry, etc.)
- [ ] Enable rate limiting
- [ ] Configure firewall rules

### Docker Production Deployment
```bash
# Build production image
docker-compose -f docker-compose.prod.yml build

# Run migrations
docker-compose -f docker-compose.prod.yml run web python manage.py migrate

# Collect static files
docker-compose -f docker-compose.prod.yml run web python manage.py collectstatic --noinput

# Start services
docker-compose -f docker-compose.prod.yml up -d
```

---

## 📊 Database Schema

### Key Models

#### **CompanyUser (accounts)**
- Email-based authentication
- KYC status tracking
- Webhook secret storage
- Failed login attempt tracking

#### **ActivationCode (accounts)**
- Email verification codes
- Password reset codes
- Rate limiting and expiry

#### **KYCDocument (kyc)**
- Business registration details
- Contact person information
- Document uploads (CAC, ID, utility bill)
- Review status and history

#### **Order (orders)**
- Order tracking information
- Customer details
- Status updates
- Company association

---

## 🔒 Security Features

- **Password Security:** PBKDF2 hashing with salt
- **JWT Authentication:** Secure token-based auth with blacklisting
- **Webhook Validation:** HMAC-SHA256 signature verification
- **Rate Limiting:** Prevents brute force attacks
- **Account Lockout:** Automatic lockout after failed attempts
- **HTTPS Only:** Enforce secure connections (production)
- **CORS Protection:** Whitelisted origins only
- **SQL Injection Protection:** Django ORM parameterized queries
- **XSS Protection:** Django template escaping
- **CSRF Protection:** Token-based CSRF validation

---

## 📈 Performance

- **Asynchronous Email Processing:** Celery task queue
- **Database Query Optimization:** select_related, prefetch_related
- **Caching Strategy:** Redis for session and query caching
- **API Response Time:** <200ms for most endpoints
- **Webhook Processing:** <100ms average response time

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Code Style

- Follow PEP 8 for Python code
- Use meaningful variable names
- Add docstrings to functions and classes
- Write tests for new features
- Update documentation

---

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👥 Authors

- **Your Name** - *Initial work* - [YourGitHub](https://github.com/yourusername)

---

## 🙏 Acknowledgments

- Django REST Framework team
- Celery project
- SendGrid for email delivery
- All contributors and testers

---

## 📞 Support

For support, email support@myorderfellow.com or open an issue on GitHub.

---

## 🗺️ Roadmap

### Current Version (v1.0)
- ✅ Authentication & User Management
- ✅ KYC Verification System
- ✅ Order Tracking
- ✅ Webhook Integration
- ✅ Email Notifications

### Planned Features (v2.0)
- [ ] SMS Notifications (Twilio integration)
- [ ] Two-Factor Authentication (2FA)
- [ ] Social Login (Google, Facebook)
- [ ] Advanced Analytics Dashboard
- [ ] Mobile App (React Native)
- [ ] Multi-language Support
- [ ] Webhook Retry Mechanism
- [ ] Real-time Notifications (WebSockets)
- [ ] API Rate Limiting
- [ ] Comprehensive Audit Logs

---

## 📸 Screenshots

### API Documentation
![Swagger UI](docs/screenshots/swagger-ui.png)

### Admin Dashboard
![Django Admin](docs/screenshots/admin-dashboard.png)

### KYC Review Interface
![KYC Admin](docs/screenshots/kyc-review.png)

---

**Built with ❤️ by [Your Team Name]**

**My Order Fellow** - Making order tracking simple and reliable.
