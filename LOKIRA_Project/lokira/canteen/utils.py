import qrcode
import io
import os
from PIL import Image
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
import logging

logger = logging.getLogger(__name__)


def generate_qr_code(shop):
    """Generate QR code for a shop and save it."""
    shop_url = f"{settings.BASE_URL if hasattr(settings, 'BASE_URL') else 'http://localhost:8000'}{shop.get_shop_url()}"
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(shop_url)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="#1a1a2e", back_color="white")
    
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    
    filename = f"qr_{shop.shop_id}.png"
    shop.qr_code.save(filename, ContentFile(buffer.getvalue()), save=True)
    return shop.qr_code


def send_order_confirmation_email(order):
    """Send order confirmation email to customer."""
    try:
        items_list = []
        for item in order.items.all():
            items_list.append(f"• {item.product_name} x{item.quantity} — ₹{item.subtotal}")
        
        items_text = "\n".join(items_list)
        
        subject = f"✅ Order Confirmed! Order ID: {order.order_id}"
        
        text_message = f"""
Hello {order.customer_name or 'Valued Customer'},

Your order at LOKIRA has been confirmed!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧾 ORDER DETAILS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Order ID    : {order.order_id}
Shop        : {order.shop.shop_name}
Date & Time : {order.created_at.strftime('%d %b %Y, %I:%M %p')}

ITEMS ORDERED:
{items_text}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💰 TOTAL AMOUNT: ₹{order.total_amount}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Please show this Order ID at the counter to collect your order.

Thank you for ordering with LOKIRA – Smart College Canteen Ordering System!

Best regards,
Team LOKIRA
        """
        
        send_mail(
            subject=subject,
            message=text_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[order.customer_email],
            fail_silently=True,
        )
        return True
    except Exception as e:
        logger.error(f"Email sending failed: {e}")
        return False


def send_order_sms(order):
    """Send SMS notification via Twilio."""
    try:
        from twilio.rest import Client
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        
        message = (
            f"Your order at LOKIRA is confirmed. "
            f"Order ID: {order.order_id}. "
            f"Total: Rs.{order.total_amount}. "
            f"Shop: {order.shop.shop_name}. "
            f"Show this ID to collect your order."
        )
        
        client.messages.create(
            body=message,
            from_=settings.TWILIO_PHONE_NUMBER,
            to=f"+91{order.customer_phone}"
        )
        return True
    except Exception as e:
        logger.error(f"SMS sending failed: {e}")
        return False


def send_seller_new_order_email(order):
    """Notify seller about new order."""
    try:
        items_list = "\n".join([
            f"• {item.product_name} x{item.quantity} — ₹{item.subtotal}"
            for item in order.items.all()
        ])
        
        subject = f"🔔 New Order Received! {order.order_id}"
        message = f"""
New order received at your canteen!

Order ID  : {order.order_id}
Customer  : {order.customer_name or 'N/A'}
Phone     : {order.customer_phone}
Time      : {order.created_at.strftime('%d %b %Y, %I:%M %p')}

Items:
{items_list}

Total: ₹{order.total_amount}

Log in to your LOKIRA dashboard to manage this order.
        """
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[order.shop.email],
            fail_silently=True,
        )
        return True
    except Exception as e:
        logger.error(f"Seller email failed: {e}")
        return False


def get_upi_link(upi_id, shop_name, amount, order_id):
    """Generate UPI deep link."""
    from urllib.parse import quote
    return (
        f"upi://pay?pa={quote(upi_id)}"
        f"&pn={quote('LOKIRA-' + shop_name)}"
        f"&am={amount}"
        f"&cu=INR"
        f"&tn={quote('Order ' + order_id)}"
    )


def create_razorpay_order(amount, order_id):
    """Create Razorpay order."""
    try:
        import razorpay
        client = razorpay.Client(
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
        )
        data = {
            "amount": int(float(amount) * 100),  # paise
            "currency": "INR",
            "receipt": order_id,
            "notes": {"order_id": order_id}
        }
        return client.order.create(data=data)
    except Exception as e:
        logger.error(f"Razorpay order creation failed: {e}")
        return None


def verify_razorpay_payment(payment_id, order_id, signature):
    """Verify Razorpay payment signature."""
    try:
        import razorpay
        client = razorpay.Client(
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
        )
        client.utility.verify_payment_signature({
            'razorpay_order_id': order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature
        })
        return True
    except Exception:
        return False
