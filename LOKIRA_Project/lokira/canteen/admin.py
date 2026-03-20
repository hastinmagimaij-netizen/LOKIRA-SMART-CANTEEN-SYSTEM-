from django.contrib import admin
from .models import Shop, Product, Order, OrderItem, Payment, Review, Notification, Category

@admin.register(Shop)
class ShopAdmin(admin.ModelAdmin):
    list_display = ['shop_name', 'shop_id', 'owner_name', 'status', 'created_at']
    list_filter = ['status']
    search_fields = ['shop_name', 'owner_name', 'email']

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'shop', 'price', 'is_available']
    list_filter = ['is_available', 'is_veg']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_id', 'shop', 'customer_name', 'total_amount', 'status', 'created_at']
    list_filter = ['status']

admin.site.register(OrderItem)
admin.site.register(Payment)
admin.site.register(Review)
admin.site.register(Notification)
admin.site.register(Category)
