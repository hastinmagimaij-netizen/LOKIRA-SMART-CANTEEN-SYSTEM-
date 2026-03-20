from django.urls import path
from . import views

urlpatterns = [
    # Public
    path('', views.landing, name='landing'),
    path('shop/<str:shop_id>/', views.shop_menu, name='shop_menu'),
    path('shop/<str:shop_id>/checkout/', views.checkout, name='checkout'),
    path('shop/<str:shop_id>/place-order/', views.place_order, name='place_order'),
    path('order/<str:order_id>/success/', views.order_success, name='order_success'),
    path('shop/<str:shop_id>/review/', views.submit_review, name='submit_review'),

    # Payment
    path('payment/upi/<str:order_id>/', views.upi_payment, name='upi_payment'),
    path('payment/gateway/<str:order_id>/', views.gateway_payment, name='gateway_payment'),
    path('payment/verify/', views.verify_payment, name='verify_payment'),
    path('payment/success/<str:order_id>/', views.payment_success, name='payment_success'),

    # Seller Auth
    path('seller/register/', views.seller_register, name='seller_register'),
    path('seller/login/', views.seller_login, name='seller_login'),
    path('seller/logout/', views.seller_logout, name='seller_logout'),

    # Seller Dashboard
    path('seller/dashboard/', views.seller_dashboard, name='seller_dashboard'),
    path('seller/products/', views.seller_products, name='seller_products'),
    path('seller/products/add/', views.add_product, name='add_product'),
    path('seller/products/<int:pk>/edit/', views.edit_product, name='edit_product'),
    path('seller/products/<int:pk>/delete/', views.delete_product, name='delete_product'),
    path('seller/products/<int:pk>/toggle/', views.toggle_product, name='toggle_product'),
    path('seller/orders/', views.seller_orders, name='seller_orders'),
    path('seller/orders/<str:order_id>/update/', views.update_order_status, name='update_order_status'),
    path('seller/qr-code/', views.seller_qr, name='seller_qr'),
    path('seller/profile/', views.seller_profile, name='seller_profile'),

    # Admin
    path('admin-panel/login/', views.admin_login, name='admin_login'),
    path('admin-panel/logout/', views.admin_logout, name='admin_logout'),
    path('admin-panel/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/sellers/', views.admin_sellers, name='admin_sellers'),
    path('admin-panel/sellers/<int:pk>/approve/', views.approve_seller, name='approve_seller'),
    path('admin-panel/sellers/<int:pk>/reject/', views.reject_seller, name='reject_seller'),
    path('admin-panel/orders/', views.admin_orders, name='admin_orders'),
    path('admin-panel/shops/', views.admin_shops, name='admin_shops'),

    # API endpoints
    path('api/cart/count/', views.cart_count, name='cart_count'),
]
