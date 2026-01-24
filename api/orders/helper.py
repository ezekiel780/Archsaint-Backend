"""
Order helper functions and utilities.
"""
import re
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from django.utils import timezone
from django.core.exceptions import ValidationError

from .models import Order


def validate_order_id(order_id: str) -> bool:
    """
    Validate order ID format.

    Args:
        order_id: The order ID to validate

    Returns:
        bool: True if valid
    """
    # Allow alphanumeric characters, hyphens, and underscores
    # Minimum 1 character, maximum 255 characters
    pattern = r'^[a-zA-Z0-9\-_]{1,255}$'
    return bool(re.match(pattern, order_id))


def format_currency(amount: float, currency: str = 'USD') -> str:
    """
    Format currency amount with proper symbol and formatting.

    Args:
        amount: The amount to format
        currency: Currency code

    Returns:
        str: Formatted currency string
    """
    currency_symbols = {
        'USD': '$',
        'EUR': '€',
        'GBP': '£',
        'JPY': '¥',
        'CAD': 'C$',
        'AUD': 'A$',
    }

    symbol = currency_symbols.get(currency, currency)

    # Format with 2 decimal places
    formatted_amount = f"{amount:,.2f}"

    # Add symbol based on currency convention
    if currency in ['USD', 'CAD', 'AUD']:
        return f"{symbol}{formatted_amount}"
    else:
        return f"{formatted_amount} {symbol}"


def calculate_order_totals(items: List[Dict], tax_rate: float = 0, shipping_cost: float = 0) -> Dict[str, float]:
    """
    Calculate order totals from line items.

    Args:
        items: List of order items with quantity and price
        tax_rate: Tax rate as decimal (e.g., 0.08 for 8%)
        shipping_cost: Shipping cost

    Returns:
        Dict with subtotal, tax_amount, shipping_amount, and total
    """
    subtotal = 0

    for item in items:
        quantity = item.get('quantity', 1)
        price = item.get('price', 0)
        subtotal += quantity * price

    tax_amount = subtotal * tax_rate
    total = subtotal + tax_amount + shipping_cost

    return {
        'subtotal': round(subtotal, 2),
        'tax_amount': round(tax_amount, 2),
        'shipping_amount': round(shipping_cost, 2),
        'total_amount': round(total, 2)
    }


def get_order_status_display(status: str) -> str:
    """
    Get human-readable order status.

    Args:
        status: The status value

    Returns:
        str: Human-readable status
    """
    status_map = dict(Order.OrderStatus.choices)
    return status_map.get(status, status.title())


def get_payment_status_display(status: str) -> str:
    """
    Get human-readable payment status.

    Args:
        status: The payment status value

    Returns:
        str: Human-readable payment status
    """
    status_map = dict(Order.PaymentStatus.choices)
    return status_map.get(status, status.title())


