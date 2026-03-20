# LOKIRA – Smart College Canteen Ordering System

> **Stack:** Python Django · HTML/CSS/JS · SQLite (dev) / PostgreSQL (prod)

---

## ⚡ Quick Start (Development)

### 1. Clone & Setup Environment

```bash
cd lokira
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run Migrations

```bash
python manage.py migrate
```

### 3. Seed Demo Data (Optional)

```bash
python seed_data.py
```

### 4. Start Development Server

```bash
python manage.py runserver
```

Open: **http://localhost:8000**

---

## 🔐 Admin Credentials

| Field     | Value                        |
|-----------|------------------------------|
| User ID   | `DMIce@1202_CANTEEN`         |
| Password  | `DMI1202@palanchur_1202`     |
| URL       | `/admin-panel/login/`        |

---

## 📱 User Flows

### Customer Flow
1. Scan QR code outside canteen → opens `/shop/SHP1234/`
2. Browse menu → add items to cart
3. Click **Checkout** → fill name, email, phone
4. Choose payment: **UPI** or **Online (Razorpay)**
5. Pay → receive **Order ID** via email & SMS
6. Show Order ID at counter to collect food

### Seller Flow
1. Register at `/seller/register/`
2. Wait for Admin approval
3. Login at `/seller/login/`
4. Go to **QR Code** tab → download & print QR
5. Add menu items in **Menu Items** tab
6. Receive & manage orders in **Orders** tab

### Admin Flow
1. Login at `/admin-panel/login/`
2. **Sellers** tab → Approve or Reject registrations
3. **Dashboard** → Monitor orders & revenue
4. **All Shops** → View shop analytics

---

## 🗂 Project Structure

```
lokira/
├── lokira/                  # Django project config
│   ├── settings.py          # All settings
│   ├── urls.py              # Root URL config
│   └── wsgi.py
├── canteen/                 # Main app
│   ├── models.py            # Database models
│   ├── views.py             # All view logic
│   ├── urls.py              # URL routing
│   ├── forms.py             # Django forms
│   ├── utils.py             # QR, Email, SMS, Payment helpers
│   ├── admin.py             # Django admin registration
│   └── migrations/
├── templates/
│   └── canteen/             # All HTML templates
│       ├── base.html
│       ├── landing.html
│       ├── shop_menu.html
│       ├── checkout.html
│       ├── upi_payment.html
│       ├── gateway_payment.html
│       ├── order_success.html
│       ├── seller_register.html
│       ├── seller_login.html
│       ├── seller_dashboard.html
│       ├── seller_products.html
│       ├── seller_orders.html
│       ├── seller_qr.html
│       ├── seller_profile.html
│       ├── admin_login.html
│       ├── admin_dashboard.html
│       ├── admin_sellers.html
│       ├── admin_orders.html
│       └── admin_shops.html
├── static/
│   ├── css/main.css         # Full stylesheet
│   └── js/
│       ├── main.js          # Navbar, alerts
│       └── cart.js          # Cart logic
├── media/                   # Uploaded images, QR codes
├── manage.py
├── seed_data.py             # Demo data seeder
├── requirements.txt
└── README.md
```

---

## 🗄 Database Models

| Model        | Key Fields                                                 |
|--------------|------------------------------------------------------------|
| `Shop`       | shop_id, owner, shop_name, upi_id, status, qr_code        |
| `Category`   | shop, name, order                                          |
| `Product`    | shop, category, name, price, image, is_available, is_veg   |
| `Order`      | order_id, shop, customer_email, customer_phone, total, status |
| `OrderItem`  | order, product, product_name, quantity, subtotal           |
| `Payment`    | order, transaction_id, payment_method, amount, status      |
| `Review`     | shop, rating, comment, customer_name                       |
| `Notification` | order, notification_type, email_sent, sms_sent           |

---

## 💳 Payment Setup

### UPI (Works Out of the Box)
UPI deep links are auto-generated from the shop's UPI ID.
Opens Google Pay / PhonePe / Paytm / BHIM on mobile.

### Razorpay
```python
# lokira/settings.py
RAZORPAY_KEY_ID     = 'rzp_test_xxxxxxxxxxxx'
RAZORPAY_KEY_SECRET = 'your_secret_key'
```

### Stripe
```python
STRIPE_PUBLIC_KEY = 'pk_test_xxxxxxxxxxxx'
STRIPE_SECRET_KEY = 'sk_test_xxxxxxxxxxxx'
```

---

## 📧 Email & SMS Setup

### Gmail SMTP (Email)
```python
EMAIL_HOST_USER     = 'your@gmail.com'
EMAIL_HOST_PASSWORD = 'your-app-password'   # Gmail App Password
```
Enable 2FA on Gmail → Generate App Password → Use here.

### Twilio (SMS)
```python
TWILIO_ACCOUNT_SID  = 'ACxxxxxxxxxxxxxxxx'
TWILIO_AUTH_TOKEN   = 'your_auth_token'
TWILIO_PHONE_NUMBER = '+1234567890'
```
Sign up at twilio.com → Get a free trial number.

---

## 🚀 Production Deployment

### Option A: Gunicorn + Nginx

```bash
pip install gunicorn whitenoise
python manage.py collectstatic
gunicorn lokira.wsgi:application --bind 0.0.0.0:8000
```

**Nginx config snippet:**
```nginx
server {
    listen 80;
    server_name yourdomain.com;

    location /static/ { root /path/to/lokira/staticfiles; }
    location /media/  { root /path/to/lokira; }
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Option B: Railway / Render (One-click)
1. Push to GitHub
2. Connect Railway/Render to repo
3. Set environment variables (see below)
4. Deploy!

### Environment Variables (Production)

```env
SECRET_KEY=your-secure-random-key
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
DATABASE_URL=postgres://user:pass@host:5432/dbname
EMAIL_HOST_USER=your@gmail.com
EMAIL_HOST_PASSWORD=app-password
TWILIO_ACCOUNT_SID=ACxxx
TWILIO_AUTH_TOKEN=xxx
TWILIO_PHONE_NUMBER=+1xxx
RAZORPAY_KEY_ID=rzp_live_xxx
RAZORPAY_KEY_SECRET=xxx
```

### Switch to PostgreSQL
```python
# settings.py
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'lokira_db',
        'USER': 'lokira_user',
        'PASSWORD': 'strong_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

---

## 📲 QR Code Setup

1. Login as Seller → **QR Code** tab
2. Click **Download QR Code**
3. Print and laminate it
4. Place it visibly outside your canteen stall
5. Students scan → menu opens → they order!

---

## 🔧 Order ID Format

```
ORD + YEAR + 6-digit-random
Example: ORD202600123
```

---

## 🧪 Testing Checklist

- [ ] Register a shop → verify Pending status
- [ ] Admin login → Approve the shop
- [ ] Seller login → Add 3 products, get QR code
- [ ] Open shop URL as customer → Add to cart
- [ ] Checkout → fill details → choose UPI
- [ ] Simulate payment → verify Order Success page
- [ ] Check seller dashboard → order appears
- [ ] Update order status (Preparing → Ready)

---

© 2026 LOKIRA – Smart College Canteen Ordering System
