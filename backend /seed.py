"""Seed initial realistic data across all marketplace entities and support clean demo resets."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import json
import os

from .assets_gen import IMG_DIR, ensure_assets
from .auth import hash_password
from .config import APP_ENV, PAYMENT_GATEWAY_MODE
from .database import init_db, new_id, read_db, transaction, utc_now_iso
from .payments import compute_commission, compute_gateway_signature
from .rate_limit import clear_rate_limits
from .security import encrypt_secret, hash_otp, mask_account, mask_upi


def _today_plus(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def _ts_minus(hours: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(hours=hours)).replace(microsecond=0).isoformat()


def seed_database(force: bool = False) -> None:
    is_prod = APP_ENV == "production"
    if is_prod and force:
        raise RuntimeError("Force database reset is disabled in production.")

    ensure_assets()
    init_db()
    with read_db() as conn:
        prod_count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if prod_count > 0 and not force:
            return

    if force:
        clear_rate_limits()

    now = utc_now_iso()
    farmer_pw = hash_password(os.getenv("DEMO_USER_PASSWORD", "uzhavan-dev-demo-user"))
    consumer_pw = hash_password(os.getenv("DEMO_USER_PASSWORD", "uzhavan-dev-demo-user"))
    delivery_pw = hash_password(os.getenv("DEMO_USER_PASSWORD", "uzhavan-dev-demo-user"))
    admin_pw = hash_password(os.getenv("DEMO_ADMIN_PASSWORD", "uzhavan-dev-demo-admin"))

    def _prod_img(slug: str) -> str:
        return f"/static/images/{slug}.jpg" if (IMG_DIR / f"{slug}.jpg").exists() else f"/static/images/{slug}.svg"

    products = [
        ("prd_tomato", "tomato", "Tomato", "தக்காளி", "vegetables", "kg", 0.25, 5, 22.0, _prod_img("tomato"), "பண்ணையில் பறித்த நாட்டு தக்காளி", "Farm-fresh country tomatoes"),
        ("prd_onion", "onion", "Small Onion (Shallots)", "சின்ன வெங்காயம்", "vegetables", "kg", 0.25, 14, 56.0, _prod_img("onion"), "சுவையான சின்ன வெங்காயம்", "Aromatic Tiruppur shallots"),
        ("prd_brinjal", "brinjal", "Brinjal (Eggplant)", "கத்திரிக்காய்", "vegetables", "kg", 0.25, 6, 34.0, _prod_img("brinjal"), "மென்மையான ஊதா கத்திரிக்காய்", "Tender purple brinjal"),
        ("prd_okra", "okra", "Ladies Finger (Okra)", "வெண்டைக்காய்", "vegetables", "kg", 0.25, 4, 30.0, _prod_img("okra"), "பசுமையான இள வெண்டைக்காய்", "Crisp tender ladies finger"),
        ("prd_potato", "potato", "Potato", "உருளைக்கிழங்கு", "vegetables", "kg", 0.5, 18, 32.0, _prod_img("potato"), "மண் வாசனை உருளைக்கிழங்கு", "Freshly dug highland potatoes"),
        ("prd_carrot", "carrot", "Carrot", "கேரட்", "vegetables", "kg", 0.25, 8, 48.0, _prod_img("carrot"), "இனிப்பான ஊட்டி கேரட்", "Sweet crunchy carrots"),
        ("prd_spinach", "spinach", "Green Spinach (Keerai)", "பசலைக் கீரை", "greens", "kg", 0.25, 2, 28.0, _prod_img("spinach"), "இயற்கை பசலைக் கீரை கட்டு", "Pesticide-free fresh spinach"),
        ("prd_drumstick", "drumstick", "Drumstick (Moringa)", "முருங்கைக்காய்", "vegetables", "kg", 0.25, 7, 45.0, _prod_img("drumstick"), "மரத்தில் பறித்த முருங்கைக்காய்", "Fresh tree-picked moringa pods"),
        ("prd_chilli", "chilli", "Green Chilli", "பச்சை மிளகாய்", "vegetables", "kg", 0.25, 7, 50.0, _prod_img("chilli"), "காரமான பச்சை மிளகாய்", "Spicy farm-fresh green chillies"),
        ("prd_banana", "banana", "Poovan Banana", "பூவன் வாழைப்பழம்", "fruits", "kg", 0.5, 5, 42.0, _prod_img("banana"), "இயற்கையாக பழுத்த வாழைப்பழம்", "Naturally ripened Poovan bananas"),
        ("prd_mango", "mango", "Imam Pasand Mango", "மாம்பழம்", "fruits", "kg", 0.5, 6, 95.0, _prod_img("mango"), "இனிப்பான தோட்டத்து மாம்பழம்", "Juicy orchard mangoes"),
        ("prd_rice", "rice", "Ponni Raw Rice", "பொன்னி அரிசி", "grains", "kg", 1.0, 180, 62.0, _prod_img("rice"), "பழைய பொன்னி பச்சரிசி", "Aged single-origin Ponni rice"),
    ]

    price_rows = []
    markets = [("Koyambedu", "Chennai"), ("Mattuthavani", "Madurai"), ("MGR Wholesale", "Coimbatore")]
    for prod in products:
        pid = prod[0]
        base = prod[8]
        for d_off in range(7):
            rdate = _today_plus(-d_off)
            for m_name, dist in markets:
                factor = 1.0 + ((hash(pid + m_name) % 7) - 3) * 0.03
                modal = round(base * factor, 1)
                price_rows.append((
                    f"ph_{pid}_{dist[:3].lower()}_{d_off}",
                    pid, m_name, dist,
                    round(modal * 0.84, 1), modal, round(modal * 1.18, 1),
                    rdate, "Agmarknet / TN Mandi Reference",
                ))

    settings = [
        ("platform_commission_pct", "5.0", "Platform commission percentage on eligible farmer product subtotals", now),
        ("farmer_registration_fee_inr", "50.0", "One-time farmer onboarding registration fee in INR", now),
        ("express_base_fee_inr", "30.0", "Express individual priority delivery base fee in INR", now),
        ("express_per_km_inr", "1.5", "Express delivery per-km distance rate in INR", now),
        ("economy_group_base_fee_inr", "12.0", "Economy Group Delivery shared base allocation fee in INR", now),
        ("max_group_wait_minutes", "120", "Maximum Economy Group waiting window in minutes before fallback options", now),
        ("default_group_min_kg", "10.0", "Minimum combined kg target to confirm a group delivery cluster", now),
        ("payment_gateway_mode", PAYMENT_GATEWAY_MODE, "Active payment gateway mode (sandbox or razorpay)", now),
    ]

    with transaction() as conn:
        if force:
            for tbl in [
                "rate_limits", "audit_logs", "marketplace_settings", "harvest_reservations",
                "refunds", "cancellation_requests", "support_tickets", "expenses",
                "demand_predictions", "harvest_schedules", "price_history",
                "voice_interactions", "notifications", "reviews",
                "delivery_partner_earnings", "deliveries", "delivery_assignments",
                "farmer_settlements", "farmer_payout_accounts",
                "payment_attempts", "payments", "payment_transactions",
                "order_items", "orders", "parent_orders", "group_orders",
                "stock_movements", "stock_inventory", "wishlists", "product_listings",
                "products", "customer_addresses", "delivery_partner_profiles",
                "consumer_profiles", "farmer_profiles", "users",
            ]:
                conn.execute(f"DELETE FROM {tbl}")

        conn.executemany(
            "INSERT OR IGNORE INTO marketplace_settings (key, value, description, updated_at) VALUES (?,?,?,?)",
            settings,
        )
        conn.executemany(
            "INSERT OR IGNORE INTO products (id, slug, name_en, name_ta, category, unit, default_min_qty_kg, shelf_life_days, base_market_price_inr, image_url, description_ta, description_en) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            products,
        )
        conn.executemany(
            "INSERT OR IGNORE INTO price_history (id, product_id, market_name, district, min_price_inr, modal_price_inr, max_price_inr, recorded_date, source) VALUES (?,?,?,?,?,?,?,?,?)",
            price_rows,
        )

        if is_prod:
            admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
            admin_password = os.getenv("ADMIN_PASSWORD", "")
            if admin_email and admin_password:
                existing_admin = conn.execute(
                    "SELECT id FROM users WHERE email = ?", (admin_email,)
                ).fetchone()
                if not existing_admin:
                    conn.execute(
                        "INSERT INTO users (id, email, phone, password_hash, role, full_name, preferred_language, is_active, mic_consent, location_consent, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            new_id("usr"),
                            admin_email,
                            os.getenv("ADMIN_PHONE", "9000000000").strip(),
                            hash_password(admin_password),
                            "admin",
                            os.getenv("ADMIN_NAME", "Platform Admin").strip(),
                            "en",
                            1,
                            0,
                            0,
                            now,
                        ),
                    )
            return

        # 1. Users (all 4 roles - development demo mode only)
        users = [
            ("usr_farmer_1", "murugan@farm.uz", "9840100101", farmer_pw, "farmer", "முருகன் (Murugan S.)", "ta", 1, 1, 1, now),
            ("usr_farmer_2", "selvi@farm.uz", "9840100102", farmer_pw, "farmer", "செல்வி (Selvi R.)", "ta", 1, 1, 1, now),
            ("usr_farmer_3", "pazhani@farm.uz", "9840100103", farmer_pw, "farmer", "பழனி (Pazhani K.)", "ta", 1, 0, 1, now),
            ("usr_cons_a", "priya@home.uz", "9840200201", consumer_pw, "consumer", "Priya Sundaram (Consumer A)", "en", 1, 0, 1, now),
            ("usr_cons_b", "karthik@home.uz", "9840200202", consumer_pw, "consumer", "Karthik V. (Consumer B)", "en", 1, 0, 1, now),
            ("usr_cons_c", "ananya@home.uz", "9840200203", consumer_pw, "consumer", "Ananya M. (Consumer C)", "ta", 1, 0, 1, now),
            ("usr_cons_d", "ramesh@home.uz", "9840200204", consumer_pw, "consumer", "Ramesh Babu (Consumer D)", "en", 1, 0, 1, now),
            ("usr_del_1", "ravi@delivery.uz", "9840300301", delivery_pw, "delivery_partner", "Ravi Kumar (Delivery Partner)", "ta", 1, 0, 1, now),
            ("usr_del_2", "surya@delivery.uz", "9840300302", delivery_pw, "delivery_partner", "Surya Prakash (Pending Partner)", "en", 1, 0, 0, now),
            ("usr_admin_1", "admin@uzhavan.uz", "9840900900", admin_pw, "admin", "Kavitha N. (Platform Admin)", "en", 1, 0, 0, now),
        ]
        conn.executemany(
            "INSERT INTO users (id, email, phone, password_hash, role, full_name, preferred_language, is_active, mic_consent, location_consent, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            users,
        )

        # 2. FarmerProfiles
        farmers = [
            ("frm_murugan", "usr_farmer_1", "பசுமை வயல் பண்ணை (Pasumai Vayal Farm)", "Padappai", "Kanchipuram", "Padappai Agri Cluster", 12.8850, 80.0250,
             "இயற்கை முறையில் விளைந்த காய்கறிகள் நேரடியாக வீடுகளுக்கு.", "Naturally grown farm-fresh vegetables directly from Padappai.",
             1, "approved", "", "Verified by Kanchipuram FPO", "FPO-KPM-1024", "", 1, "verified", "txn_reg_murugan",
             4.9, 28, 0.25, 35.0, "UZH-101", now),
            ("frm_selvi", "usr_farmer_2", "நல்லூர் கீரை தோட்டம் (Nallur Greens Garden)", "Red Hills", "Tiruvallur", "Red Hills Farm Belt", 13.1900, 80.1800,
             "தினசரி காலை பறித்த கீரை மற்றும் நாட்டு காய்கறிகள்.", "Freshly harvested morning greens and native vegetables.",
             1, "approved", "", "Verified Organic Cluster", "FPO-TVL-2048", "", 1, "verified", "txn_reg_selvi",
             4.8, 19, 0.25, 30.0, "UZH-102", now),
            ("frm_pazhani", "usr_farmer_3", "பொன்னி இயற்கை பண்ணை (Ponni Natural Farm)", "Madurantakam", "Chengalpattu", "Madurantakam Road", 12.5100, 79.8850,
             "பாரம்பரிய நெல் மற்றும் பழ வகைகள்.", "Traditional rice varieties and seasonal fruits.",
             0, "pending", "", "₹50 fee verified; awaiting Admin document approval", "TN-CGP-4412", "", 1, "verified", "txn_reg_pazhani",
             4.6, 5, 0.50, 50.0, "UZH-103", now),
        ]
        conn.executemany(
            """
            INSERT INTO farmer_profiles (
                id, user_id, farm_name, village, district, street_area, latitude, longitude, bio_ta, bio_en,
                is_verified, approval_status, rejection_reason, verification_notes, supporting_doc_ref, supporting_doc_url,
                registration_fee_paid, registration_fee_status, registration_fee_txn_id,
                avg_rating, total_reviews, min_order_kg, delivery_radius_km, missed_call_code, created_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            farmers,
        )

        # Farmer Registration Fee Transactions (₹50 each)
        reg_txns = [
            ("txn_reg_murugan", None, "usr_farmer_1", "farmer_registration", None, 50.0, "INR", "sandbox", "sbx_ord_reg_1", "sbx_pay_reg_1",
             compute_gateway_signature("sbx_ord_reg_1", "sbx_pay_reg_1"), "upi_sandbox", "captured", "reg_idem_1", '{"fee":"farmer_onboarding"}', _ts_minus(120), _ts_minus(120), _ts_minus(120)),
            ("txn_reg_selvi", None, "usr_farmer_2", "farmer_registration", None, 50.0, "INR", "sandbox", "sbx_ord_reg_2", "sbx_pay_reg_2",
             compute_gateway_signature("sbx_ord_reg_2", "sbx_pay_reg_2"), "upi_sandbox", "captured", "reg_idem_2", '{"fee":"farmer_onboarding"}', _ts_minus(100), _ts_minus(100), _ts_minus(100)),
            ("txn_reg_pazhani", None, "usr_farmer_3", "farmer_registration", None, 50.0, "INR", "sandbox", "sbx_ord_reg_3", "sbx_pay_reg_3",
             compute_gateway_signature("sbx_ord_reg_3", "sbx_pay_reg_3"), "upi_sandbox", "captured", "reg_idem_3", '{"fee":"farmer_onboarding"}', _ts_minus(24), _ts_minus(24), _ts_minus(24)),
        ]
        conn.executemany(
            """
            INSERT INTO payment_transactions (
                id, parent_order_id, user_id, purpose, consumer_id, amount_inr, currency, gateway_provider,
                gateway_order_id, gateway_payment_id, gateway_signature, payment_method, status, idempotency_key,
                metadata_json, verified_at, created_at, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            reg_txns,
        )

        # Encrypted private payout accounts for verified farmers
        payout_accts = [
            ("fpa_1", "frm_murugan", "Murugan Subramanian", "Indian Bank", encrypt_secret("60241100991234"), mask_account("60241100991234"), "IDIB000P042",
             encrypt_secret("murugan.farm@okaxis"), mask_upi("murugan.farm@okaxis"), 1, _ts_minus(90), _ts_minus(90)),
            ("fpa_2", "frm_selvi", "Selvi Rajendran", "State Bank of India", encrypt_secret("30982211445678"), mask_account("30982211445678"), "SBIN0004512",
             encrypt_secret("selvi.greens@oksbi"), mask_upi("selvi.greens@oksbi"), 1, _ts_minus(80), _ts_minus(80)),
        ]
        conn.executemany(
            """
            INSERT INTO farmer_payout_accounts (
                id, farmer_id, account_holder_name, bank_name, account_number_encrypted, account_last4,
                ifsc_code, upi_id_encrypted, upi_masked, is_verified, created_at, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            payout_accts,
        )

        # 3. ConsumerProfiles + Saved Addresses
        consumers = [
            ("con_priya", "usr_cons_a", "Anna Nagar 2nd Avenue", "Anna Nagar", "Chennai", 13.0850, 80.2101, "vegetables,greens,fruits", 4500.0, now),
            ("con_karthik", "usr_cons_b", "Anna Nagar East Block C", "Anna Nagar", "Chennai", 13.0890, 80.2180, "vegetables,grains", 3800.0, now),
            ("con_ananya", "usr_cons_c", "Anna Nagar West Extension", "Anna Nagar", "Chennai", 13.0920, 80.1980, "vegetables,fruits,greens", 5000.0, now),
            ("con_ramesh", "usr_cons_d", "Adyar Gandhi Nagar 4th St", "Adyar", "Chennai", 13.0067, 80.2570, "vegetables,grains,pulses", 4200.0, now),
        ]
        conn.executemany(
            "INSERT INTO consumer_profiles (id, user_id, street_area, locality, city, latitude, longitude, dietary_preferences, monthly_budget_inr, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            consumers,
        )

        addresses = [
            ("addr_1", "con_priya", "Home", "Priya Sundaram", "9840200201", "Anna Nagar 2nd Avenue, Flat 4B", "Anna Nagar", "Chennai", "600040", 13.0850, 80.2101, 1, now),
            ("addr_2", "con_priya", "Parents Home", "Sundaram R.", "9840200299", "14th Main Road, Mogappair", "Anna Nagar", "Chennai", "600037", 13.0875, 80.1840, 0, now),
            ("addr_3", "con_karthik", "Home", "Karthik V.", "9840200202", "Anna Nagar East Block C-12", "Anna Nagar", "Chennai", "600102", 13.0890, 80.2180, 1, now),
            ("addr_4", "con_ananya", "Home", "Ananya M.", "9840200203", "Anna Nagar West Extension Plot 8", "Anna Nagar", "Chennai", "600101", 13.0920, 80.1980, 1, now),
            ("addr_5", "con_ramesh", "Home", "Ramesh Babu", "9840200204", "Adyar Gandhi Nagar 4th Street", "Adyar", "Chennai", "600020", 13.0067, 80.2570, 1, now),
        ]
        conn.executemany(
            "INSERT INTO customer_addresses (id, consumer_id, label, recipient_name, phone, street_area, locality, city, pincode, latitude, longitude, is_default, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            addresses,
        )

        # 3b. DeliveryPartnerProfiles
        partners = [
            ("dlv_ravi", "usr_del_1", "12 Pillaiyar Koil St, Koyambedu", "Chennai", "Anna Nagar & Padappai Corridor",
             "mini_van", "TN-09-CR-4821", 250.0, "AADHAAR-VERIFIED-7712", "TN09-20190044123", "",
             "approved", "", 1, None, None, None, 0, 14, now, now),
            ("dlv_surya", "usr_del_2", "45 Velachery Main Road", "Chennai", "Adyar & South Chennai",
             "two_wheeler", "TN-07-BX-1920", 35.0, "DL-PENDING-8821", "TN07-20220019201", "",
             "pending", "", 0, None, None, None, 0, 0, now, now),
        ]
        conn.executemany(
            """
            INSERT INTO delivery_partner_profiles (
                id, user_id, address, city, service_area, vehicle_type, vehicle_registration, max_capacity_kg,
                id_doc_ref, license_number, supporting_doc_url, approval_status, rejection_reason,
                is_online, current_lat, current_lng, last_location_at, location_permission_granted, total_deliveries, created_at, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            partners,
        )

        # Products & PriceHistory already seeded above for both development and production.

        # 6. Active ProductListings (verified farmers Murugan & Selvi) + StockInventory
        listings = [
            ("lst_onion_murugan", "frm_murugan", "prd_onion", "படப்பை சின்ன வெங்காயம்", "Padappai Farm Shallots",
             "இன்று காலை பறித்த சின்ன வெங்காயம்", "Freshly harvested shallots from Padappai",
             52.0, "kg", _today_plus(0), _today_plus(0), _today_plus(6), "Padappai, Kanchipuram", 0.25, 25.0, 1, 1, 0, 0.0,
             "active", "voice", "Grade A", "Clean uniform bulbs (Local CV verified)", _prod_img("onion"), "", 1, _ts_minus(18), _ts_minus(4)),
            ("lst_okra_murugan", "frm_murugan", "prd_okra", "இள வெண்டைக்காய்", "Tender Okra (Ladies Finger)",
             "இன்று காலை பறித்த இள வெண்டைக்காய்", "Crisp okra harvested this morning",
             28.0, "kg", _today_plus(0), _today_plus(0), _today_plus(1), "Padappai, Kanchipuram", 0.25, 10.0, 1, 1, 1, 15.0,
             "active", "manual", "Grade A", "Bright green pods, near expiry surplus alert eligible", _prod_img("okra"), "", 1, _ts_minus(24), _ts_minus(2)),
            ("lst_spinach_selvi", "frm_selvi", "prd_spinach", "நல்லூர் பசலைக் கீரை", "Nallur Fresh Spinach",
             "காலை 6 மணிக்கு அறுவடை செய்த கீரை", "Harvested at 6 AM today in Red Hills",
             24.0, "kg", _today_plus(0), _today_plus(0), _today_plus(1), "Red Hills, Tiruvallur", 0.25, 10.0, 1, 1, 0, 0.0,
             "active", "voice", "Grade A", "Vibrant leafy greens", _prod_img("spinach"), "", 1, _ts_minus(12), _ts_minus(1)),
            ("lst_brinjal_selvi", "frm_selvi", "prd_brinjal", "நாட்டு கத்திரிக்காய்", "Country Purple Brinjal",
             "சுவையான நாட்டு கத்திரிக்காய்", "Fresh purple brinjal directly from Red Hills",
             32.0, "kg", _today_plus(0), _today_plus(0), _today_plus(4), "Red Hills, Tiruvallur", 0.25, 20.0, 1, 1, 0, 0.0,
             "active", "manual", "Grade A", "Glossy skin, zero visible blemishes", _prod_img("brinjal"), "", 1, _ts_minus(14), _ts_minus(3)),
            ("lst_banana_selvi", "frm_selvi", "prd_banana", "பூவன் வாழைப்பழம்", "Poovan Banana",
             "தோட்டத்தில் பழுத்த வாழைப்பழம்", "Naturally ripened Poovan bananas",
             40.0, "kg", _today_plus(-1), _today_plus(-1), _today_plus(3), "Red Hills, Tiruvallur", 0.5, 20.0, 1, 1, 0, 0.0,
             "active", "manual", "Grade A", "Even golden yellow ripeness", _prod_img("banana"), "", 1, _ts_minus(20), _ts_minus(5)),
            ("lst_rice_murugan", "frm_murugan", "prd_rice", "பாரம்பரிய பொன்னி அரிசி", "Traditional Ponni Raw Rice",
             "பண்ணை நேரடி பொன்னி அரிசி", "Direct farm-milled Ponni raw rice",
             58.0, "kg", _today_plus(-5), _today_plus(-5), _today_plus(60), "Padappai, Kanchipuram", 1.0, 50.0, 1, 1, 0, 0.0,
             "active", "manual", "Grade A", "Clean grain, low moisture", _prod_img("rice"), "", 1, _ts_minus(48), _ts_minus(10)),
        ]
        conn.executemany(
            """
            INSERT INTO product_listings (
                id, farmer_id, product_id, title_ta, title_en, description_ta, description_en,
                price_per_kg, unit, harvest_date, available_from, available_until, location_label,
                min_order_kg, max_order_kg, pickup_available, delivery_available, is_surplus_discounted, discount_pct,
                status, created_via, quality_grade, quality_notes, quality_image_url, image_url_custom, confirmed_by_farmer, created_at, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            listings,
        )

        stocks = [
            ("stk_1", "lst_onion_murugan", 80.0, 62.0, 0.0, 15.0, 1, now),
            ("stk_2", "lst_okra_murugan", 35.0, 12.0, 0.0, 15.0, 1, now),
            ("stk_3", "lst_spinach_selvi", 40.0, 31.5, 0.0, 10.0, 1, now),
            ("stk_4", "lst_brinjal_selvi", 60.0, 48.0, 0.0, 12.0, 1, now),
            ("stk_5", "lst_banana_selvi", 50.0, 41.0, 0.0, 10.0, 1, now),
            ("stk_6", "lst_rice_murugan", 250.0, 220.0, 0.0, 30.0, 1, now),
        ]
        conn.executemany(
            "INSERT INTO stock_inventory (id, listing_id, initial_qty_kg, available_qty_kg, reserved_qty_kg, low_stock_threshold_kg, version, updated_at) VALUES (?,?,?,?,?,?,?,?)",
            stocks,
        )
        for _, lid, init_q, avail_q, *_ in stocks:
            conn.execute(
                "INSERT INTO stock_movements (id, listing_id, movement_type, quantity_delta_kg, balance_after_kg, reference_type, reference_id, note, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                (f"smv_{lid}", lid, "initial", avail_q, avail_q, "listing", lid, f"Initial stock seeded ({init_q} kg)", now),
            )

        # 7. Historical ParentOrders, Farmer Suborders, Payments & 5% Commission Settlements
        hist_parent_specs = [
            ("pord_h1", "ORD-2026-001", "con_priya", "express", "doorstep", "Anna Nagar", "Anna Nagar 2nd Avenue, Flat 4B", 13.0850, 80.2101, 104.0, 15.0, 119.0, _ts_minus(72), _ts_minus(48), "482910"),
            ("pord_h2", "ORD-2026-002", "con_karthik", "express", "doorstep", "Anna Nagar", "Anna Nagar East Block C-12", 13.0890, 80.2180, 156.0, 15.0, 171.0, _ts_minus(60), _ts_minus(36), "619304"),
            ("pord_h3", "ORD-2026-003", "con_ananya", "economy_group", "group_hub", "Anna Nagar", "Anna Nagar West Extension Plot 8", 13.0920, 80.1980, 96.0, 10.0, 106.0, _ts_minus(36), _ts_minus(18), "735129"),
            ("pord_h4", "ORD-2026-004", "con_ramesh", "express", "doorstep", "Adyar", "Adyar Gandhi Nagar 4th Street", 13.0067, 80.2570, 120.0, 15.0, 135.0, _ts_minus(24), _ts_minus(12), "904218"),
        ]
        for pid, pcode, cid, dmode, fmode, darea, daddr, dlat, dlng, sub, dfee, tot, c_at, u_at, otp in hist_parent_specs:
            conn.execute(
                """
                INSERT INTO parent_orders (
                    id, parent_order_code, consumer_id, delivery_mode, fulfillment_mode,
                    delivery_area, delivery_address, delivery_lat, delivery_lng,
                    subtotal_inr, delivery_fee_inr, tax_inr, gateway_fee_inr, discount_inr, total_inr,
                    payment_status, order_status, delivery_otp_hash, delivery_otp_code, otp_attempts, otp_verified_at,
                    idempotency_key, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,0,0,0,?,'captured','delivered',?,?,0,?,?,?,?)
                """,
                (pid, pcode, cid, dmode, fmode, darea, daddr, dlat, dlng, sub, dfee, tot, hash_otp(otp, pid), otp, u_at, f"idem_{pid}", c_at, u_at),
            )

        hist_orders = [
            ("ord_hist_1", "UZH-2026-001", "pord_h1", "SUB-2026-001", "con_priya", "frm_murugan", None, "individual", "delivered", 104.0, 15.0, 119.0, "doorstep", "Anna Nagar", "Anna Nagar 2nd Avenue, Flat 4B", "idem_hist_1", _ts_minus(72), _ts_minus(48)),
            ("ord_hist_2", "UZH-2026-002", "pord_h2", "SUB-2026-002", "con_karthik", "frm_murugan", None, "individual", "delivered", 156.0, 15.0, 171.0, "doorstep", "Anna Nagar", "Anna Nagar East Block C-12", "idem_hist_2", _ts_minus(60), _ts_minus(36)),
            ("ord_hist_3", "UZH-2026-003", "pord_h3", "SUB-2026-003", "con_ananya", "frm_selvi", None, "individual", "delivered", 96.0, 10.0, 106.0, "group_hub", "Anna Nagar", "Anna Nagar West Extension Plot 8", "idem_hist_3", _ts_minus(36), _ts_minus(18)),
            ("ord_hist_4", "UZH-2026-004", "pord_h4", "SUB-2026-004", "con_ramesh", "frm_selvi", None, "individual", "delivered", 120.0, 15.0, 135.0, "doorstep", "Adyar", "Adyar Gandhi Nagar 4th Street", "idem_hist_4", _ts_minus(24), _ts_minus(12)),
        ]
        for oid, ocode, pid, scode, cid, fid, gid, otype, ost, sub, dfee, tot, dmode, darea, daddr, ikey, cat, uat in hist_orders:
            comm, net = compute_commission(sub, 5.0)
            stl_status = "settled" if oid in ("ord_hist_1", "ord_hist_2") else "eligible"
            conn.execute(
                """
                INSERT INTO orders (
                    id, order_code, parent_order_id, suborder_code, consumer_id, farmer_id, group_order_id,
                    order_type, status, subtotal_inr, delivery_fee_inr, discount_inr, total_inr,
                    commission_rate_pct, commission_inr, farmer_settlement_inr, settlement_status,
                    delivery_mode, delivery_area, delivery_address, idempotency_key, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,0,?,5.0,?,?,?,?,?,?,?,?,?)
                """,
                (oid, ocode, pid, scode, cid, fid, gid, otype, ost, sub, dfee, tot, comm, net, stl_status, dmode, darea, daddr, ikey, cat, uat),
            )
            conn.execute(
                """
                INSERT INTO farmer_settlements (
                    id, suborder_id, parent_order_id, farmer_id, gross_subtotal_inr, commission_rate_pct,
                    commission_inr, net_settlement_inr, status, hold_reason, payout_ref, settled_at, created_at, updated_at
                ) VALUES (?,?,?,?,?,5.0,?,?,?,'',?,?,?,?)
                """,
                (
                    f"stl_{oid}", oid, pid, fid, sub, comm, net, stl_status,
                    f"SBX-PAYOUT-{oid[-1]}" if stl_status == "settled" else "",
                    uat if stl_status == "settled" else None,
                    cat, uat,
                ),
            )

        hist_items = [
            ("oi_h1", "ord_hist_1", "lst_onion_murugan", "prd_onion", 2.0, 52.0, 104.0),
            ("oi_h2", "ord_hist_2", "lst_onion_murugan", "prd_onion", 3.0, 52.0, 156.0),
            ("oi_h3", "ord_hist_3", "lst_brinjal_selvi", "prd_brinjal", 3.0, 32.0, 96.0),
            ("oi_h4", "ord_hist_4", "lst_banana_selvi", "prd_banana", 3.0, 40.0, 120.0),
        ]
        conn.executemany(
            "INSERT INTO order_items (id, order_id, listing_id, product_id, quantity_kg, unit_price_inr, line_total_inr) VALUES (?,?,?,?,?,?,?)",
            hist_items,
        )

        # Centralized payment_transactions + compatibility payments rows
        for idx, (pid, pcode, cid, _dm, _fm, _da, _dad, _la, _ln, _sub, _df, tot, c_at, u_at, _otp) in enumerate(hist_parent_specs, start=1):
            uid = f"usr_cons_{chr(96 + idx)}"
            gw_oid = f"sbx_ord_h{idx}"
            gw_pid = f"sbx_pay_h{idx}"
            sig = compute_gateway_signature(gw_oid, gw_pid)
            ptxn_id = f"ptxn_h{idx}"
            conn.execute(
                """
                INSERT INTO payment_transactions (
                    id, parent_order_id, user_id, purpose, consumer_id, amount_inr, currency,
                    gateway_provider, gateway_order_id, gateway_payment_id, gateway_signature,
                    payment_method, status, idempotency_key, metadata_json, verified_at, created_at, updated_at
                ) VALUES (?,?,?,'order_payment',?,?,'INR','sandbox',?,?,?,?,?,'idem_' || ?, '{}', ?,?,?)
                """,
                (ptxn_id, pid, uid, cid, tot, gw_oid, gw_pid, sig, "upi_sandbox", "captured", pid, c_at, c_at, u_at),
            )
            conn.execute(
                "INSERT INTO payments (id, order_id, parent_order_id, payment_transaction_id, consumer_id, amount_inr, currency, method, gateway_mode, status, transaction_ref, confirmed_by_user, created_at) VALUES (?,?,?,?,?,?,'INR','upi_sandbox','sandbox','captured',?,1,?)",
                (f"pay_h{idx}", f"ord_hist_{idx}", pid, ptxn_id, cid, tot, f"TXN-SBX-00{idx}", c_at),
            )

        # Historical delivery assignment & earning for Ravi
        conn.execute(
            """
            INSERT INTO delivery_assignments (
                id, assignment_code, delivery_mode, group_order_id, parent_order_id, partner_id, status,
                stops_json, total_weight_kg, total_distance_km, estimated_duration_min, partner_earning_inr,
                pickup_confirmed_at, delivered_at, gps_active, created_at, updated_at
            ) VALUES ('dasg_h4', 'DLV-2026-004', 'express', NULL, 'pord_h4', 'dlv_ravi', 'delivered',
                      '[{"type":"pickup","label":"Nallur Greens Garden","area":"Red Hills"},{"type":"drop","label":"Ramesh Babu","area":"Adyar"}]',
                      3.0, 26.5, 58, 45.0, ?, ?, 0, ?, ?)
            """,
            (_ts_minus(15), _ts_minus(12), _ts_minus(16), _ts_minus(12)),
        )
        conn.execute(
            "INSERT INTO delivery_partner_earnings (id, assignment_id, partner_id, amount_inr, status, payout_ref, settled_at, created_at) VALUES ('dpe_h4','dasg_h4','dlv_ravi',45.0,'settled','SBX-DLV-004',?,?)",
            (_ts_minus(10), _ts_minus(12)),
        )

        hist_reviews = [
            ("rev_1", "ord_hist_1", "con_priya", "frm_murugan", 5, "Super fresh Padappai shallots! Delivered right on time.", "மிகவும் புதிய சின்ன வெங்காயம், நேரத்திற்கு வந்தது.", 1, _ts_minus(40)),
            ("rev_2", "ord_hist_3", "con_ananya", "frm_selvi", 5, "Clean tender brinjals, great farm pricing.", "நல்ல தரமான கத்திரிக்காய், நியாயமான விலை.", 1, _ts_minus(15)),
        ]
        conn.executemany(
            "INSERT INTO reviews (id, order_id, consumer_id, farmer_id, rating, comment_en, comment_ta, verified_purchase, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
            hist_reviews,
        )

        # 8. HarvestSchedules
        harvests = [
            ("hrv_1", "frm_murugan", "prd_carrot", _today_plus(5), 120.0, 15.0, 44.0, "accepting_reservations",
             "அடுத்த வாரம் 120 கிலோ கேரட் அறுவடை தயாராகிறது.", "120 kg sweet carrots ready for harvest next week.", now),
            ("hrv_2", "frm_selvi", "prd_mango", _today_plus(8), 90.0, 10.0, 88.0, "accepting_reservations",
             "தோட்டத்து இமாம் பசந்த் மாம்பழம் முன்பதிவு.", "Orchard Imam Pasand mango pre-harvest reservations.", now),
        ]
        conn.executemany(
            "INSERT INTO harvest_schedules (id, farmer_id, product_id, expected_harvest_date, estimated_qty_kg, reserved_qty_kg, expected_price_per_kg, status, notes_ta, notes_en, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            harvests,
        )
        conn.execute(
            "INSERT INTO harvest_reservations (id, harvest_id, consumer_id, quantity_kg, status, created_at) VALUES (?,?,?,?,?,?)",
            ("hres_1", "hrv_1", "con_priya", 5.0, "reserved", _ts_minus(6)),
        )

        # 9. Expenses
        expenses = [
            ("exp_1", "frm_murugan", "seeds", 450.0, "நாட்டு விதைகள் வாங்கியது", "Native vegetable seeds purchase", _today_plus(-10), _ts_minus(240)),
            ("exp_2", "frm_murugan", "fertilizer", 620.0, "இயற்கை உரம் மற்றும் பஞ்சகவ்யம்", "Organic compost & Panchagavya", _today_plus(-7), _ts_minus(168)),
            ("exp_3", "frm_murugan", "transport", 350.0, "அண்ணா நகர் தொகுப்பு வாகன வாடகை", "Shared cluster transport fuel", _today_plus(-2), _ts_minus(48)),
            ("exp_4", "frm_selvi", "labor", 500.0, "கீரை அறுவடை கூலி", "Morning greens harvest labor", _today_plus(-3), _ts_minus(72)),
        ]
        conn.executemany(
            "INSERT INTO expenses (id, farmer_id, category, amount_inr, description_ta, description_en, expense_date, created_at) VALUES (?,?,?,?,?,?,?,?)",
            expenses,
        )

        # 10. Notifications
        notifs = [
            ("ntf_1", "usr_farmer_1", "குறைந்த இருப்பு எச்சரிக்கை!", "Low Stock Alert: Tender Okra",
             "உங்கள் வெண்டைக்காய் இருப்பு 12 கிலோ மட்டுமே உள்ளது.", "Your Tender Okra stock is down to 12 kg (below 15 kg threshold).",
             "stock", 0, "", _ts_minus(2)),
            ("ntf_2", "usr_farmer_1", "அதிகப்படியான விளைபொருள் எச்சரிக்கை", "Surplus Produce Alert",
             "வெண்டைக்காய் விற்பனை நேரம் முடிய உள்ளது. தள்ளுபடி விற்பனைக்கு தயார்.", "Tender Okra expires soon; 15% surplus discount active to avoid waste.",
             "surplus", 0, "", _ts_minus(1)),
            ("ntf_3", "usr_cons_a", "பண்ணை புதுப்பிப்பு", "Welcome to UzhavanConnect",
             "உங்கள் அருகிலுள்ள விவசாயிகளிடமிருந்து நேரடியாக வாங்குங்கள்.", "Fresh From Farmers. Naturally Yours. Choose Express or Economy Group Delivery at checkout.",
             "system", 0, "", _ts_minus(5)),
        ]
        conn.executemany(
            "INSERT INTO notifications (id, user_id, title_ta, title_en, message_ta, message_en, category, is_read, audio_url, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            notifs,
        )

        # 11. SupportTickets
        tickets = [
            ("tkt_1", "usr_cons_d", "ord_hist_4", "pord_h4", "consumer", "Requesting earlier morning delivery slot",
             "Can Adyar group orders be dispatched before 8:00 AM on weekends?", "question", "", "", "", "", 0.0, "open", "", _ts_minus(10), _ts_minus(10)),
            ("tkt_2", "usr_farmer_3", None, None, "farmer", "Account Verification Document Review",
             "Submitted Madurantakam FPO registration ID #TN-CGP-4412 and ₹50 registration fee for farmer verification.", "question", "", "", "", "", 0.0, "in_review", "Admin reviewing FPO ID", _ts_minus(20), _ts_minus(4)),
        ]
        conn.executemany(
            """
            INSERT INTO support_tickets (
                id, user_id, order_id, parent_order_id, role, subject, description, category,
                dispute_type, evidence_image_url, farmer_response, partner_note, refund_requested_inr,
                status, resolution_note, created_at, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            tickets,
        )

        # 12. VoiceInteractions sample history
        conn.execute(
            "INSERT INTO voice_interactions (id, farmer_id, language, raw_transcript_ta, detected_intent, extracted_json, missing_fields_json, status, listing_id, ai_mode, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                "vi_seed_1", "frm_murugan", "ta",
                "என்னிடம் 80 கிலோ சின்ன வெங்காயம் இருக்கு. ஒரு கிலோ 52 ரூபாய்.",
                "create_listing",
                json.dumps({"product_slug": "onion", "product_name_en": "Small Onion (Shallots)", "product_name_ta": "சின்ன வெங்காயம்", "quantity_kg": 80, "unit": "kg", "price_per_kg": 52}),
                "[]", "confirmed", "lst_onion_murugan", "local_tamil_nlp", _ts_minus(18),
            ),
        )
