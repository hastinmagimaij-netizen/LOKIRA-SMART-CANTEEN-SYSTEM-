from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.db.models import Sum, Count, Avg
from django.utils import timezone
from datetime import timedelta
import json

from .models import Shop, Product, Order, OrderItem, Payment, Review, Notification, Category
from .forms import (SellerRegistrationForm, SellerLoginForm, ProductForm,
                    ReviewForm, CheckoutForm, ShopProfileForm)
from .utils import (generate_qr_code, send_order_confirmation_email, send_order_sms,
                    send_seller_new_order_email, get_upi_link, create_razorpay_order)


# ─────────────────────────────
# PUBLIC VIEWS
# ─────────────────────────────

def landing(request):
    approved_shops = Shop.objects.filter(status='approved', is_open=True)
    return render(request, 'canteen/landing.html', {'shops': approved_shops})


def shop_menu(request, shop_id):
    shop = get_object_or_404(Shop, shop_id=shop_id, status='approved')
    products = Product.objects.filter(shop=shop).order_by('category', 'name')
    categories = Category.objects.filter(shop=shop)
    reviews = Review.objects.filter(shop=shop).order_by('-created_at')[:10]
    avg_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or 0
    review_form = ReviewForm()

    # cart from session
    cart = request.session.get('cart', {})
    cart_items = []
    cart_total = 0
    for pid, qty in cart.items():
        try:
            p = Product.objects.get(pk=int(pid), shop=shop)
            subtotal = float(p.price) * qty
            cart_items.append({'product': p, 'quantity': qty, 'subtotal': subtotal})
            cart_total += subtotal
        except Product.DoesNotExist:
            pass

    return render(request, 'canteen/shop_menu.html', {
        'shop': shop,
        'products': products,
        'categories': categories,
        'reviews': reviews,
        'avg_rating': round(avg_rating, 1),
        'review_form': review_form,
        'cart_items': cart_items,
        'cart_total': cart_total,
    })


def checkout(request, shop_id):
    shop = get_object_or_404(Shop, shop_id=shop_id, status='approved')
    cart = request.session.get('cart', {})
    if not cart:
        return redirect('shop_menu', shop_id=shop_id)

    cart_items = []
    cart_total = 0
    for pid, qty in cart.items():
        try:
            p = Product.objects.get(pk=int(pid), shop=shop)
            subtotal = float(p.price) * qty
            cart_items.append({'product': p, 'quantity': qty, 'subtotal': subtotal})
            cart_total += subtotal
        except Product.DoesNotExist:
            pass

    form = CheckoutForm()
    return render(request, 'canteen/checkout.html', {
        'shop': shop,
        'cart_items': cart_items,
        'cart_total': cart_total,
        'form': form,
    })


def place_order(request, shop_id):
    shop = get_object_or_404(Shop, shop_id=shop_id, status='approved')
    if request.method != 'POST':
        return redirect('shop_menu', shop_id=shop_id)

    form = CheckoutForm(request.POST)
    cart = request.session.get('cart', {})

    if not cart:
        messages.error(request, 'Your cart is empty.')
        return redirect('shop_menu', shop_id=shop_id)

    if form.is_valid():
        cart_items = []
        cart_total = 0
        for pid, qty in cart.items():
            try:
                p = Product.objects.get(pk=int(pid), shop=shop)
                subtotal = float(p.price) * qty
                cart_items.append({'product': p, 'quantity': qty, 'subtotal': subtotal})
                cart_total += subtotal
            except Product.DoesNotExist:
                pass

        if not cart_items:
            messages.error(request, 'Some items are no longer available.')
            return redirect('shop_menu', shop_id=shop_id)

        order = Order.objects.create(
            shop=shop,
            customer_name=form.cleaned_data['customer_name'],
            customer_email=form.cleaned_data['customer_email'],
            customer_phone=form.cleaned_data['customer_phone'],
            total_amount=cart_total,
            notes=form.cleaned_data.get('notes', ''),
            status='pending',
        )

        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=item['product'],
                product_name=item['product'].name,
                product_price=item['product'].price,
                quantity=item['quantity'],
                subtotal=item['subtotal'],
            )

        payment_method = form.cleaned_data['payment_method']

        # Store order id in session for payment
        request.session['pending_order_id'] = order.order_id
        request.session['cart'] = {}

        if payment_method == 'upi':
            return redirect('upi_payment', order_id=order.order_id)
        else:
            return redirect('gateway_payment', order_id=order.order_id)

    # Re-render checkout with errors
    cart_items = []
    cart_total = 0
    for pid, qty in cart.items():
        try:
            p = Product.objects.get(pk=int(pid), shop=shop)
            subtotal = float(p.price) * qty
            cart_items.append({'product': p, 'quantity': qty, 'subtotal': subtotal})
            cart_total += subtotal
        except Product.DoesNotExist:
            pass

    return render(request, 'canteen/checkout.html', {
        'shop': shop,
        'cart_items': cart_items,
        'cart_total': cart_total,
        'form': form,
    })