def parse_tracking_info(tracking_string: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Parse tracking information from a combined string.

    Args:
        tracking_string: String like "UPS: 1Z999AA1234567890" or just tracking number

    Returns:
        Tuple of (carrier, tracking_number)
    """
    if ':' in tracking_string:
        carrier, tracking_number = tracking_string.split(':', 1)
        return carrier.strip(), tracking_number.strip()
    else:
        return None, tracking_string.strip()


def format_tracking_info(carrier: Optional[str], tracking_number: Optional[str]) -> str:
    """
    Format tracking information for display.

    Args:
        carrier: Shipping carrier
        tracking_number: Tracking number

    Returns:
        str: Formatted tracking string
    """
    if carrier and tracking_number:
        return f"{carrier}: {tracking_number}"
    elif tracking_number:
        return tracking_number
    else:
        return "No tracking information"


def get_overdue_orders_threshold() -> int:
    """
    Get the number of days after which an order is considered overdue.

    Returns:
        int: Days threshold
    """
    # This could be made configurable via settings
    return 1  # 1 day


def is_order_overdue(order: Order) -> bool:
    """
    Check if an order is overdue for processing.

    Args:
        order: The order to check

    Returns:
        bool: True if overdue
    """
    if order.order_status not in [Order.OrderStatus.PENDING, Order.OrderStatus.CONFIRMED]:
        return False

    threshold_days = get_overdue_orders_threshold()
    return (timezone.now() - order.order_date).days > threshold_days


def generate_order_summary(order: Order) -> Dict[str, Any]:
    """
    Generate a summary of order information.

    Args:
        order: The order to summarize

    Returns:
        Dict with order summary
    """
    return {
        'order_id': order.order_id,
        'platform': order.platform,
        'customer': order.customer_name or order.customer_email or 'Unknown',
        'status': get_order_status_display(order.order_status),
        'payment_status': get_payment_status_display(order.payment_status),
        'total_amount': order.total_amount,
        'currency': order.currency,
        'order_date': order.order_date,
        'is_overdue': is_order_overdue(order),
        'tracking_info': format_tracking_info(order.carrier, order.tracking_number),
        'days_since_order': (timezone.now() - order.order_date).days
    }


def validate_platform_data(platform: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate platform-specific data based on platform type.

    Args:
        platform: The e-commerce platform
        data: Platform-specific data

    Returns:
        Dict with validation results

    Raises:
        ValidationError: If validation fails
    """
    # Platform-specific validation rules
    platform_validators = {
        'shopify': _validate_shopify_data,
        'woocommerce': _validate_woocommerce_data,
        'magento': _validate_magento_data,
    }

    validator = platform_validators.get(platform.lower())
    if validator:
        return validator(data)
    else:
        # Generic validation for unknown platforms
        return _validate_generic_platform_data(data)


def _validate_shopify_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate Shopify-specific order data."""
    required_fields = ['id', 'created_at', 'total_price']
    missing_fields = [field for field in required_fields if field not in data]

    if missing_fields:
        raise ValidationError(f"Missing required Shopify fields: {', '.join(missing_fields)}")

    return data


def _validate_woocommerce_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate WooCommerce-specific order data."""
    required_fields = ['id', 'date_created', 'total']
    missing_fields = [field for field in required_fields if field not in data]

    if missing_fields:
        raise ValidationError(f"Missing required WooCommerce fields: {', '.join(missing_fields)}")

    return data


def _validate_magento_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate Magento-specific order data."""
    required_fields = ['entity_id', 'created_at', 'grand_total']
    missing_fields = [field for field in required_fields if field not in data]

    if missing_fields:
        raise ValidationError(f"Missing required Magento fields: {', '.join(missing_fields)}")

    return data


def _validate_generic_platform_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Generic validation for unknown platforms."""
    # Basic validation - just ensure it's a dict
    if not isinstance(data, dict):
        raise ValidationError("Platform data must be a dictionary")

    return data


def normalize_platform_order_id(platform: str, order_id: str) -> str:
    """
    Normalize order ID based on platform conventions.

    Args:
        platform: The platform name
        order_id: The original order ID

    Returns:
        str: Normalized order ID
    """
    # Platform-specific normalization
    if platform.lower() == 'shopify':
        # Shopify order IDs are typically just numbers
        return str(order_id).strip()
    elif platform.lower() == 'woocommerce':
        # WooCommerce might have prefixes
        return str(order_id).strip()
    else:
        return str(order_id).strip()


def get_platform_display_name(platform: str) -> str:
    """
    Get human-readable platform name.

    Args:
        platform: Platform identifier

    Returns:
        str: Display name
    """
    platform_names = {
        'shopify': 'Shopify',
        'woocommerce': 'WooCommerce',
        'magento': 'Magento',
        'bigcommerce': 'BigCommerce',
        'ecwid': 'Ecwid',
        'opencart': 'OpenCart',
        'prestashop': 'PrestaShop',
    }

    return platform_names.get(platform.lower(), platform.title())
