"""Management command to seed demo tenants, subscription plans, and test accounts."""

import os
import secrets
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from identity.models import User
from identity.services import hash_password
from tenants.models import Domain, Plan, Tenant, TenantConfig


class Command(BaseCommand):
    help = "Seeds initial demo data including hotel and restaurant tenants, plans, and demo users."

    def handle(self, *args: Any, **options: Any) -> None:
        if not settings.DEBUG and not getattr(settings, "TESTING", False):
            raise CommandError("seed_demo is restricted to development and test environments.")

        self.stdout.write("Starting demo database seeding...")

        with transaction.atomic():
            # 1. Seed Platform Subscription Plans (Design Pricing: 18,000 / 38,000 / 65,000 KES)
            plans_data = [
                {
                    "name": "Starter",
                    "slug": "starter",
                    "monthly_price_minor": 1800000,  # KES 18,000/mo
                    "currency": "KES",
                    "max_rooms": 10,
                    "features": ["lodging", "dining"],
                },
                {
                    "name": "Growth",
                    "slug": "growth",
                    "monthly_price_minor": 3800000,  # KES 38,000/mo
                    "currency": "KES",
                    "max_rooms": 50,
                    "features": [
                        "lodging",
                        "dining",
                        "loyalty",
                        "tableReservations",
                        "qrTableOrdering",
                    ],
                },
                {
                    "name": "Luxury",
                    "slug": "luxury",
                    "monthly_price_minor": 6500000,  # KES 65,000/mo
                    "currency": "KES",
                    "max_rooms": None,
                    "features": [
                        "lodging",
                        "dining",
                        "loyalty",
                        "tableReservations",
                        "qrTableOrdering",
                        "aiConcierge",
                        "splitBill",
                    ],
                },
            ]

            for plan_info in plans_data:
                Plan.objects.update_or_create(
                    slug=plan_info["slug"],
                    defaults=plan_info,
                )
            self.stdout.write(self.style.SUCCESS("✓ Seeded subscription plans"))

            # 2. Seed Hotel Tenant (Serena Mountain Lodge)
            hotel, _ = Tenant.objects.update_or_create(
                slug="serena-mountain",
                defaults={
                    "name": "Serena Mountain Lodge",
                    "business_type": "hotel",
                    "status": "active",
                },
            )
            Domain.objects.update_or_create(
                host="hotela.getstarehe.com",
                defaults={
                    "tenant": hotel,
                    "kind": "platform_subdomain",
                    "is_verified": True,
                    "is_primary": True,
                },
            )
            Domain.objects.update_or_create(
                host="serena-mountain.localhost",
                defaults={
                    "tenant": hotel,
                    "kind": "platform_subdomain",
                    "is_verified": True,
                    "is_primary": False,
                },
            )
            TenantConfig.objects.update_or_create(
                tenant=hotel,
                defaults={
                    "config": {
                        "capabilities": [
                            "lodging",
                            "dining",
                            "loyalty",
                            "favorites",
                            "tableReservations",
                            "qrTableOrdering",
                            "experiences",
                        ],
                        "fulfillment": {
                            "dineIn": True,
                            "roomService": True,
                            "takeaway": False,
                            "delivery": False,
                        },
                        "branding": {
                            "logoUrl": "",
                            "faviconUrl": "",
                            "heroTitle": "Serena Mountain Lodge",
                            "heroSubtitle": "Nestled on the verdant slopes of Mt. Kenya",
                            "primaryColor": "#1b4d3e",
                            "accentColor": "#c5a059",
                        },
                        "contact": {
                            "email": "info@serenamountain.com",
                            "phone": "+254700123456",
                            "address": "Mt. Kenya National Park, Nyeri",
                        },
                    }
                },
            )
            self.stdout.write(self.style.SUCCESS("✓ Seeded Serena Mountain Lodge (Hotel)"))

            from catalog.models import RoomType

            RoomType.unscoped.update_or_create(
                tenant_id=hotel.id,
                slug="deluxe-forest-view",
                defaults={
                    "name": "Deluxe Forest View Room",
                    "description": (
                        "Panoramic balcony overlooking the Mt. Kenya waterhole and canopy."
                    ),
                    "base_occupancy": 2,
                    "max_occupancy": 3,
                    "base_price_minor": 1850000,
                    "currency": "KES",
                    "amenities": ["Balcony", "Fireplace", "En-suite Bathroom", "Wi-Fi"],
                    "images": ["https://images.unsplash.com/photo-1590490360182-c33d57733427"],
                    "is_published": True,
                },
            )
            RoomType.unscoped.update_or_create(
                tenant_id=hotel.id,
                slug="mountain-executive-suite",
                defaults={
                    "name": "Mountain Executive Suite",
                    "description": (
                        "Spacious luxury suite with private terrace, "
                        "timber ceiling, and butler service."
                    ),
                    "base_occupancy": 2,
                    "max_occupancy": 4,
                    "base_price_minor": 3200000,
                    "currency": "KES",
                    "amenities": ["Private Terrace", "Fireplace", "Jacuzzi", "Wi-Fi", "Mini Bar"],
                    "images": ["https://images.unsplash.com/photo-1582719478250-c89cae4dc85b"],
                    "is_published": True,
                },
            )
            self.stdout.write(self.style.SUCCESS("✓ Seeded Hotel Room Types"))

            # 3. Seed Dining-Only Tenant (Talisman Bistro)
            dining, _ = Tenant.objects.update_or_create(
                slug="talisman-bistro",
                defaults={
                    "name": "Talisman Bistro",
                    "business_type": "dining_only",
                    "status": "active",
                },
            )
            Domain.objects.update_or_create(
                host="dining.getstarehe.com",
                defaults={
                    "tenant": dining,
                    "kind": "platform_subdomain",
                    "is_verified": True,
                    "is_primary": True,
                },
            )
            Domain.objects.update_or_create(
                host="talisman-bistro.localhost",
                defaults={
                    "tenant": dining,
                    "kind": "platform_subdomain",
                    "is_verified": True,
                    "is_primary": False,
                },
            )
            TenantConfig.objects.update_or_create(
                tenant=dining,
                defaults={
                    "config": {
                        "capabilities": [
                            "dining",
                            "favorites",
                            "tableReservations",
                            "qrTableOrdering",
                        ],
                        "fulfillment": {
                            "dineIn": True,
                            "takeaway": True,
                            "delivery": False,
                            "roomService": False,
                        },
                        "branding": {
                            "logoUrl": "",
                            "faviconUrl": "",
                            "heroTitle": "Talisman Bistro",
                            "heroSubtitle": "Artisanal Organic Dining in Karen",
                            "primaryColor": "#800020",
                            "accentColor": "#d4af37",
                        },
                        "contact": {
                            "email": "reservations@talismanbistro.com",
                            "phone": "+254711987654",
                            "address": "320 Ngong Road, Karen, Nairobi",
                        },
                    }
                },
            )
            self.stdout.write(self.style.SUCCESS("✓ Seeded Talisman Bistro (Dining-Only)"))

            from dining.models import MenuCategory

            default_categories = [
                ("Breakfast", "breakfast", "Morning coastal breakfast & pastries", 1),
                ("Lunch", "lunch", "Midday plates & coastal grills", 2),
                ("Dinner", "dinner", "Evening signature dining & chef specials", 3),
                ("Combos", "combos", "Sharing platters & curated pairings", 4),
                ("Drinks", "drinks", "Fresh juices, cocktails & cellar selections", 5),
            ]
            for tenant_obj in (hotel, dining):
                for cat_name, cat_slug, cat_desc, order in default_categories:
                    MenuCategory.unscoped.update_or_create(
                        tenant_id=tenant_obj.id,
                        slug=cat_slug,
                        defaults={
                            "name": cat_name,
                            "description": cat_desc,
                            "display_order": order,
                            "is_active": True,
                        },
                    )
            self.stdout.write(self.style.SUCCESS("✓ Seeded Dining Menu Categories"))

            # 4. Seed Platform Super-Admin
            platform_email = os.environ.get("SEED_SUPERADMIN_EMAIL", "superadmin@getstarehe.com")
            if not User.objects.filter(email=platform_email, audience="platform").exists():
                platform_password = os.environ.get(
                    "SEED_SUPERADMIN_PASSWORD"
                ) or secrets.token_urlsafe(16)
                User.objects.create(
                    email=platform_email,
                    password=hash_password(platform_password),
                    audience="platform",
                    tenant=None,
                    first_name="Super",
                    last_name="Admin",
                    is_staff=True,
                    is_superuser=True,
                )
                if not os.environ.get("SEED_SUPERADMIN_PASSWORD"):
                    self.stdout.write(
                        f"  Generated dev password for {platform_email}: {platform_password}"
                    )
            self.stdout.write(self.style.SUCCESS("✓ Seeded platform super-admin"))

            # 5. Seed Hotel Staff & Member Users
            hotel_staff_email = os.environ.get("SEED_STAFF_EMAIL", "manager@hotela.getstarehe.com")
            if not User.objects.filter(
                email=hotel_staff_email, audience="admin", tenant=hotel
            ).exists():
                staff_password = os.environ.get("SEED_STAFF_PASSWORD") or secrets.token_urlsafe(16)
                User.objects.create(
                    email=hotel_staff_email,
                    password=hash_password(staff_password),
                    audience="admin",
                    tenant=hotel,
                    first_name="Juma",
                    last_name="Otieno",
                    is_staff=True,
                )
                if not os.environ.get("SEED_STAFF_PASSWORD"):
                    self.stdout.write(
                        f"  Generated dev password for {hotel_staff_email}: {staff_password}"
                    )

            hotel_guest_email = os.environ.get("SEED_MEMBER_EMAIL", "guest@hotela.getstarehe.com")
            if not User.objects.filter(
                email=hotel_guest_email, audience="member", tenant=hotel
            ).exists():
                member_password = os.environ.get("SEED_MEMBER_PASSWORD") or secrets.token_urlsafe(
                    16
                )
                User.objects.create(
                    email=hotel_guest_email,
                    password=hash_password(member_password),
                    audience="member",
                    tenant=hotel,
                    first_name="Wanjiku",
                    last_name="Kamau",
                )
                if not os.environ.get("SEED_MEMBER_PASSWORD"):
                    self.stdout.write(
                        f"  Generated dev password for {hotel_guest_email}: {member_password}"
                    )
            self.stdout.write(self.style.SUCCESS("✓ Seeded Hotel staff and member guest accounts"))

        self.stdout.write(self.style.SUCCESS("\nDemo database successfully seeded!"))