def upi_payment(request, order_id):
    order = get_object_or_404(Order, order_id=order_id)
    upi_link = get_upi_link(
        order.shop.upi_id,
        order.shop.shop_name,
        order.total_amount,
        order.order_id
    )
    return render(request, 'canteen/upi_payment.html', {
        'order': order,
        'upi_link': upi_link,
    })


def gateway_payment(request, order_id):
    order = get_object_or_404(Order, order_id=order_id)
    from django.conf import settings
    razorpay_order = create_razorpay_order(order.total_amount, order.order_id)
    return render(request, 'canteen/gateway_payment.html', {
        'order': order,
        'razorpay_order': razorpay_order,
        'razorpay_key': getattr(settings, 'RAZORPAY_KEY_ID', ''),
        'stripe_key': getattr(settings, 'STRIPE_PUBLIC_KEY', ''),
    })


def verify_payment(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        order_id = data.get('order_id')
        transaction_id = data.get('transaction_id', '')
        payment_method = data.get('payment_method', 'upi')

        try:
            order = Order.objects.get(order_id=order_id)
            order.status = 'confirmed'
            order.save()

            Payment.objects.create(
                order=order,
                transaction_id=transaction_id,
                payment_method=payment_method,
                amount=order.total_amount,
                status='completed',
            )

            # Send notifications
            send_order_confirmation_email(order)
            send_order_sms(order)
            send_seller_new_order_email(order)

            Notification.objects.create(
                order=order,
                shop=order.shop,
                notification_type='order_confirmed',
                recipient_email=order.customer_email,
                recipient_phone=order.customer_phone,
                message=f"Order {order.order_id} confirmed",
                email_sent=True,
            )

            return JsonResponse({'success': True, 'order_id': order.order_id})
        except Order.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Order not found'})

    return JsonResponse({'success': False, 'error': 'Invalid request'})


def payment_success(request, order_id):
    order = get_object_or_404(Order, order_id=order_id)
    return redirect('order_success', order_id=order_id)


def order_success(request, order_id):
    order = get_object_or_404(Order, order_id=order_id)
    return render(request, 'canteen/order_success.html', {'order': order})


def submit_review(request, shop_id):
    shop = get_object_or_404(Shop, shop_id=shop_id)
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.shop = shop
            review.save()
            messages.success(request, 'Thank you for your review!')
    return redirect('shop_menu', shop_id=shop_id)


def cart_count(request):
    cart = request.session.get('cart', {})
    count = sum(cart.values())
    return JsonResponse({'count': count})


# ─────────────────────────────
# SELLER AUTH VIEWS
# ─────────────────────────────

def seller_register(request):
    if request.method == 'POST':
        form = SellerRegistrationForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            user = User.objects.create_user(
                username=cd['email'],
                email=cd['email'],
                password=cd['password'],
                first_name=cd['owner_name'],
            )
            shop = Shop.objects.create(
                owner=user,
                shop_name=cd['shop_name'],
                owner_name=cd['owner_name'],
                phone=cd['phone'],
                email=cd['email'],
                upi_id=cd['upi_id'],
                description=cd.get('description', ''),
                status='pending',
            )
            generate_qr_code(shop)
            messages.success(request, 'Registration successful! Awaiting admin approval.')
            return redirect('seller_login')
    else:
        form = SellerRegistrationForm()
    return render(request, 'canteen/seller_register.html', {'form': form})


def seller_login(request):
    if request.method == 'POST':
        form = SellerLoginForm(request.POST)
        if form.is_valid():
            user = authenticate(
                request,
                username=form.cleaned_data['email'],
                password=form.cleaned_data['password']
            )
            if user and hasattr(user, 'shop'):
                login(request, user)
                return redirect('seller_dashboard')
            else:
                messages.error(request, 'Invalid credentials or no shop found.')
    else:
        form = SellerLoginForm()
    return render(request, 'canteen/seller_login.html', {'form': form})


def seller_logout(request):
    logout(request)
    return redirect('seller_login')


# ─────────────────────────────
# SELLER DASHBOARD VIEWS
# ─────────────────────────────

@login_required(login_url='/seller/login/')
def seller_dashboard(request):
    shop = get_object_or_404(Shop, owner=request.user)
    today = timezone.now().date()
    
    orders = Order.objects.filter(shop=shop)
    today_orders = orders.filter(created_at__date=today)
    today_revenue = today_orders.filter(status='confirmed').aggregate(
        total=Sum('total_amount'))['total'] or 0
    total_revenue = orders.filter(status='confirmed').aggregate(
        total=Sum('total_amount'))['total'] or 0
    
    recent_orders = orders.order_by('-created_at')[:10]
    products_count = Product.objects.filter(shop=shop).count()
    
    # Revenue last 7 days
    revenue_data = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        rev = orders.filter(
            created_at__date=day, status='confirmed'
        ).aggregate(total=Sum('total_amount'))['total'] or 0
        revenue_data.append({'date': day.strftime('%d %b'), 'revenue': float(rev)})

    return render(request, 'canteen/seller_dashboard.html', {
        'shop': shop,
        'today_orders': today_orders.count(),
        'today_revenue': today_revenue,
        'total_revenue': total_revenue,
        'recent_orders': recent_orders,
        'products_count': products_count,
        'total_orders': orders.count(),
        'revenue_data': json.dumps(revenue_data),
    })


@login_required(login_url='/seller/login/')
def seller_products(request):
    shop = get_object_or_404(Shop, owner=request.user)
    products = Product.objects.filter(shop=shop).order_by('category', 'name')
    categories = Category.objects.filter(shop=shop)
    return render(request, 'canteen/seller_products.html', {
        'shop': shop, 'products': products, 'categories': categories
    })


@login_required(login_url='/seller/login/')
def add_product(request):
    shop = get_object_or_404(Shop, owner=request.user)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, shop=shop)
        if form.is_valid():
            product = form.save(commit=False)
            product.shop = shop
            product.save()
            messages.success(request, f'"{product.name}" added successfully!')
            return redirect('seller_products')
    else:
        form = ProductForm(shop=shop)
    return render(request, 'canteen/product_form.html', {'form': form, 'shop': shop, 'action': 'Add'})


