"""Isolated interactive live-marketplace demo data store and seed helpers."""
from __future__ import annotations

import json
import sqlite3
from typing import Any

from .database import new_id, read_db, transaction, utc_now_iso

DEMO_PROFILES: dict[str, dict[str, str]] = {
    "farmer": {
        "name": "Murugan Vayal (Demo Farmer)",
        "farm_name": "Murugan Vayal Demo Farm",
        "location": "Padappai, Kanchipuram",
        "phone": "+91 98400 00101 (Demo)",
    },
    "customer": {
        "name": "Priya Sundaram (Demo Customer)",
        "area": "Anna Nagar",
        "address": "24, 2nd Avenue Demo Lane, Anna Nagar, Chennai 600040",
        "phone": "+91 98400 00202 (Demo)",
    },
    "delivery": {
        "name": "Ravi Kumar (Demo Rider)",
        "vehicle": "Electric Cargo Van • TN-09-DEMO-01",
        "hub": "Anna Nagar & Padappai Demo Corridor",
        "phone": "+91 98400 00303 (Demo)",
    },
}

PRESET_DEMO_IMAGES: list[dict[str, str]] = [
    {"label": "Fresh Country Tomatoes", "url": "/static/images/tomato.jpg"},
    {"label": "Small Onions (Shallots)", "url": "/static/images/onion.jpg"},
    {"label": "Purple Brinjal", "url": "/static/images/brinjal.jpg"},
    {"label": "Green Spinach (Keerai)", "url": "/static/images/spinach.jpg"},
    {"label": "Poovan Bananas", "url": "/static/images/banana.jpg"},
    {"label": "Tender Ladies Finger", "url": "/static/images/okra.jpg"},
    {"label": "Hill Carrots", "url": "/static/images/carrot.jpg"},
    {"label": "Farm Potatoes", "url": "/static/images/potato.jpg"},
    {"label": "Green Chillies", "url": "/static/images/chilli.jpg"},
    {"label": "Drumsticks", "url": "/static/images/drumstick.jpg"},
    {"label": "Mango", "url": "/static/images/mango.jpg"},
    {"label": "Traditional Rice", "url": "/static/images/rice.jpg"},
]

ALLOWED_DEMO_CATEGORIES = ("vegetables", "fruits", "greens", "grains")
ALLOWED_ORDER_STATUSES = (
    "Placed",
    "Accepted",
    "Rejected",
    "Packed",
    "Assigned",
    "Picked Up",
    "Out for Delivery",
    "Delivered",
)

INITIAL_DEMO_PRODUCTS: list[tuple[str, str, str, str, float, float, str, str]] = [
    (
        "dprd_tomato",
        "DEMO-PRD-101",
        "Fresh Country Tomatoes",
        "vegetables",
        24.0,
        45.0,
        "Morning-harvested red country tomatoes from our chemical-free Padappai plot.",
        "/static/images/tomato.jpg",
    ),
    (
        "dprd_onion",
        "DEMO-PRD-102",
        "Small Onions (Shallots)",
        "vegetables",
        56.0,
        35.0,
        "Aromatic sambar onions cured naturally for crisp skin and rich flavor.",
        "/static/images/onion.jpg",
    ),
    (
        "dprd_spinach",
        "DEMO-PRD-103",
        "Organic Araikeerai (Spinach)",
        "greens",
        28.0,
        20.0,
        "Hand-bunched leafy greens harvested at dawn and rinsed with borewell water.",
        "/static/images/spinach.jpg",
    ),
    (
        "dprd_banana",
        "DEMO-PRD-104",
        "Nattu Poovan Bananas",
        "fruits",
        44.0,
        30.0,
        "Naturally ripened sweet Poovan banana bunches straight from the orchard.",
        "/static/images/banana.jpg",
    ),
    (
        "dprd_brinjal",
        "DEMO-PRD-105",
        "Purple Glossy Brinjal",
        "vegetables",
        34.0,
        28.0,
        "Tender purple brinjals ideal for ennai kathirikai and daily sambar.",
        "/static/images/brinjal.jpg",
    ),
    (
        "dprd_rice",
        "DEMO-PRD-106",
        "Mappillai Samba Red Rice",
        "grains",
        92.0,
        50.0,
        "Single-origin heirloom red rice milled in small batches without polishing.",
        "/static/images/rice.jpg",
    ),
]


