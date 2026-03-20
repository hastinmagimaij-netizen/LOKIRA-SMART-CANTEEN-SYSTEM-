#!/usr/bin/env python
"""
LOKIRA Seed Data Script
Run: python seed_data.py (from the project root)
Creates sample shops, products, and a demo order for testing.
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lokira.settings')
django.setup()

from django.contrib.auth.models import User
from canteen.models import Shop, Category, Product, Order, OrderItem
from canteen.utils import generate_qr_code


def seed():
    print("🌱 Seeding LOKIRA demo data...")

    # Create Seller 1
    if not User.objects.filter(email='spice@demo.com').exists():
        user1 = User.objects.create_user(
            username='spice@demo.com',
            email='spice@demo.com',
            password='demo1234',
            first_name='Rajan Kumar'
        )
        shop1 = Shop.objects.create(
            owner=user1,
            shop_name='Spice Corner',
            owner_name='Rajan Kumar',
            phone='9876543210',
            email='spice@demo.com',
            upi_id='spicecorner@upi',
            description='Authentic South Indian meals, snacks and beverages',
            status='approved',
        )
        generate_qr_code(shop1)
        print(f"  ✓ Shop created: {shop1.shop_name} ({shop1.shop_id})")

        # Categories
        cat1 = Category.objects.create(shop=shop1, name='Meals', order=1)
        cat2 = Category.objects.create(shop=shop1, name='Snacks', order=2)
        cat3 = Category.objects.create(shop=shop1, name='Beverages', order=3)

        # Products
        products = [
            dict(name='Veg Meals', price=80, category=cat1, is_veg=True, description='Rice, sambar, rasam, 3 veg curries, papad, pickle'),
            dict(name='Special Meals', price=100, category=cat1, is_veg=False, description='Rice, chicken curry, sambar, rasam, 2 veg curries'),
            dict(name='Curd Rice', price=40, category=cat1, is_veg=True, description='With pickle and papad'),
            dict(name='Samosa (2 pcs)', price=20, category=cat2, is_veg=True, description='Crispy potato filled samosas'),
            dict(name='Vada (2 pcs)', price=25, category=cat2, is_veg=True, description='Crispy medu vada with chutney'),
            dict(name='Masala Dosa', price=45, category=cat2, is_veg=True, description='With coconut chutney and sambar'),
            dict(name='Filter Coffee', price=20, category=cat3, is_veg=True, description='Traditional South Indian filter coffee'),
            dict(name='Tea', price=15, category=cat3, is_veg=True, description='Ginger / Cardamom / Masala'),
            dict(name='Cold Coffee', price=40, category=cat3, is_veg=True, description='Chilled coffee with milk'),
            dict(name='Lemon Juice', price=25, category=cat3, is_veg=True, description='Fresh squeeze with salt or sugar'),
        ]
        for p in products:
            Product.objects.create(shop=shop1, **p)
        print(f"  ✓ Added {len(products)} products to {shop1.shop_name}")

    # Create Seller 2
    if not User.objects.filter(email='quickbite@demo.com').exists():
        user2 = User.objects.create_user(
            username='quickbite@demo.com',
            email='quickbite@demo.com',
            password='demo1234',
            first_name='Priya Sharma'
        )
        shop2 = Shop.objects.create(
            owner=user2,
            shop_name='Quick Bite',
            owner_name='Priya Sharma',
            phone='9123456789',
            email='quickbite@demo.com',
            upi_id='quickbite@upi',
            description='Fast food, sandwiches, rolls and juices',
            status='approved',
        )
        generate_qr_code(shop2)
        print(f"  ✓ Shop created: {shop2.shop_name} ({shop2.shop_id})")

        cat_fast = Category.objects.create(shop=shop2, name='Fast Food', order=1)
        cat_drinks = Category.objects.create(shop=shop2, name='Drinks', order=2)

        products2 = [
            dict(name='Veg Burger', price=55, category=cat_fast, is_veg=True),
            dict(name='Chicken Roll', price=65, category=cat_fast, is_veg=False),
            dict(name='Veg Sandwich', price=40, category=cat_fast, is_veg=True),
            dict(name='French Fries', price=50, category=cat_fast, is_veg=True),
            dict(name='Paneer Wrap', price=70, category=cat_fast, is_veg=True),
            dict(name='Fresh Lime Soda', price=30, category=cat_drinks, is_veg=True),
            dict(name='Mango Shake', price=50, category=cat_drinks, is_veg=True),
            dict(name='Mineral Water', price=20, category=cat_drinks, is_veg=True),
        ]
        for p in products2:
            Product.objects.create(shop=shop2, **p)
        print(f"  ✓ Added {len(products2)} products to {shop2.shop_name}")

    # Create Seller 3 (Pending)
    if not User.objects.filter(email='newshop@demo.com').exists():
        user3 = User.objects.create_user(
            username='newshop@demo.com',
            email='newshop@demo.com',
            password='demo1234',
            first_name='Arun Vel'
        )
        shop3 = Shop.objects.create(
            owner=user3,
            shop_name='Arun Mess',
            owner_name='Arun Vel',
            phone='9000011111',
            email='newshop@demo.com',
            upi_id='arunmess@upi',
            description='Home-style meals',
            status='pending',
        )
        print(f"  ✓ Pending shop: {shop3.shop_name} ({shop3.shop_id})")

    print("\n✅ Seed complete!")
    print("\n📋 Test Credentials:")
    print("  Admin    → User ID: DMIce@1202_CANTEEN | Password: DMI1202@palanchur_1202")
    print("  Seller 1 → Email: spice@demo.com       | Password: demo1234")
    print("  Seller 2 → Email: quickbite@demo.com   | Password: demo1234")
    print("\n🔗 URLs:")
    shops = Shop.objects.filter(status='approved')
    for s in shops:
        print(f"  {s.shop_name}: http://localhost:8000/shop/{s.shop_id}/")
    print("  Admin Panel: http://localhost:8000/admin-panel/login/")
    print("  Seller Login: http://localhost:8000/seller/login/")


if __name__ == '__main__':
    seed()