@login_required(login_url='/seller/login/')
def edit_product(request, pk):
    shop = get_object_or_404(Shop, owner=request.user)
    product = get_object_or_404(Product, pk=pk, shop=shop)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product, shop=shop)
        if form.is_valid():
            form.save()
            messages.success(request, f'"{product.name}" updated successfully!')
            return redirect('seller_products')
    else:
        form = ProductForm(instance=product, shop=shop)
    return render(request, 'canteen/product_form.html', {'form': form, 'shop': shop, 'action': 'Edit', 'product': product})


@login_required(login_url='/seller/login/')
def delete_product(request, pk):
    shop = get_object_or_404(Shop, owner=request.user)
    product = get_object_or_404(Product, pk=pk, shop=shop)
    product.delete()
    messages.success(request, 'Product deleted.')
    return redirect('seller_products')


@login_required(login_url='/seller/login/')
def toggle_product(request, pk):
    shop = get_object_or_404(Shop, owner=request.user)
    product = get_object_or_404(Product, pk=pk, shop=shop)
    product.is_available = not product.is_available
    product.save()
    return JsonResponse({'available': product.is_available})


@login_required(login_url='/seller/login/')
def seller_orders(request):
    shop = get_object_or_404(Shop, owner=request.user)
    orders = Order.objects.filter(shop=shop).order_by('-created_at')
    status_filter = request.GET.get('status', '')
    if status_filter:
        orders = orders.filter(status=status_filter)
    return render(request, 'canteen/seller_orders.html', {
        'shop': shop, 'orders': orders, 'status_filter': status_filter
    })


@login_required(login_url='/seller/login/')
def update_order_status(request, order_id):
    shop = get_object_or_404(Shop, owner=request.user)
    order = get_object_or_404(Order, order_id=order_id, shop=shop)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Order.STATUS_CHOICES):
            order.status = new_status
            order.save()
            messages.success(request, f'Order {order_id} status updated to {new_status}.')
    return redirect('seller_orders')


@login_required(login_url='/seller/login/')
def seller_qr(request):
    shop = get_object_or_404(Shop, owner=request.user)
    if not shop.qr_code:
        generate_qr_code(shop)
        shop.refresh_from_db()
    return render(request, 'canteen/seller_qr.html', {'shop': shop})