def _seed_initial_rows(conn: sqlite3.Connection) -> None:
    """Insert initial demo products and welcome notification into isolated demo tables."""
    now = utc_now_iso()
    farmer = DEMO_PROFILES["farmer"]
    for pid, pcode, name, category, price, stock, desc, img in INITIAL_DEMO_PRODUCTS:
        conn.execute(
            """
            INSERT INTO live_demo_products (
                id, product_code, farmer_name, farm_name, farm_location,
                name, category, price_per_kg, available_stock_kg, description,
                image_url, is_active, created_at, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,1,?,?)
            """,
            (
                pid,
                pcode,
                farmer["name"],
                farmer["farm_name"],
                farmer["location"],
                name,
                category,
                price,
                stock,
                desc,
                img,
                now,
                now,
            ),
        )
    conn.execute(
        """
        INSERT INTO live_demo_notifications (id, target_role, title, message, order_code, created_at)
        VALUES (?,?,?,?,?,?)
        """,
        (
            new_id("dntf"),
            "all",
            "Live Interactive Demo Ready",
            "Add produce in Farmer Demo, order in Customer Demo (no real payment), then accept & deliver in Delivery Boy Demo.",
            "",
            now,
        ),
    )


def ensure_demo_seeded() -> None:
    """Populate initial demo showcase items automatically if the demo catalog is empty."""
    with transaction() as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM live_demo_products").fetchone()
        if int(row["cnt"] or 0) > 0:
            return
        _seed_initial_rows(conn)


def reset_demo_store() -> dict[str, Any]:
    """Reset ONLY isolated live_demo_* tables without touching any production tables."""
    with transaction() as conn:
        conn.execute("DELETE FROM live_demo_order_items")
        conn.execute("DELETE FROM live_demo_orders")
        conn.execute("DELETE FROM live_demo_notifications")
        conn.execute("DELETE FROM live_demo_products")
        _seed_initial_rows(conn)
    return get_demo_state()


def append_demo_notification(
    conn: sqlite3.Connection,
    target_role: str,
    title: str,
    message: str,
    order_code: str = "",
) -> None:
    """Record a live demo event notification visible across demo portals."""
    conn.execute(
        """
        INSERT INTO live_demo_notifications (id, target_role, title, message, order_code, created_at)
        VALUES (?,?,?,?,?,?)
        """,
        (new_id("dntf"), target_role, title, message, order_code, utc_now_iso()),
    )


def get_demo_state() -> dict[str, Any]:
    """Return full shared state for the interactive live demo portals."""
    ensure_demo_seeded()
    with read_db() as conn:
        products = [
            dict(r)
            for r in conn.execute(
                """
                SELECT * FROM live_demo_products
                WHERE is_active = 1
                ORDER BY created_at DESC, product_code ASC
                """
            ).fetchall()
        ]
        orders_raw = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM live_demo_orders ORDER BY created_at DESC"
            ).fetchall()
        ]
        items_by_order: dict[str, list[dict[str, Any]]] = {}
        if orders_raw:
            all_items = conn.execute("SELECT * FROM live_demo_order_items").fetchall()
            for item in all_items:
                d = dict(item)
                items_by_order.setdefault(d["order_id"], []).append(d)

        orders: list[dict[str, Any]] = []
        for o in orders_raw:
            try:
                o["timeline"] = json.loads(o.get("timeline_json") or "[]")
            except (TypeError, ValueError):
                o["timeline"] = []
            o["items"] = items_by_order.get(o["id"], [])
            orders.append(o)

        notifications = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM live_demo_notifications ORDER BY created_at DESC LIMIT 30"
            ).fetchall()
        ]

    return {
        "demo_mode": True,
        "isolated_store": True,
        "profiles": DEMO_PROFILES,
        "preset_images": PRESET_DEMO_IMAGES,
        "products": products,
        "orders": orders,
        "notifications": notifications,
        "counts": {
            "products": len(products),
            "orders": len(orders),
            "ready_for_delivery": sum(1 for o in orders if o["status"] == "Packed"),
            "active_deliveries": sum(
                1 for o in orders if o["status"] in ("Assigned", "Picked Up", "Out for Delivery")
            ),
            "delivered": sum(1 for o in orders if o["status"] == "Delivered"),
        },
    }