@login_required(login_url='/seller/login/')
def seller_profile(request):
    shop = get_object_or_404(Shop, owner=request.user)
    if request.method == 'POST':
        form = ShopProfileForm(request.POST, request.FILES, instance=shop)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('seller_profile')
    else:
        form = ShopProfileForm(instance=shop)
    return render(request, 'canteen/seller_profile.html', {'shop': shop, 'form': form})


# ─────────────────────────────
# ADMIN VIEWS
# ─────────────────────────────

def admin_login(request):
    from django.conf import settings
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        password = request.POST.get('password')
        if user_id == settings.ADMIN_USER_ID and password == settings.ADMIN_PASSWORD:
            request.session['is_lokira_admin'] = True
            return redirect('admin_dashboard')
        else:
            messages.error(request, 'Invalid admin credentials.')
    return render(request, 'canteen/admin_login.html')


def admin_logout(request):
    request.session.pop('is_lokira_admin', None)
    return redirect('admin_login')


def admin_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.session.get('is_lokira_admin'):
            return redirect('admin_login')
        return view_func(request, *args, **kwargs)
    return wrapper


@admin_required
def admin_dashboard(request):
    total_shops = Shop.objects.count()
    pending_shops = Shop.objects.filter(status='pending').count()
    approved_shops = Shop.objects.filter(status='approved').count()
    total_orders = Order.objects.count()
    total_revenue = Order.objects.filter(status='confirmed').aggregate(
        total=Sum('total_amount'))['total'] or 0

    today = timezone.now().date()
    today_orders = Order.objects.filter(created_at__date=today).count()
    today_revenue = Order.objects.filter(
        created_at__date=today, status='confirmed'
    ).aggregate(total=Sum('total_amount'))['total'] or 0

    recent_orders = Order.objects.order_by('-created_at')[:15]
    pending_sellers = Shop.objects.filter(status='pending').order_by('-created_at')

    revenue_data = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        rev = Order.objects.filter(
            created_at__date=day, status='confirmed'
        ).aggregate(total=Sum('total_amount'))['total'] or 0
        revenue_data.append({'date': day.strftime('%d %b'), 'revenue': float(rev)})

    return render(request, 'canteen/admin_dashboard.html', {
        'total_shops': total_shops,
        'pending_shops': pending_shops,
        'approved_shops': approved_shops,
        'total_orders': total_orders,
        'total_revenue': total_revenue,
        'today_orders': today_orders,
        'today_revenue': today_revenue,
        'recent_orders': recent_orders,
        'pending_sellers': pending_sellers,
        'revenue_data': json.dumps(revenue_data),
    })


@admin_required
def admin_sellers(request):
    sellers = Shop.objects.all().order_by('-created_at')
    status_filter = request.GET.get('status', '')
    if status_filter:
        sellers = sellers.filter(status=status_filter)
    return render(request, 'canteen/admin_sellers.html', {
        'sellers': sellers, 'status_filter': status_filter
    })


@admin_required
def approve_seller(request, pk):
    shop = get_object_or_404(Shop, pk=pk)
    shop.status = 'approved'
    shop.save()
    messages.success(request, f'"{shop.shop_name}" has been approved!')
    return redirect('admin_sellers')


@admin_required
def reject_seller(request, pk):
    shop = get_object_or_404(Shop, pk=pk)
    shop.status = 'rejected'
    shop.save()
    messages.warning(request, f'"{shop.shop_name}" has been rejected.')
    return redirect('admin_sellers')


@admin_required
def admin_orders(request):
    orders = Order.objects.all().order_by('-created_at')
    return render(request, 'canteen/admin_orders.html', {'orders': orders})


@admin_required
def admin_shops(request):
    shops = Shop.objects.filter(status='approved').annotate(
        order_count=Count('orders'),
        revenue=Sum('orders__total_amount')
    )
    return render(request, 'canteen/admin_shops.html', {'shops': shops})


@require_POST
def update_cart_session(request):
    """Sync JS cart to Django session."""
    try:
        data = json.loads(request.body)
        cart_data = data.get('cart', {})
        shop_id = data.get('shop_id', '')
        try:
            shop = Shop.objects.get(shop_id=shop_id)
        except Shop.DoesNotExist:
            return JsonResponse({'success': False})
        validated = {}
        for pid, qty in cart_data.items():
            try:
                Product.objects.get(pk=int(pid), shop=shop, is_available=True)
                validated[pid] = int(qty)
            except (Product.DoesNotExist, ValueError):
                pass
        request.session['cart'] = validated
        return JsonResponse({'success': True, 'count': sum(validated.values())})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})
