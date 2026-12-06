"""Comprehensive end-to-end tests for UzhavanConnect (4 roles, payments, 5% settlements, OTP/GPS, voice, grouping & safety)."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

TEST_DB = ROOT / "test_uzhavanconnect.db"
os.environ["UZHAVAN_DB_PATH"] = str(TEST_DB)

from fastapi.testclient import TestClient  # noqa: E402
from backend.config import SECRET_KEY  # noqa: E402
from backend.database import read_db  # noqa: E402
from backend.main import app  # noqa: E402
from backend.seed import seed_database  # noqa: E402


def setup_fresh():
    if TEST_DB.exists():
        TEST_DB.unlink()
    seed_database(force=True)
    return TestClient(app)


def _place_and_verify_sandbox_order(client: TestClient, headers: dict, payload: dict) -> dict:
    resp = client.post("/api/consumer/orders", headers=headers, json=payload)
    assert resp.status_code == 201, resp.text
    created = resp.json()
    po = created["parent_order"]
    assert po["payment_status"] == "pending"
    sign = client.post(
        "/api/payments/sandbox/sign-test-payment",
        headers=headers,
        json={
            "payment_transaction_id": po["payment_transaction_id"],
            "gateway_order_id": po["gateway"]["gateway_order_id"],
        },
    )
    assert sign.status_code == 200, sign.text
    sdata = sign.json()
    ver = client.post(
        "/api/payments/orders/verify",
        headers=headers,
        json={
            "parent_order_id": po["id"],
            "payment_transaction_id": po["payment_transaction_id"],
            "gateway_order_id": sdata["gateway_order_id"],
            "gateway_payment_id": sdata["gateway_payment_id"],
            "gateway_signature": sdata["gateway_signature"],
        },
    )
    assert ver.status_code == 200, ver.text
    return ver.json()


def test_all_entities_exist():
    setup_fresh()
    expected = {
        "users", "farmer_profiles", "consumer_profiles", "delivery_partner_profiles",
        "customer_addresses", "products", "product_listings", "wishlists",
        "stock_inventory", "stock_movements", "parent_orders", "orders", "order_items",
        "group_orders", "delivery_assignments", "deliveries", "delivery_partner_earnings",
        "payment_transactions", "payment_attempts", "payments", "farmer_payout_accounts",
        "farmer_settlements", "cancellation_requests", "refunds", "reviews",
        "notifications", "voice_interactions", "price_history", "harvest_schedules",
        "demand_predictions", "expenses", "support_tickets", "marketplace_settings", "audit_logs",
    }
    with read_db() as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    missing = expected - tables
    assert not missing, f"Missing database tables: {missing}"


def test_thirteen_step_demo_and_aggregation_integrity():
    client = setup_fresh()

    f_login = client.post("/api/auth/demo-login", json={"email": "murugan@farm.uz"}).json()
    f_hdr = {"Authorization": f"Bearer {f_login['access_token']}"}

    tamil = "என்னிடம் 100 கிலோ தக்காளி இருக்கு. ஒரு கிலோ 20 ரூபாய்."
    parsed = client.post("/api/farmer/voice/parse", headers=f_hdr, json={"transcript": tamil, "language": "ta"}).json()
    assert parsed["status"] == "awaiting_confirmation"
    assert parsed["extracted"]["product_slug"] == "tomato"
    assert parsed["extracted"]["quantity_kg"] == 100.0
    assert parsed["extracted"]["price_per_kg"] == 20.0

    # Ensure unconfirmed voice listing is NOT visible to consumers
    c1_login = client.post("/api/auth/demo-login", json={"email": "priya@home.uz"}).json()
    c1_hdr = {"Authorization": f"Bearer {c1_login['access_token']}"}
    mkt_before = client.get("/api/consumer/marketplace?search=Tomato", headers=c1_hdr).json()
    assert len(mkt_before["listings"]) == 0, "Unconfirmed voice listing must never be published!"

    conf = client.post(
        "/api/farmer/voice/confirm",
        headers=f_hdr,
        json={"interaction_id": parsed["interaction_id"], "confirm": True},
    ).json()
    tomato_lid = conf["listing_id"]
    assert conf["status"] == "confirmed"

    group_ids = set()
    for idx, (email, qty) in enumerate([
        ("priya@home.uz", 2.0),
        ("karthik@home.uz", 3.0),
        ("ananya@home.uz", 5.0),
    ]):
        c_auth = client.post("/api/auth/demo-login", json={"email": email}).json()
        c_hdr = {"Authorization": f"Bearer {c_auth['access_token']}"}
        ord_res = _place_and_verify_sandbox_order(
            client,
            c_hdr,
            {
                "items": [{"listing_id": tomato_lid, "quantity_kg": qty}],
                "order_type": "group",
                "delivery_mode": "group_hub",
                "delivery_area": "Anna Nagar",
                "payment_method": "upi_sandbox",
                "confirm_payment": True,
                "idempotency_key": f"test_grp_{idx}",
            },
        )["orders"][0]
        group_ids.add(ord_res["group_order"]["group_order_id"])

    assert len(group_ids) == 1

    f_dash = client.get("/api/farmer/dashboard", headers=f_hdr).json()
    tom_listing = next(l for l in f_dash["listings"] if l["id"] == tomato_lid)
    assert tom_listing["initial_qty_kg"] == 100.0
    assert tom_listing["available_qty_kg"] == 90.0
    assert any(g["current_total_kg"] == 10.0 and g["participant_count"] == 3 and g["status"] == "confirmed" for g in f_dash["group_orders"])

    a_login = client.post("/api/auth/demo-login", json={"email": "admin@uzhavan.uz"}).json()
    a_hdr = {"Authorization": f"Bearer {a_login['access_token']}"}
    overview = client.get("/api/admin/overview", headers=a_hdr).json()
    assert overview["kpis"]["total_aggregated_kg"] >= 10.0
    assert len(overview["demand_predictions"]) > 0


def test_farmer_onboarding_fee_and_admin_verification():
    client = setup_fresh()

    # Register new farmer
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "newfarmer@farm.uz",
            "phone": "9840998877",
            "password": "<TEST_USER_PASSWORD>",
            "role": "farmer",
            "full_name": "Kaveri P.",
            "farm_name": "Kaveri Organic Farm",
            "village": "Thiruvallur",
            "district": "Tiruvallur",
            "supporting_doc_ref": "FPO-TVL-9988",
        },
    )
    assert reg.status_code == 201
    f_data = reg.json()
    f_hdr = {"Authorization": f"Bearer {f_data['access_token']}"}
    farmer_id = f_data["user"]["farmer_profile"]["id"]

    # Unpaid/unapproved farmer cannot create listings
    blocked_lst = client.post(
        "/api/farmer/listings",
        headers=f_hdr,
        json={"product_slug": "tomato", "quantity_kg": 25, "price_per_kg": 30},
    )
    assert blocked_lst.status_code == 403

    # Admin cannot approve before ₹50 registration fee is verified
    a_login = client.post("/api/auth/demo-login", json={"email": "admin@uzhavan.uz"}).json()
    a_hdr = {"Authorization": f"Bearer {a_login['access_token']}"}
    premature_approve = client.post(
        f"/api/admin/farmers/{farmer_id}/verify",
        headers=a_hdr,
        json={"approval_status": "approved"},
    )
    assert premature_approve.status_code == 400

    # Initiate ₹50 fee
    init_fee = client.post("/api/payments/farmer-registration/initiate", headers=f_hdr)
    assert init_fee.status_code == 200
    fee_info = init_fee.json()
    assert fee_info["amount_inr"] == 50.0

    # Tampered signature must fail
    bad_verify = client.post(
        "/api/payments/farmer-registration/verify",
        headers=f_hdr,
        json={
            "payment_transaction_id": fee_info["payment_transaction_id"],
            "gateway_order_id": fee_info["gateway"]["gateway_order_id"],
            "gateway_payment_id": "fake_pay",
            "gateway_signature": "forged_sig",
        },
    )
    assert bad_verify.status_code == 400

    # Signed sandbox verification succeeds, but farmer STILL awaits Admin approval
    signed = client.post(
        "/api/payments/sandbox/sign-test-payment",
        headers=f_hdr,
        json={
            "payment_transaction_id": fee_info["payment_transaction_id"],
            "gateway_order_id": fee_info["gateway"]["gateway_order_id"],
        },
    ).json()
    good_verify = client.post(
        "/api/payments/farmer-registration/verify",
        headers=f_hdr,
        json={
            "payment_transaction_id": fee_info["payment_transaction_id"],
            "gateway_order_id": signed["gateway_order_id"],
            "gateway_payment_id": signed["gateway_payment_id"],
            "gateway_signature": signed["gateway_signature"],
        },
    )
    assert good_verify.status_code == 200
    assert good_verify.json()["registration_fee_status"] == "verified"

    # Admin approves now
    approve = client.post(
        f"/api/admin/farmers/{farmer_id}/verify",
        headers=a_hdr,
        json={"approval_status": "approved", "verification_notes": "FPO verified"},
    )
    assert approve.status_code == 200

    # Now farmer can publish manually AND update/delete
    pub = client.post(
        "/api/farmer/listings",
        headers=f_hdr,
        json={"product_slug": "tomato", "quantity_kg": 40, "unit": "kg", "price_per_kg": 25},
    )
    assert pub.status_code == 201
    lid = pub.json()["listing_id"]
    upd = client.patch(f"/api/farmer/listings/{lid}", headers=f_hdr, json={"available_qty_kg": 45, "price_per_kg": 24})
    assert upd.status_code == 200
    dele = client.delete(f"/api/farmer/listings/{lid}", headers=f_hdr)
    assert dele.status_code == 200


def test_multifarmer_cart_centralized_payment_5pct_commission_and_delivery_otp_gps():
    client = setup_fresh()

    c_login = client.post("/api/auth/demo-login", json={"email": "priya@home.uz"}).json()
    c_hdr = {"Authorization": f"Bearer {c_login['access_token']}"}
    m_login = client.post("/api/auth/demo-login", json={"email": "murugan@farm.uz"}).json()
    m_hdr = {"Authorization": f"Bearer {m_login['access_token']}"}
    s_login = client.post("/api/auth/demo-login", json={"email": "selvi@farm.uz"}).json()
    s_hdr = {"Authorization": f"Bearer {s_login['access_token']}"}

    # Customer browses marketplace & gets items from TWO different farmers (Murugan & Selvi)
    mkt = client.get("/api/consumer/marketplace", headers=c_hdr).json()
    onion_murugan = next(l for l in mkt["listings"] if l["slug"] == "onion")
    spinach_selvi = next(l for l in mkt["listings"] if l["slug"] == "spinach")

    # Verify farmer details never expose private UPI/bank payout fields
    f_public = client.get(f"/api/consumer/farmers/{onion_murugan['farmer_id']}", headers=c_hdr).json()["farmer"]
    assert "account_number" not in f_public and "upi_id" not in f_public

    # Quote Express vs Economy Group
    quote = client.post(
        "/api/consumer/checkout/quote",
        headers=c_hdr,
        json={"items": [
            {"listing_id": onion_murugan["id"], "quantity_kg": 2.0},
            {"listing_id": spinach_selvi["id"], "quantity_kg": 1.0},
        ]},
    ).json()
    assert quote["farmer_count"] == 2
    assert quote["express"]["delivery_fee_inr"] > quote["economy_group"]["delivery_fee_inr"]

    # Place ONE centralized Express checkout across both farmers and verify payment
    co_data = _place_and_verify_sandbox_order(
        client,
        c_hdr,
        {
            "items": [
                {"listing_id": onion_murugan["id"], "quantity_kg": 2.0},
                {"listing_id": spinach_selvi["id"], "quantity_kg": 1.0},
            ],
            "order_type": "express",
            "delivery_mode": "express",
            "payment_method": "upi_sandbox",
            "confirm_payment": True,
            "idempotency_key": "multi_farmer_express_1",
        },
    )
    parent = co_data["parent_order"]
    suborders = co_data["orders"]
    assert len(suborders) == 2, "Must split into 2 separate farmer suborders!"

    # Check 5% commission calculation strictly on product subtotals
    for sub in suborders:
        expected_comm = round(sub["subtotal_inr"] * 0.05, 2)
        assert sub["commission_inr"] == expected_comm
        assert sub["farmer_settlement_inr"] == round(sub["subtotal_inr"] - expected_comm, 2)

    # Check isolation: Murugan sees only his suborder, Selvi sees only hers
    m_dash = client.get("/api/farmer/dashboard", headers=m_hdr).json()
    s_dash = client.get("/api/farmer/dashboard", headers=s_hdr).json()
    assert all(o["farmer_id"] == m_dash["farmer"]["id"] for o in m_dash["orders"])
    assert all(o["farmer_id"] == s_dash["farmer"]["id"] for o in s_dash["orders"])

    # Pending delivery partner (Surya) must be blocked from assignments
    surya = client.post("/api/auth/demo-login", json={"email": "surya@delivery.uz"}).json()
    surya_hdr = {"Authorization": f"Bearer {surya['access_token']}"}
    assert client.post("/api/delivery/availability", headers=surya_hdr, json={"is_online": True}).status_code == 403

    # Approved partner Ravi accepts Express assignment
    ravi = client.post("/api/auth/demo-login", json={"email": "ravi@delivery.uz"}).json()
    ravi_hdr = {"Authorization": f"Bearer {ravi['access_token']}"}
    d_dash = client.get("/api/delivery/dashboard", headers=ravi_hdr).json()
    asg = next(a for a in d_dash["available_requests"] if a["parent_order_id"] == parent["id"])

    assert client.post(f"/api/delivery/assignments/{asg['id']}/accept", headers=ravi_hdr).status_code == 200

    # GPS sharing MUST fail before pickup confirmation
    pre_gps = client.post(
        f"/api/delivery/assignments/{asg['id']}/location",
        headers=ravi_hdr,
        json={"permission_granted": True, "latitude": 13.05, "longitude": 80.20},
    )
    assert pre_gps.status_code == 400

    # Confirm pickup -> share real GPS -> verify invalid OTP fails -> verify valid OTP succeeds & stops GPS
    assert client.post(f"/api/delivery/assignments/{asg['id']}/confirm-pickup", headers=ravi_hdr).status_code == 200
    gps_ok = client.post(
        f"/api/delivery/assignments/{asg['id']}/location",
        headers=ravi_hdr,
        json={"permission_granted": True, "latitude": 13.0712, "longitude": 80.2055},
    )
    assert gps_ok.status_code == 200 and gps_ok.json()["gps_active"] is True

    bad_otp = client.post(f"/api/delivery/assignments/{asg['id']}/verify-otp", headers=ravi_hdr, json={"otp": "000000"})
    assert bad_otp.status_code == 400

    good_otp = client.post(
        f"/api/delivery/assignments/{asg['id']}/verify-otp",
        headers=ravi_hdr,
        json={"otp": parent["delivery_otp"]},
    )
    assert good_otp.status_code == 200
    assert good_otp.json()["gps_active"] is False

    # Confirm settlements are now 'eligible' and GPS is off
    m_stl = client.get("/api/farmer/settlements", headers=m_hdr).json()["settlements"]
    assert any(st["suborder_id"] == suborders[0]["order_id"] and st["status"] == "eligible" for st in m_stl)


def test_bilingual_voice_idempotency_partial_cancel_and_webhook():
    client = setup_fresh()
    f_login = client.post("/api/auth/demo-login", json={"email": "murugan@farm.uz"}).json()
    f_hdr = {"Authorization": f"Bearer {f_login['access_token']}"}
    c_login = client.post("/api/auth/demo-login", json={"email": "priya@home.uz"}).json()
    c_hdr = {"Authorization": f"Bearer {c_login['access_token']}"}
    a_login = client.post("/api/auth/demo-login", json={"email": "admin@uzhavan.uz"}).json()
    a_hdr = {"Authorization": f"Bearer {a_login['access_token']}"}

    # English voice parsing + unit extraction
    en_voice = client.post(
        "/api/farmer/voice/parse",
        headers=f_hdr,
        json={"transcript": "I have 30 kg onions at 35 rupees per kg", "language": "en"},
    ).json()
    assert en_voice["status"] == "awaiting_confirmation"
    assert en_voice["extracted"]["product_slug"] == "onion"
    assert en_voice["extracted"]["quantity_kg"] == 30.0
    assert en_voice["extracted"]["price_per_kg"] == 35.0

    # Audio transcription endpoint must fail honestly (503) without external speech credentials
    aud_resp = client.post(
        "/api/farmer/voice/transcribe",
        headers=f_hdr,
        files={"audio": ("sample.webm", b"dummy", "audio/webm")},
        data={"language": "ta"},
    )
    assert aud_resp.status_code == 503

    # Oversell protection + fixed idempotency protection
    mkt = client.get("/api/consumer/marketplace", headers=c_hdr).json()
    onion = next(l for l in mkt["listings"] if l["slug"] == "onion")
    assert client.post(
        "/api/consumer/orders",
        headers=c_hdr,
        json={"items": [{"listing_id": onion["id"], "quantity_kg": 999}], "order_type": "individual", "confirm_payment": True},
    ).status_code == 409

    ok_ord = _place_and_verify_sandbox_order(
        client,
        c_hdr,
        {"items": [{"listing_id": onion["id"], "quantity_kg": 4.0}], "order_type": "individual", "confirm_payment": True, "idempotency_key": "uniq_1"},
    )
    oid = ok_ord["orders"][0]["order_id"]

    # Duplicate idempotency_key must cleanly return 409
    dup_ord = client.post(
        "/api/consumer/orders",
        headers=c_hdr,
        json={"items": [{"listing_id": onion["id"], "quantity_kg": 4.0}], "order_type": "individual", "confirm_payment": True, "idempotency_key": "uniq_1"},
    )
    assert dup_ord.status_code == 409

    # Partial cancellation request -> Admin approves -> restores 1.5 kg & recalculates 5% settlement
    client.get("/api/consumer/orders", headers=c_hdr).json()
    with read_db() as conn:
        oi_id = conn.execute("SELECT id FROM order_items WHERE order_id = ?", (oid,)).fetchone()["id"]
    creq = client.post(
        f"/api/consumer/orders/{oid}/cancel-request",
        headers=c_hdr,
        json={"request_type": "partial", "order_item_id": oi_id, "cancel_qty_kg": 1.5, "reason": "Ordered extra by mistake"},
    )
    assert creq.status_code == 201
    cr_id = creq.json()["cancellation_request_id"]

    dec = client.post(
        f"/api/admin/cancellations/{cr_id}/decide",
        headers=a_hdr,
        json={"approve": True, "admin_note": "Partial refund approved"},
    )
    assert dec.status_code == 200
    assert dec.json()["refund_amount_inr"] == 78.0

    # Verify stock restored from 58 -> 59.5 kg
    mkt_after = client.get("/api/consumer/marketplace", headers=c_hdr).json()
    onion_after = next(l for l in mkt_after["listings"] if l["id"] == onion["id"])
    assert onion_after["available_qty_kg"] == 59.5

    # Signed webhook verification test
    payload_bytes = json.dumps({"event": "payment.captured", "gateway_order_id": "sbx_ord_h1", "gateway_payment_id": "sbx_pay_wh1"}).encode("utf-8")
    wh_sig = hmac.new(f"sandbox_{SECRET_KEY}".encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
    wh_res = client.post("/api/payments/webhook", content=payload_bytes, headers={"X-Uzhavan-Signature": wh_sig})
    assert wh_res.status_code == 200

    # Public marketplace preview + Profile update + Daily Reports & Excel (.xlsx) Export
    prev = client.get("/api/marketplace-preview")
    assert prev.status_code == 200 and len(prev.json()["listings"]) >= 5

    prof = client.patch("/api/auth/profile", headers=c_hdr, json={"locality": "Adyar", "monthly_budget_inr": 5200})
    assert prof.status_code == 200
    assert prof.json()["user"]["consumer_profile"]["locality"] == "Adyar"

    adm_rep = client.get("/api/admin/reports/daily", headers=a_hdr)
    assert adm_rep.status_code == 200 and adm_rep.json()["summary"]["total_orders"] >= 4

    adm_xlsx = client.get("/api/admin/reports/daily/export?format=xlsx", headers=a_hdr)
    assert adm_xlsx.status_code == 200
    assert adm_xlsx.content[:2] == b"PK", "Exported Excel file must be a valid OOXML .xlsx zip archive"

    frm_xlsx = client.get("/api/farmer/reports/daily/export?format=xlsx", headers=f_hdr)
    assert frm_xlsx.status_code == 200
    assert frm_xlsx.content[:2] == b"PK"


def test_voice_category_extraction_and_manual_independence():
    client = setup_fresh()
    f_login = client.post("/api/auth/demo-login", json={"email": "murugan@farm.uz"}).json()
    f_hdr = {"Authorization": f"Bearer {f_login['access_token']}"}

    cases = [
        ("என்னிடம் 25 கிலோ தக்காளி இருக்கிறது. ஒரு கிலோ 28 ரூபாய்.", "ta", "tomato", "vegetables"),
        ("என்னிடம் 15 கட்டு கீரை இருக்கிறது. ஒரு கட்டு 18 ரூபாய்.", "ta", "spinach", "greens"),
        ("I have 40 dozen bananas at 55 rupees per dozen", "en", "banana", "fruits"),
        ("I have 60 kg ponni rice at 72 rupees per kg", "en", "rice", "grains"),
    ]
    for transcript, lang, expected_slug, expected_cat in cases:
        res = client.post(
            "/api/farmer/voice/parse",
            headers=f_hdr,
            json={"transcript": transcript, "language": lang},
        )
        assert res.status_code == 200, res.text
        data = res.json()
        assert data["language"] == lang
        assert data["extracted"]["product_slug"] == expected_slug
        assert data["extracted"]["category"] == expected_cat
        assert data["status"] == "awaiting_confirmation"

    # Manual product listing remains completely independent of voice/AI
    manual = client.post(
        "/api/farmer/listings",
        headers=f_hdr,
        json={"product_slug": "carrot", "quantity_kg": 22.0, "unit": "kg", "price_per_kg": 44.0},
    )
    assert manual.status_code == 201, manual.text
    manual_id = manual.json()["listing_id"]
    dash = client.get("/api/farmer/dashboard", headers=f_hdr).json()
    manual_row = next(l for l in dash["listings"] if l["id"] == manual_id)
    assert manual_row["created_via"] == "manual"


def test_phase_a_security_and_hardening():
    import base64
    from io import BytesIO
    from PIL import Image
    import backend.config as cfg
    from backend.security import _derive_v1_keys, _v1_keystream, decrypt_secret, encrypt_secret, migrate_secret_to_v2

    # A10: Fernet v2$ encryption + legacy v1$ decrypt & migration test
    enc_v2 = encrypt_secret("998877665544")
    assert enc_v2.startswith("v2$"), f"Expected v2$ prefix, got {enc_v2}"
    assert decrypt_secret(enc_v2) == "998877665544"

    # Build a legacy v1$ token using the old stream-cipher format and verify decrypt + migrate
    nonce = b"0123456789abcdef"
    raw_pt = b"legacy.upi@oksbi"
    enc_k, mac_k = _derive_v1_keys()
    ks = _v1_keystream(enc_k, nonce, len(raw_pt))
    ct = bytes(a ^ b for a, b in zip(raw_pt, ks))
    tag = hmac.new(mac_k, nonce + ct, hashlib.sha256).digest()
    v1_token = "v1$" + base64.urlsafe_b64encode(nonce + tag + ct).decode("ascii")
    assert decrypt_secret(v1_token) == "legacy.upi@oksbi"
    migrated, did_migrate = migrate_secret_to_v2(v1_token)
    assert did_migrate is True and migrated.startswith("v2$")
    assert decrypt_secret(migrated) == "legacy.upi@oksbi"

    # A4: Production config validation rejects missing/short/placeholder secrets and missing origins
    for bad_kwargs in [
        dict(env="production", secret_key="", payout_key="x" * 40, allowed_origins=["https://app.example.com"]),
        dict(env="production", secret_key="short", payout_key="x" * 40, allowed_origins=["https://app.example.com"]),
        dict(env="production", secret_key="change-this-secret-key-in-production-extra", payout_key="x" * 40, allowed_origins=["https://app.example.com"]),
        dict(env="production", secret_key="a" * 36, payout_key="<SET_PAYOUT>", allowed_origins=["https://app.example.com"]),
        dict(env="production", secret_key="a" * 36, payout_key="b" * 36, allowed_origins=[]),
    ]:
        raised = False
        try:
            cfg.validate_production_settings(**bad_kwargs)
        except RuntimeError:
            raised = True
        assert raised, f"Expected RuntimeError for invalid prod settings: {bad_kwargs}"

    # Valid production config succeeds
    cfg.validate_production_settings(
        env="production",
        secret_key="a" * 40,
        payout_key="b" * 40,
        allowed_origins=["https://uzhavanconnect.example.com"],
    )

    client = setup_fresh()

    # A3 & A9: Health includes demo_mode and responses include security headers
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["demo_mode"] is True
    assert h.headers.get("X-Content-Type-Options") == "nosniff"
    assert h.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "microphone=(self)" in (h.headers.get("Permissions-Policy") or "")
    assert "geolocation=(self)" in (h.headers.get("Permissions-Policy") or "")

    # A6: Telephony requires TELEPHONY_SECRET in demo mode and is blocked in production
    orig_tel = cfg.TELEPHONY_SECRET
    orig_env = cfg.APP_ENV
    try:
        cfg.TELEPHONY_SECRET = "tel_secret_123"
        assert client.post("/api/telephony/missed-call", json={"farmer_phone": "9840100101"}).status_code == 401
        ok_tel = client.post(
            "/api/telephony/missed-call",
            headers={"X-Telephony-Secret": "tel_secret_123"},
            json={"farmer_phone": "9840100101", "spoken_tamil": "என்னிடம் 10 கிலோ தக்காளி இருக்கு. ஒரு கிலோ 25 ரூபாய்."},
        )
        assert ok_tel.status_code == 200

        # Simulate production mode gating for demo endpoints & telephony
        cfg.APP_ENV = "production"
        assert client.get("/api/health").json()["demo_mode"] is False
        assert client.post("/api/demo/reset").status_code == 403
        assert client.post("/api/auth/demo-login", json={"email": "admin@uzhavan.uz"}).status_code == 403
        assert client.post("/api/telephony/missed-call", headers={"X-Telephony-Secret": "tel_secret_123"}, json={}).status_code == 403
    finally:
        cfg.TELEPHONY_SECRET = orig_tel
        cfg.APP_ENV = orig_env

    # A7: Upload validation rejects SVG/HTML and allows valid PNG/JPG with random filename + nosniff header
    f_login = client.post("/api/auth/demo-login", json={"email": "murugan@farm.uz"}).json()
    f_hdr = {"Authorization": f"Bearer {f_login['access_token']}"}
    f_dash = client.get("/api/farmer/dashboard", headers=f_hdr).json()
    lid = f_dash["listings"][0]["id"]

    svg_resp = client.post(
        f"/api/farmer/listings/{lid}/photo",
        headers=f_hdr,
        files={"file": ("evil.svg", b"<svg xmlns='http://www.w3.org/2000/svg'></svg>", "image/svg+xml")},
    )
    assert svg_resp.status_code == 400

    html_resp = client.post(
        f"/api/farmer/listings/{lid}/photo",
        headers=f_hdr,
        files={"file": ("evil.html", b"<html><script>alert(1)</script></html>", "text/html")},
    )
    assert html_resp.status_code == 400

    buf = BytesIO()
    Image.new("RGB", (32, 32), (20, 180, 60)).save(buf, format="PNG")
    ok_upload = client.post(
        f"/api/farmer/listings/{lid}/photo",
        headers=f_hdr,
        files={"file": ("../../traversal.png", buf.getvalue(), "image/png")},
    )
    assert ok_upload.status_code == 200
    img_url = ok_upload.json()["image_url"]
    assert img_url.startswith("/uploads/") and "traversal" not in img_url and img_url.endswith(".png")
    served = client.get(img_url)
    assert served.status_code == 200
    assert served.headers.get("X-Content-Type-Options") == "nosniff"
    # Clean up uploaded test file
    uploaded_file = cfg.UPLOAD_DIR / Path(img_url).name
    if uploaded_file.exists():
        uploaded_file.unlink()

    # A8: Rate limiting on failed logins (5 failed logins -> 429 on 6th)
    for _ in range(5):
        r = client.post("/api/auth/login", json={"identifier": "priya@home.uz", "password": "wrong-password"})
        assert r.status_code == 401
    r6 = client.post("/api/auth/login", json={"identifier": "priya@home.uz", "password": "wrong-password"})
    assert r6.status_code == 429


def test_phase_b_real_payment_flow():
    import backend.config as cfg
    from backend.database import transaction
    import backend.payments as pay_mod

    client = setup_fresh()
    c_login = client.post("/api/auth/demo-login", json={"email": "priya@home.uz"}).json()
    c_hdr = {"Authorization": f"Bearer {c_login['access_token']}"}
    ravi = client.post("/api/auth/demo-login", json={"email": "ravi@delivery.uz"}).json()
    ravi_hdr = {"Authorization": f"Bearer {ravi['access_token']}"}

    mkt = client.get("/api/consumer/marketplace", headers=c_hdr).json()
    onion = next(l for l in mkt["listings"] if l["slug"] == "onion")
    start_qty = float(onion["available_qty_kg"])

    # 1. Pending order + stock reservation + hidden OTP
    pend = client.post(
        "/api/consumer/orders",
        headers=c_hdr,
        json={
            "items": [{"listing_id": onion["id"], "quantity_kg": 3.0}],
            "order_type": "express",
            "delivery_mode": "express",
            "payment_method": "upi_sandbox",
            "confirm_payment": True,
            "idempotency_key": "pb_pending_1",
        },
    )
    assert pend.status_code == 201, pend.text
    p_data = pend.json()["parent_order"]
    assert p_data["payment_status"] == "pending"
    assert p_data["delivery_otp"] is None
    assert p_data["reservation_expires_at"] is not None
    assert p_data["gateway"]["gateway_order_id"]

    with read_db() as conn:
        stk = conn.execute("SELECT available_qty_kg, reserved_qty_kg FROM stock_inventory WHERE listing_id = ?", (onion["id"],)).fetchone()
        assert stk["available_qty_kg"] == start_qty - 3.0
        assert stk["reserved_qty_kg"] == 3.0
    my_orders = client.get("/api/consumer/orders", headers=c_hdr).json()
    po_row = next(x for x in my_orders["parent_orders"] if x["id"] == p_data["id"])
    assert po_row["delivery_otp_code"] == ""

    # 2. Failed/invalid signature must fail (400) and leave order pending
    bad_ver = client.post(
        "/api/payments/orders/verify",
        headers=c_hdr,
        json={
            "parent_order_id": p_data["id"],
            "payment_transaction_id": p_data["payment_transaction_id"],
            "gateway_order_id": p_data["gateway"]["gateway_order_id"],
            "gateway_payment_id": "sbx_pay_fake",
            "gateway_signature": "bad_sig",
        },
    )
    assert bad_ver.status_code == 400

    # 3. Successful verify captures payment and clears reserved_qty_kg
    signed = client.post(
        "/api/payments/sandbox/sign-test-payment",
        headers=c_hdr,
        json={
            "payment_transaction_id": p_data["payment_transaction_id"],
            "gateway_order_id": p_data["gateway"]["gateway_order_id"],
        },
    ).json()
    ok_ver = client.post(
        "/api/payments/orders/verify",
        headers=c_hdr,
        json={
            "parent_order_id": p_data["id"],
            "payment_transaction_id": p_data["payment_transaction_id"],
            "gateway_order_id": signed["gateway_order_id"],
            "gateway_payment_id": signed["gateway_payment_id"],
            "gateway_signature": signed["gateway_signature"],
        },
    )
    assert ok_ver.status_code == 200, ok_ver.text
    assert ok_ver.json()["parent_order"]["payment_status"] == "captured"
    assert ok_ver.json()["parent_order"]["delivery_otp"]
    with read_db() as conn:
        stk2 = conn.execute("SELECT available_qty_kg, reserved_qty_kg FROM stock_inventory WHERE listing_id = ?", (onion["id"],)).fetchone()
        assert stk2["available_qty_kg"] == start_qty - 3.0
        assert stk2["reserved_qty_kg"] == 0.0

    # 4. Expired reservation releases stock back & rejects late verify
    exp_ord = client.post(
        "/api/consumer/orders",
        headers=c_hdr,
        json={
            "items": [{"listing_id": onion["id"], "quantity_kg": 2.0}],
            "order_type": "express",
            "delivery_mode": "express",
            "payment_method": "upi_sandbox",
            "confirm_payment": True,
            "idempotency_key": "pb_exp_1",
        },
    ).json()["parent_order"]
    with transaction() as conn:
        conn.execute(
            "UPDATE parent_orders SET reservation_expires_at = '2020-01-01T00:00:00+00:00' WHERE id = ?",
            (exp_ord["id"],),
        )
    exp_sign = client.post(
        "/api/payments/sandbox/sign-test-payment",
        headers=c_hdr,
        json={
            "payment_transaction_id": exp_ord["payment_transaction_id"],
            "gateway_order_id": exp_ord["gateway"]["gateway_order_id"],
        },
    ).json()
    exp_ver = client.post(
        "/api/payments/orders/verify",
        headers=c_hdr,
        json={
            "parent_order_id": exp_ord["id"],
            "payment_transaction_id": exp_ord["payment_transaction_id"],
            "gateway_order_id": exp_sign["gateway_order_id"],
            "gateway_payment_id": exp_sign["gateway_payment_id"],
            "gateway_signature": exp_sign["gateway_signature"],
        },
    )
    assert exp_ver.status_code == 410
    with read_db() as conn:
        stk3 = conn.execute("SELECT available_qty_kg, reserved_qty_kg FROM stock_inventory WHERE listing_id = ?", (onion["id"],)).fetchone()
        assert stk3["available_qty_kg"] == start_qty - 3.0
        assert stk3["reserved_qty_kg"] == 0.0

    # 5. Duplicate webhook is idempotent & finalizes pending order once
    wh_ord = client.post(
        "/api/consumer/orders",
        headers=c_hdr,
        json={
            "items": [{"listing_id": onion["id"], "quantity_kg": 1.0}],
            "order_type": "express",
            "delivery_mode": "express",
            "payment_method": "upi_sandbox",
            "confirm_payment": True,
            "idempotency_key": "pb_wh_1",
        },
    ).json()["parent_order"]
    wh_body = json.dumps({
        "event": "payment.captured",
        "gateway_order_id": wh_ord["gateway"]["gateway_order_id"],
        "gateway_payment_id": "sbx_pay_wh_capture_1",
    }).encode("utf-8")
    wh_sig = hmac.new(f"sandbox_{cfg.SECRET_KEY}".encode("utf-8"), wh_body, hashlib.sha256).hexdigest()
    w1 = client.post("/api/payments/webhook", content=wh_body, headers={"X-Uzhavan-Signature": wh_sig})
    assert w1.status_code == 200 and w1.json()["already_processed"] is False
    w2 = client.post("/api/payments/webhook", content=wh_body, headers={"X-Uzhavan-Signature": wh_sig})
    assert w2.status_code == 200 and w2.json()["already_processed"] is True
    with read_db() as conn:
        asg_cnt = conn.execute("SELECT COUNT(*) FROM delivery_assignments WHERE parent_order_id = ?", (wh_ord["id"],)).fetchone()[0]
        assert asg_cnt == 1

    # 6. COD order: starts as cod_pending, becomes captured on OTP delivery completion
    cod_res = client.post(
        "/api/consumer/orders",
        headers=c_hdr,
        json={
            "items": [{"listing_id": onion["id"], "quantity_kg": 2.0}],
            "order_type": "express",
            "delivery_mode": "express",
            "payment_method": "cod",
            "confirm_payment": True,
            "idempotency_key": "pb_cod_1",
        },
    )
    assert cod_res.status_code == 201, cod_res.text
    cod_po = cod_res.json()["parent_order"]
    assert cod_po["payment_status"] == "cod_pending"
    assert cod_po["delivery_otp"]
    d_dash = client.get("/api/delivery/dashboard", headers=ravi_hdr).json()
    cod_asg = next(a for a in d_dash["available_requests"] if a["parent_order_id"] == cod_po["id"])
    assert client.post(f"/api/delivery/assignments/{cod_asg['id']}/accept", headers=ravi_hdr).status_code == 200
    assert client.post(f"/api/delivery/assignments/{cod_asg['id']}/confirm-pickup", headers=ravi_hdr).status_code == 200
    otp_ok = client.post(f"/api/delivery/assignments/{cod_asg['id']}/verify-otp", headers=ravi_hdr, json={"otp": cod_po["delivery_otp"]})
    assert otp_ok.status_code == 200
    with read_db() as conn:
        po_after = conn.execute("SELECT payment_status FROM parent_orders WHERE id = ?", (cod_po["id"],)).fetchone()
        assert po_after["payment_status"] == "captured"
        stl_after = conn.execute("SELECT status FROM farmer_settlements WHERE parent_order_id = ?", (cod_po["id"],)).fetchone()
        assert stl_after["status"] == "eligible"

    # 7. Razorpay failure never falls back to sandbox; sandbox disallowed in production
    orig_has_rzp = cfg.HAS_RAZORPAY
    orig_rzp_id = cfg.RAZORPAY_KEY_ID
    orig_rzp_sec = cfg.RAZORPAY_KEY_SECRET
    orig_env = cfg.APP_ENV
    orig_post = pay_mod.httpx.post
    try:
        cfg.HAS_RAZORPAY = True
        cfg.RAZORPAY_KEY_ID = "rzp_test_key"
        cfg.RAZORPAY_KEY_SECRET = "rzp_test_secret"

        def _failing_post(*_args, **_kwargs):
            raise RuntimeError("Razorpay network timeout")

        pay_mod.httpx.post = _failing_post
        rzp_fail = client.post(
            "/api/consumer/orders",
            headers=c_hdr,
            json={
                "items": [{"listing_id": onion["id"], "quantity_kg": 1.0}],
                "order_type": "express",
                "delivery_mode": "express",
                "payment_method": "razorpay",
                "confirm_payment": True,
                "idempotency_key": "pb_rzp_fail_1",
            },
        )
        assert rzp_fail.status_code == 502

        cfg.HAS_RAZORPAY = False
        cfg.APP_ENV = "production"
        prod_no_gw = client.post(
            "/api/consumer/orders",
            headers=c_hdr,
            json={
                "items": [{"listing_id": onion["id"], "quantity_kg": 1.0}],
                "order_type": "express",
                "delivery_mode": "express",
                "payment_method": "razorpay",
                "confirm_payment": True,
                "idempotency_key": "pb_prod_nogw_1",
            },
        )
        assert prod_no_gw.status_code == 503
    finally:
        cfg.HAS_RAZORPAY = orig_has_rzp
        cfg.RAZORPAY_KEY_ID = orig_rzp_id
        cfg.RAZORPAY_KEY_SECRET = orig_rzp_sec
        cfg.APP_ENV = orig_env
        pay_mod.httpx.post = orig_post


def test_phase_d_voice_and_tts():
    import re
    import backend.ai.tamil_nlp as nlp
    import backend.config as cfg

    client = setup_fresh()

    # D5: Unapproved farmer can use voice up to draft stage, blocked only at publish confirm=True
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "draftfarmer@farm.uz",
            "phone": "9840771122",
            "password": "draft-password-123",
            "role": "farmer",
            "full_name": "Draft Farmer",
            "farm_name": "Draft Organic Farm",
            "village": "Padappai",
            "district": "Kanchipuram",
        },
    )
    assert reg.status_code == 201, reg.text
    draft_hdr = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    parsed = client.post(
        "/api/farmer/voice/parse",
        headers=draft_hdr,
        json={"transcript": "என்னிடம் 20 கிலோ தக்காளி இருக்கு.", "language": "ta"},
    )
    assert parsed.status_code == 200, parsed.text
    pdata = parsed.json()
    assert pdata["status"] == "needs_followup"
    assert pdata["requires_approval"] is True

    follow = client.post(
        "/api/farmer/voice/followup",
        headers=draft_hdr,
        json={"interaction_id": pdata["interaction_id"], "price_per_kg": 30},
    )
    assert follow.status_code == 200, follow.text
    assert follow.json()["status"] == "awaiting_confirmation"

    pub_blocked = client.post(
        "/api/farmer/voice/confirm",
        headers=draft_hdr,
        json={"interaction_id": pdata["interaction_id"], "confirm": True},
    )
    assert pub_blocked.status_code == 403
    assert "approval" in pub_blocked.json()["detail"].lower()

    cancel_draft = client.post(
        "/api/farmer/voice/confirm",
        headers=draft_hdr,
        json={"interaction_id": pdata["interaction_id"], "confirm": False},
    )
    assert cancel_draft.status_code == 200 and cancel_draft.json()["status"] == "cancelled"

    # D4: Transcribe endpoint tests (mocked OpenAI + Gemini fallback + MIME extension + 30s timeout)
    orig_oai = cfg.OPENAI_API_KEY
    orig_gem = cfg.GEMINI_API_KEY
    orig_post = nlp.httpx.post
    try:
        cfg.OPENAI_API_KEY = "sk-test-openai"
        cfg.GEMINI_API_KEY = "gem-test-key"
        recorded_calls = []

        class _FakeResp:
            def __init__(self, status_code, payload, text=""):
                self.status_code = status_code
                self._payload = payload
                self.text = text

            def json(self):
                return self._payload

        def _mock_openai_ok(url, **kwargs):
            recorded_calls.append((url, kwargs))
            return _FakeResp(200, {"text": "50 kg tomato 25 rupees"})

        nlp.httpx.post = _mock_openai_ok
        for mime, expected_fname in [
            ("audio/webm", "voice.webm"),
            ("audio/mp4", "voice.mp4"),
            ("audio/ogg", "voice.ogg"),
            ("audio/wav", "voice.wav"),
        ]:
            recorded_calls.clear()
            r = client.post(
                "/api/farmer/voice/transcribe",
                headers=draft_hdr,
                files={"audio": ("raw_upload.bin", b"RIFF0000", mime)},
                data={"language": "en"},
            )
            assert r.status_code == 200, r.text
            assert r.json()["provider"] == "openai_whisper"
            assert recorded_calls[0][1]["timeout"] == 30.0
            assert recorded_calls[0][1]["files"]["file"][0] == expected_fname

        # Unsupported audio MIME rejected cleanly (400)
        bad_mime = client.post(
            "/api/farmer/voice/transcribe",
            headers=draft_hdr,
            files={"audio": ("bad.flac", b"fLaC", "audio/flac")},
            data={"language": "ta"},
        )
        assert bad_mime.status_code == 400

        # OpenAI fails -> automatically tries Gemini and succeeds
        def _mock_oai_fail_gem_ok(url, **kwargs):
            recorded_calls.append((url, kwargs))
            if "openai.com" in url:
                return _FakeResp(500, {}, text="OpenAI temporary outage")
            return _FakeResp(200, {"candidates": [{"content": {"parts": [{"text": "என்னிடம் 30 கிலோ வெங்காயம் இருக்கு"}]}}]})

        recorded_calls.clear()
        nlp.httpx.post = _mock_oai_fail_gem_ok
        gem_fb = client.post(
            "/api/farmer/voice/transcribe",
            headers=draft_hdr,
            files={"audio": ("ios.mp4", b"\x00\x00\x00\x18ftypmp42", "audio/mp4")},
            data={"language": "ta"},
        )
        assert gem_fb.status_code == 200, gem_fb.text
        assert gem_fb.json()["provider"] == "gemini_audio"
        assert gem_fb.json()["language"] == "ta"
        assert len(recorded_calls) == 2

        # Both fail -> 502 with clear error message
        def _mock_both_fail(url, **kwargs):
            return _FakeResp(503, {}, text="upstream error")

        nlp.httpx.post = _mock_both_fail
        both_fail = client.post(
            "/api/farmer/voice/transcribe",
            headers=draft_hdr,
            files={"audio": ("test.webm", b"webm", "audio/webm")},
            data={"language": "ta"},
        )
        assert both_fail.status_code == 502
    finally:
        cfg.OPENAI_API_KEY = orig_oai
        cfg.GEMINI_API_KEY = orig_gem
        nlp.httpx.post = orig_post

    # D6: TTS caches by text hash
    sample_txt = "வணக்கம் விவசாயி நண்பரே"
    digest = hashlib.sha256(f"ta-IN-PallaviNeural:{sample_txt}".encode("utf-8")).hexdigest()[:16]
    cached_mp3 = cfg.AUDIO_DIR / f"ta_{digest}.mp3"
    cfg.AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    cached_mp3.write_bytes(b"ID3" + b"\x00" * 300)
    try:
        tts_res = client.post("/api/farmer/tts", headers=draft_hdr, json={"text": sample_txt, "lang": "ta"})
        assert tts_res.status_code == 200
        assert tts_res.json()["tts_mode"] == "edge_tts_cached"
        assert tts_res.json()["audio_url"] == f"/static/audio/ta_{digest}.mp3"
    finally:
        cached_mp3.unlink(missing_ok=True)

    # D7: Verify frontend fallback decision logic & D2/D3 rules in farmerDashboard.js
    fd_js = (ROOT / "frontend" / "static" / "js" / "farmerDashboard.js").read_text(encoding="utf-8")
    assert "shouldUseServerVoiceFallback" in fd_js
    for err_code in ("network", "service-not-allowed", "language-not-supported", "audio-capture"):
        assert f'"{err_code}"' in fd_js
    assert "rec.continuous = !isMobileVoiceDevice()" in fd_js
    assert not re.search(r"probeStream\s*=\s*await\s+navigator\.mediaDevices\.getUserMedia", fd_js), "getUserMedia probe before SpeechRecognition must be removed!"


def test_phase_e_reliability_perf_i18n_and_pwa():
    import re
    from backend import main as main_mod
    from backend import config as cfg
    from backend.ai.quality_cv import analyze_produce_image

    client = setup_fresh()

    # E1: Configurable DB_PATH / UPLOAD_DIR & Cloud Run ephemeral warning detector
    assert main_mod.is_ephemeral_cloud_run_sqlite(cfg.BASE_DIR / "uzhavanconnect.db", cfg.BASE_DIR, "uzhavanconnect-api") is True
    assert main_mod.is_ephemeral_cloud_run_sqlite(Path("/data/uzhavanconnect.db"), cfg.BASE_DIR, "uzhavanconnect-api") is False
    assert main_mod.is_ephemeral_cloud_run_sqlite(cfg.BASE_DIR / "uzhavanconnect.db", cfg.BASE_DIR, "") is False

    # E2: GZip & Cache-Control headers + lazy-loaded dashboards
    css_resp = client.get("/static/css/app.css", headers={"Accept-Encoding": "gzip"})
    assert css_resp.status_code == 200
    assert "max-age=300" in (css_resp.headers.get("cache-control") or "")
    assert "gzip" in (css_resp.headers.get("content-encoding") or "").lower()

    img_resp = client.get("/static/images/logo.svg")
    assert img_resp.status_code == 200
    assert "max-age=2592000" in (img_resp.headers.get("cache-control") or "")

    app_js = (ROOT / "frontend" / "static" / "js" / "app.js").read_text(encoding="utf-8")
    for dash_mod in ("farmerDashboard.js", "consumerDashboard.js", "deliveryDashboard.js", "adminDashboard.js"):
        assert f'from "./{dash_mod}"' not in app_js, f"{dash_mod} must be dynamically imported!"
        assert f'import("./{dash_mod}")' in app_js

    # E3: Bilingual i18n parity & Tamil language support
    i18n_src = (ROOT / "frontend" / "static" / "js" / "i18n.js").read_text(encoding="utf-8")
    en_block = re.search(r"en:\s*\{(.*?)\n  \},\n  ta:", i18n_src, re.S).group(1)
    ta_block = re.search(r"ta:\s*\{(.*?)\n  \},\n\};", i18n_src, re.S).group(1)
    en_keys = set(re.findall(r"^\s*([A-Za-z0-9_]+)\s*:", en_block, re.M))
    ta_keys = set(re.findall(r"^\s*([A-Za-z0-9_]+)\s*:", ta_block, re.M))
    assert en_keys == ta_keys, f"i18n parity mismatch: {en_keys ^ ta_keys}"
    used_keys = set()
    for jp in (ROOT / "frontend" / "static" / "js").glob("*.js"):
        used_keys.update(re.findall(r'\bt\(\s*["\']([A-Za-z0-9_]+)["\']\s*\)', jp.read_text(encoding="utf-8")))
    assert not (used_keys - en_keys), f"Missing i18n keys: {sorted(used_keys - en_keys)}"
    assert "document.documentElement.lang" in (ROOT / "frontend" / "static" / "js" / "api.js").read_text(encoding="utf-8")
    assert 'html[lang="ta"]' in (ROOT / "frontend" / "static" / "css" / "app.css").read_text(encoding="utf-8")

    # E4: PWA Manifest, Icons & Service Worker
    manifest_resp = client.get("/manifest.webmanifest")
    assert manifest_resp.status_code == 200
    mjson = manifest_resp.json()
    assert mjson["name"] == "UzhavanConnect"
    assert client.get("/static/images/icon-192.png").status_code == 200
    assert client.get("/static/images/icon-512.png").status_code == 200
    sw_resp = client.get("/sw.js")
    assert sw_resp.status_code == 200
    assert "no-cache" in (sw_resp.headers.get("cache-control") or "")
    index_html = client.get("/").text
    assert 'rel="manifest"' in index_html

    # E5: Pinned deps, headless OpenCV works, pytest in requirements-dev.txt, Python version alignment
    req_lines = [ln.strip() for ln in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    assert all("==" in ln for ln in req_lines), f"Unpinned requirement found: {req_lines}"
    assert any(ln.startswith("opencv-python-headless==") for ln in req_lines)
    assert not any(ln.startswith("pytest") for ln in req_lines)
    dev_req = (ROOT / "requirements-dev.txt").read_text(encoding="utf-8")
    assert "pytest==" in dev_req
    assert "FROM python:3.12-slim" in (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "Python 3.12" in (ROOT / "README.md").read_text(encoding="utf-8")
    cv_res = analyze_produce_image(ROOT / "frontend" / "static" / "images" / "tomato.jpg")
    assert "grade" in cv_res


def test_phase_g_production_readiness_audit():
    import io
    import zipfile
    from backend import config as cfg
    from backend import payments as pay_mod
    from backend.database import backup_database, read_db

    client = setup_fresh()

    # Authenticate seeded personas across all 4 roles
    def demo_hdr(email: str) -> dict[str, str]:
        res = client.post("/api/auth/demo-login", json={"email": email})
        assert res.status_code == 200, res.text
        return {"Authorization": f"Bearer {res.json()['access_token']}"}

    c_hdr = demo_hdr("priya@home.uz")
    c2_hdr = demo_hdr("karthik@home.uz")
    f_hdr = demo_hdr("murugan@farm.uz")
    d_hdr = demo_hdr("ravi@delivery.uz")
    a_hdr = demo_hdr("admin@uzhavan.uz")

    # 1. Privilege escalation & RBAC checks
    assert client.get("/api/admin/overview").status_code == 401
    for hdr in (c_hdr, f_hdr, d_hdr):
        assert client.get("/api/admin/overview", headers=hdr).status_code == 403
        assert client.get("/api/admin/reports/daily", headers=hdr).status_code == 403

    # Registering directly as admin is blocked by validation
    reg_adm = client.post(
        "/api/auth/register",
        json={
            "email": "rogue_admin@test.uz",
            "phone": "9000011111",
            "password": "Password123!",
            "role": "admin",
            "full_name": "Rogue Admin",
        },
    )
    assert reg_adm.status_code == 422

    # Unapproved delivery partner cannot go online or accept jobs
    reg_dp = client.post(
        "/api/auth/register",
        json={
            "email": "pending_dp@test.uz",
            "phone": "9000022222",
            "password": "Password123!",
            "role": "delivery_partner",
            "full_name": "Pending Partner",
            "vehicle_registration": "TN-01-XY-9999",
            "id_doc_ref": "DL-Audit-2026",
        },
    )
    assert reg_dp.status_code == 201, reg_dp.text
    pending_dp_hdr = {"Authorization": f"Bearer {reg_dp.json()['access_token']}"}
    assert client.post("/api/delivery/availability", headers=pending_dp_hdr, json={"is_online": True}).status_code == 403

    # 2. Manual product creation, editing, search, and cross-farmer IDOR protection
    created_lst = client.post(
        "/api/farmer/listings",
        headers=f_hdr,
        json={
            "product_slug": "okra",
            "title_en": "Audit Green Okra",
            "quantity_kg": 20.0,
            "price_per_kg": 44.0,
        },
    )
    assert created_lst.status_code == 201, created_lst.text
    lid = created_lst.json()["listing_id"]
    upd_lst = client.patch(f"/api/farmer/listings/{lid}", headers=f_hdr, json={"price_per_kg": 46.0, "available_qty_kg": 18.0})
    assert upd_lst.status_code == 200

    # Product search finds updated listing
    mkt = client.get("/api/consumer/marketplace?search=okra&category=vegetables", headers=c_hdr)
    assert mkt.status_code == 200
    found_okra = [x for x in mkt.json()["listings"] if x["id"] == lid]
    assert len(found_okra) == 1 and float(found_okra[0]["price_per_kg"]) == 46.0

    # Another farmer cannot edit/delete Murugan's listing
    f2_hdr = demo_hdr("selvi@farm.uz")
    assert client.patch(f"/api/farmer/listings/{lid}", headers=f2_hdr, json={"price_per_kg": 1.0}).status_code == 404
    assert client.delete(f"/api/farmer/listings/{lid}", headers=f2_hdr).status_code == 404

    # 3. Consumer checkout + cross-consumer IDOR protection + invalid state cancellation guard
    ord_data = _place_and_verify_sandbox_order(
        client,
        c_hdr,
        {
            "items": [{"listing_id": lid, "quantity_kg": 2.0}],
            "order_type": "express",
            "delivery_mode": "express",
            "payment_method": "upi_sandbox",
            "confirm_payment": True,
            "idempotency_key": "pg_idor_1",
        },
    )
    sub_id = ord_data["orders"][0]["order_id"]
    assert client.post(f"/api/consumer/orders/{sub_id}/cancel", headers=c2_hdr).status_code == 404
    assert client.post(
        f"/api/consumer/orders/{sub_id}/cancel-request",
        headers=c2_hdr,
        json={"request_type": "full", "reason": "IDOR attempt"},
    ).status_code == 404

    # Cancel once, then ensure cancel-request on already-refunded order is rejected (400)
    assert client.post(f"/api/consumer/orders/{sub_id}/cancel", headers=c_hdr).status_code == 200
    assert (
        client.post(
            f"/api/consumer/orders/{sub_id}/cancel-request",
            headers=c_hdr,
            json={"request_type": "full", "reason": "Duplicate cancel request"},
        ).status_code
        == 400
    )

    # 4. Unpaid pending order rejected by farmer must NOT create a processed gateway refund
    pend_resp = client.post(
        "/api/consumer/orders",
        headers=c_hdr,
        json={
            "items": [{"listing_id": lid, "quantity_kg": 1.0}],
            "order_type": "express",
            "delivery_mode": "express",
            "payment_method": "upi_sandbox",
            "confirm_payment": True,
            "idempotency_key": "pg_unpaid_rej_1",
        },
    )
    assert pend_resp.status_code == 201
    pend_po = pend_resp.json()["parent_order"]
    with read_db() as conn:
        pend_sub = conn.execute("SELECT id FROM orders WHERE parent_order_id = ?", (pend_po["id"],)).fetchone()
    rej_res = client.post(f"/api/farmer/orders/{pend_sub['id']}/reject", headers=f_hdr, json={"reason": "Out of harvest"})
    assert rej_res.status_code == 200
    with read_db() as conn:
        bogus_rfnd = conn.execute("SELECT COUNT(*) FROM refunds WHERE suborder_id = ?", (pend_sub["id"],)).fetchone()[0]
        assert bogus_rfnd == 0, "Unpaid order rejection must not issue a money refund row!"

    # 5. Razorpay test-mode integration (mocked HTTP transport, never hitting real network)
    class _RzpResp:
        def __init__(self, status_code: int, payload: dict):
            self.status_code = status_code
            self._payload = payload
            self.text = json.dumps(payload)

        def json(self):
            return self._payload

    orig_has_rzp = cfg.HAS_RAZORPAY
    orig_id = cfg.RAZORPAY_KEY_ID
    orig_sec = cfg.RAZORPAY_KEY_SECRET
    orig_wh = cfg.RAZORPAY_WEBHOOK_SECRET
    orig_post = pay_mod.httpx.post
    orig_get = pay_mod.httpx.get
    try:
        cfg.HAS_RAZORPAY = True
        cfg.RAZORPAY_KEY_ID = "rzp_test_audit123"
        cfg.RAZORPAY_KEY_SECRET = "rzp_test_secret_audit_key_123456"
        cfg.RAZORPAY_WEBHOOK_SECRET = "rzp_webhook_secret_audit_key_123"

        pay_mod.httpx.post = lambda url, **kwargs: _RzpResp(
            200, {"id": "order_RzpAudit01", "amount": kwargs["json"]["amount"], "currency": "INR"}
        )
        rzp_order = client.post(
            "/api/consumer/orders",
            headers=c_hdr,
            json={
                "items": [{"listing_id": lid, "quantity_kg": 1.0}],
                "order_type": "express",
                "delivery_mode": "express",
                "payment_method": "razorpay",
                "confirm_payment": True,
                "idempotency_key": "pg_rzp_ok_1",
            },
        )
        assert rzp_order.status_code == 201, rzp_order.text
        rpo = rzp_order.json()["parent_order"]
        assert rpo["gateway"]["gateway_order_id"] == "order_RzpAudit01"

        expected_paise = rpo["gateway"]["amount_paise"]
        pay_id = "pay_RzpAudit01"
        valid_sig = hmac.new(
            cfg.RAZORPAY_KEY_SECRET.encode("utf-8"),
            f"order_RzpAudit01|{pay_id}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        # Mismatched amount from Razorpay fetch must fail with 402
        pay_mod.httpx.get = lambda url, **kwargs: _RzpResp(
            200, {"id": pay_id, "order_id": "order_RzpAudit01", "status": "captured", "amount": expected_paise - 100}
        )
        bad_amt = client.post(
            "/api/payments/orders/verify",
            headers=c_hdr,
            json={
                "parent_order_id": rpo["id"],
                "payment_transaction_id": rpo["payment_transaction_id"],
                "gateway_order_id": "order_RzpAudit01",
                "gateway_payment_id": pay_id,
                "gateway_signature": valid_sig,
            },
        )
        assert bad_amt.status_code == 402

        # Exact matching captured Razorpay payment succeeds
        pay_mod.httpx.get = lambda url, **kwargs: _RzpResp(
            200, {"id": pay_id, "order_id": "order_RzpAudit01", "status": "captured", "amount": expected_paise}
        )
        good_ver = client.post(
            "/api/payments/orders/verify",
            headers=c_hdr,
            json={
                "parent_order_id": rpo["id"],
                "payment_transaction_id": rpo["payment_transaction_id"],
                "gateway_order_id": "order_RzpAudit01",
                "gateway_payment_id": pay_id,
                "gateway_signature": valid_sig,
            },
        )
        assert good_ver.status_code == 200, good_ver.text
        assert good_ver.json()["status"] == "captured"

        # Farmer registration fee Razorpay mismatch blocked (402)
        reg_f = client.post(
            "/api/auth/register",
            json={
                "email": "rzp_farmer@test.uz",
                "phone": "9000033333",
                "password": "Password123!",
                "role": "farmer",
                "full_name": "Razorpay Test Farmer",
                "farm_name": "Audit Farm",
            },
        )
        assert reg_f.status_code == 201
        rf_hdr = {"Authorization": f"Bearer {reg_f.json()['access_token']}"}
        pay_mod.httpx.post = lambda url, **kwargs: _RzpResp(
            200, {"id": "order_RzpReg01", "amount": kwargs["json"]["amount"], "currency": "INR"}
        )
        reg_init = client.post("/api/payments/farmer-registration/initiate", headers=rf_hdr).json()
        reg_sig = hmac.new(
            cfg.RAZORPAY_KEY_SECRET.encode("utf-8"),
            "order_RzpReg01|pay_RzpReg01".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        pay_mod.httpx.get = lambda url, **kwargs: _RzpResp(
            200, {"id": "pay_RzpReg01", "order_id": "order_Other", "status": "captured", "amount": 5000}
        )
        bad_reg = client.post(
            "/api/payments/farmer-registration/verify",
            headers=rf_hdr,
            json={
                "payment_transaction_id": reg_init["payment_transaction_id"],
                "gateway_order_id": "order_RzpReg01",
                "gateway_payment_id": "pay_RzpReg01",
                "gateway_signature": reg_sig,
            },
        )
        assert bad_reg.status_code == 402

        # Webhook payment.failed releases pending order stock
        pay_mod.httpx.post = lambda url, **kwargs: _RzpResp(
            200, {"id": "order_RzpFailWh", "amount": kwargs["json"]["amount"], "currency": "INR"}
        )
        with read_db() as conn:
            before_stk = float(conn.execute("SELECT available_qty_kg FROM stock_inventory WHERE listing_id = ?", (lid,)).fetchone()["available_qty_kg"])
        f_ord = client.post(
            "/api/consumer/orders",
            headers=c_hdr,
            json={
                "items": [{"listing_id": lid, "quantity_kg": 3.0}],
                "order_type": "express",
                "delivery_mode": "express",
                "payment_method": "razorpay",
                "confirm_payment": True,
                "idempotency_key": "pg_rzp_wh_fail_1",
            },
        )
        assert f_ord.status_code == 201
        fail_body = json.dumps({"event": "payment.failed", "gateway_order_id": "order_RzpFailWh"}).encode("utf-8")
        fail_sig = hmac.new(cfg.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"), fail_body, hashlib.sha256).hexdigest()
        wh_fail = client.post("/api/payments/webhook", content=fail_body, headers={"X-Razorpay-Signature": fail_sig})
        assert wh_fail.status_code == 200
        with read_db() as conn:
            after_stk = float(conn.execute("SELECT available_qty_kg FROM stock_inventory WHERE listing_id = ?", (lid,)).fetchone()["available_qty_kg"])
        assert after_stk == before_stk

        # Malformed JSON with valid signature returns 400
        bad_json = b"{invalid"
        bad_jsig = hmac.new(cfg.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"), bad_json, hashlib.sha256).hexdigest()
        assert client.post("/api/payments/webhook", content=bad_json, headers={"X-Razorpay-Signature": bad_jsig}).status_code == 400
    finally:
        cfg.HAS_RAZORPAY = orig_has_rzp
        cfg.RAZORPAY_KEY_ID = orig_id
        cfg.RAZORPAY_KEY_SECRET = orig_sec
        cfg.RAZORPAY_WEBHOOK_SECRET = orig_wh
        pay_mod.httpx.post = orig_post
        pay_mod.httpx.get = orig_get

    # 6. Admin report & valid XLSX workbook export
    rep = client.get("/api/admin/reports/daily", headers=a_hdr)
    assert rep.status_code == 200
    xlsx = client.get("/api/admin/reports/daily/export?format=xlsx", headers=a_hdr)
    assert xlsx.status_code == 200
    assert xlsx.content[:2] == b"PK"
    with zipfile.ZipFile(io.BytesIO(xlsx.content), "r") as zf:
        assert "xl/workbook.xml" in zf.namelist()

    # 7. Online SQLite hot backup snapshot creates a readable DB copy
    snap_path = ROOT / "test_backup_snapshot.db"
    try:
        backup_database(snap_path, TEST_DB)
        assert snap_path.exists() and snap_path.stat().st_size > 0
        with read_db(snap_path) as bconn:
            cnt = bconn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            assert cnt >= 4
    finally:
        snap_path.unlink(missing_ok=True)


def test_render_free_config_and_test_mode_only():
    import pytest
    from backend import config as cfg
    from backend import payments as pay_mod

    # 1. PAYMENT_TEST_MODE_ONLY blocks rzp_live_* keys in production while permitting rzp_test_* or sandbox test mode
    with pytest.raises(RuntimeError, match="Live Razorpay keys are disabled"):
        cfg.validate_production_settings(
            "production",
            "A" * 40,
            "B" * 40,
            ["https://uzhavanconnect.onrender.com"],
            has_razorpay=True,
            razorpay_webhook_secret="whsec_test_1234567890",
            razorpay_key_id="rzp_live_123456789",
            payment_test_mode_only=True,
        )

    cfg.validate_production_settings(
        "production",
        "A" * 40,
        "B" * 40,
        ["https://uzhavanconnect.onrender.com"],
        has_razorpay=True,
        razorpay_webhook_secret="whsec_test_1234567890",
        razorpay_key_id="rzp_test_123456789",
        payment_test_mode_only=True,
    )

    client = setup_fresh()
    orig_env = cfg.APP_ENV
    orig_test_only = cfg.PAYMENT_TEST_MODE_ONLY
    orig_has_rzp = cfg.HAS_RAZORPAY
    orig_gem = cfg.GEMINI_API_KEY
    orig_oai = cfg.OPENAI_API_KEY
    try:
        # In production + PAYMENT_TEST_MODE_ONLY=True without Razorpay keys:
        # demo-login stays blocked (403), missing AI keys work safely, and sandbox checkout works
        cfg.APP_ENV = "production"
        cfg.PAYMENT_TEST_MODE_ONLY = True
        cfg.HAS_RAZORPAY = False
        cfg.GEMINI_API_KEY = ""
        cfg.OPENAI_API_KEY = ""

        assert client.post("/api/auth/demo-login", json={"email": "priya@home.uz"}).status_code == 403
        reg = client.post(
            "/api/auth/register",
            json={
                "email": "render_test_buyer@example.com",
                "phone": "9000088888",
                "password": "StrongPassword123!",
                "role": "consumer",
                "full_name": "Render Test Buyer",
            },
        )
        assert reg.status_code == 201, reg.text
        c_hdr = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        mkt = client.get("/api/consumer/marketplace", headers=c_hdr)
        assert mkt.status_code == 200
        lid = mkt.json()["listings"][0]["id"]

        placed = _place_and_verify_sandbox_order(
            client,
            c_hdr,
            {
                "items": [{"listing_id": lid, "quantity_kg": 1.0}],
                "order_type": "express",
                "delivery_mode": "express",
                "payment_method": "upi_sandbox",
                "confirm_payment": True,
                "idempotency_key": "render_free_sbx_1",
            },
        )
        assert placed["parent_order"]["payment_status"] == "captured"
        assert pay_mod.get_gateway_status_summary()["test_mode_only"] is True

        # Missing optional AI keys never crash support or voice transcribe routes
        sup = client.post("/api/support/ask", headers=c_hdr, json={"question": "Show my order status"})
        assert sup.status_code == 200
    finally:
        cfg.APP_ENV = orig_env
        cfg.PAYMENT_TEST_MODE_ONLY = orig_test_only
        cfg.HAS_RAZORPAY = orig_has_rzp
        cfg.GEMINI_API_KEY = orig_gem
        cfg.OPENAI_API_KEY = orig_oai

    # 2. Verify Dockerfile & render.yaml Render Free settings
    df = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "UZHAVAN_DB_PATH=/tmp/uzhavanconnect.db" in df
    assert "UZHAVAN_UPLOAD_DIR=/tmp/uploads" in df
    assert "HOST=0.0.0.0" in df
    ry = (ROOT / "render.yaml").read_text(encoding="utf-8")
    assert "plan: free" in ry
    assert "runtime: docker" in ry
    assert "healthCheckPath: /api/health" in ry
    assert "PAYMENT_TEST_MODE_ONLY" in ry


def test_interactive_live_demo_isolation_and_flow():
    from io import BytesIO
    from PIL import Image
    from backend import config as cfg

    client = setup_fresh()
    orig_env = cfg.APP_ENV
    try:
        # Interactive live demo must work even in strict production mode
        cfg.APP_ENV = "production"

        # Real Admin & demo-login stay locked
        assert client.get("/api/admin/overview").status_code in (401, 403)
        assert client.post("/api/auth/demo-login", json={"email": "admin@uzhavan.uz"}).status_code == 403

        # Snapshot real production table counts before demo workflow
        with read_db() as conn:
            before_counts = {
                "users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
                "listings": conn.execute("SELECT COUNT(*) FROM product_listings").fetchone()[0],
                "orders": conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
                "parent_orders": conn.execute("SELECT COUNT(*) FROM parent_orders").fetchone()[0],
            }

        # Step 1: Optional image upload + Farmer Demo publishes a new product
        img_buf = BytesIO()
        Image.new("RGB", (24, 24), (210, 40, 40)).save(img_buf, format="PNG")
        up = client.post(
            "/api/live-demo/upload-image",
            files={"file": ("pom.png", img_buf.getvalue(), "image/png")},
        )
        assert up.status_code == 200, up.text
        uploaded_url = up.json()["image_url"]
        assert uploaded_url.startswith("/uploads/demo_")

        pub = client.post(
            "/api/live-demo/products",
            json={
                "name": "Sweet Red Pomegranate",
                "category": "fruits",
                "price_per_kg": 140.0,
                "available_stock_kg": 20.0,
                "description": "Juicy ruby arils fresh from orchard.",
                "image_url": uploaded_url,
            },
        )
        assert pub.status_code == 200, pub.text
        new_prod = pub.json()["product"]
        assert new_prod["name"] == "Sweet Red Pomegranate"

        # Step 2: Customer Demo sees published product immediately
        st = client.get("/api/live-demo/state")
        assert st.status_code == 200
        prods = st.json()["products"]
        assert any(p["id"] == new_prod["id"] for p in prods)

        # Step 3: Customer Demo places demo order (zero real money collected)
        ord_res = client.post(
            "/api/live-demo/orders",
            json={
                "items": [{"product_id": new_prod["id"], "quantity_kg": 2.0}],
                "customer_name": "Priya Demo",
                "customer_phone": "+91 98400 00202",
                "delivery_area": "Anna Nagar",
                "delivery_address": "24 Demo Lane, Anna Nagar",
            },
        )
        assert ord_res.status_code == 200, ord_res.text
        d_ord = ord_res.json()["order"]
        assert d_ord["order_code"].startswith("DEMO-ORD-")
        assert d_ord["status"] == "Placed"
        assert d_ord["total_inr"] == 280.0

        # Verify demo stock decreased from 20 -> 18 kg
        updated_prod = next(p for p in ord_res.json()["state"]["products"] if p["id"] == new_prod["id"])
        assert updated_prod["available_stock_kg"] == 18.0

        # Delivery partner cannot assign before Farmer Demo packs it
        bad_dlv = client.patch(
            f"/api/live-demo/orders/{d_ord['id']}/delivery-status",
            json={"status": "Assigned"},
        )
        assert bad_dlv.status_code == 400

        # Steps 4-5: Farmer Demo accepts & marks Packed
        acc = client.patch(f"/api/live-demo/orders/{d_ord['id']}/farmer-status", json={"status": "Accepted"})
        assert acc.status_code == 200 and acc.json()["order"]["status"] == "Accepted"
        pck = client.patch(f"/api/live-demo/orders/{d_ord['id']}/farmer-status", json={"status": "Packed"})
        assert pck.status_code == 200 and pck.json()["order"]["status"] == "Packed"

        # Steps 6-10: Delivery Boy Demo accepts & completes all stages
        for next_stage in ("Assigned", "Picked Up", "Out for Delivery", "Delivered"):
            upd = client.patch(
                f"/api/live-demo/orders/{d_ord['id']}/delivery-status",
                json={"status": next_stage},
            )
            assert upd.status_code == 200, upd.text
            assert upd.json()["order"]["status"] == next_stage

        # Step 11: Customer Demo sees Delivered status and full 7-stage timeline
        final_state = client.get("/api/live-demo/state").json()
        tracked = next(o for o in final_state["orders"] if o["id"] == d_ord["id"])
        assert tracked["status"] == "Delivered"
        assert [ev["status"] for ev in tracked["timeline"]] == [
            "Placed",
            "Accepted",
            "Packed",
            "Assigned",
            "Picked Up",
            "Out for Delivery",
            "Delivered",
        ]

        # Reject order path restores demo stock cleanly
        ord_res2 = client.post(
            "/api/live-demo/orders",
            json={
                "items": [{"product_id": new_prod["id"], "quantity_kg": 3.0}],
                "customer_name": "Karthik Demo",
                "customer_phone": "+91 98400 00203",
                "delivery_area": "Adyar",
                "delivery_address": "11 Demo Road, Adyar",
            },
        )
        assert ord_res2.status_code == 200
        d_ord2_id = ord_res2.json()["order"]["id"]
        rej = client.patch(f"/api/live-demo/orders/{d_ord2_id}/farmer-status", json={"status": "Rejected"})
        assert rej.status_code == 200 and rej.json()["order"]["status"] == "Rejected"
        restored_prod = next(p for p in rej.json()["state"]["products"] if p["id"] == new_prod["id"])
        assert restored_prod["available_stock_kg"] == 18.0

        # Farmer Demo Voice Parse (stateless bilingual extraction, never auto-publishes)
        vp_en = client.post(
            "/api/live-demo/voice/parse",
            json={"transcript": "Add 20 kg tomatoes at 30 rupees per kg.", "language": "en-IN"},
        )
        assert vp_en.status_code == 200, vp_en.text
        vp_en_data = vp_en.json()
        assert vp_en_data["status"] == "ready_for_confirmation"
        assert vp_en_data["language"] == "en-IN"
        assert vp_en_data["extracted"]["product_name"] == "Tomato"
        assert vp_en_data["extracted"]["category"] == "vegetables"
        assert vp_en_data["extracted"]["quantity_kg"] == 20.0
        assert vp_en_data["extracted"]["price_per_kg"] == 30.0

        vp_ta = client.post(
            "/api/live-demo/voice/parse",
            json={"transcript": "20 கிலோ தக்காளி, கிலோ 30 ரூபாய்.", "language": "ta-IN"},
        )
        assert vp_ta.status_code == 200, vp_ta.text
        vp_ta_data = vp_ta.json()
        assert vp_ta_data["status"] == "ready_for_confirmation"
        assert vp_ta_data["language"] == "ta-IN"
        assert "தக்காளி" in vp_ta_data["extracted"]["product_name"]
        assert vp_ta_data["extracted"]["quantity_kg"] == 20.0
        assert vp_ta_data["extracted"]["price_per_kg"] == 30.0

        vp_custom = client.post(
            "/api/live-demo/voice/parse",
            json={"transcript": "Add 15 kg apples at 120 rupees per kg description Crisp orchard harvest", "language": "en-IN"},
        )
        assert vp_custom.status_code == 200
        assert vp_custom.json()["extracted"]["product_name"] == "Apples"
        assert vp_custom.json()["extracted"]["category"] == "fruits"
        assert vp_custom.json()["extracted"]["quantity_kg"] == 15.0
        assert vp_custom.json()["extracted"]["price_per_kg"] == 120.0
        assert "Crisp orchard harvest" in vp_custom.json()["extracted"]["description"]

        # Confirm voice parse alone did NOT add products before explicit confirmation
        count_before_voice = len(client.get("/api/live-demo/state").json()["products"])
        assert count_before_voice == len(final_state["products"])

        # Reset Demo Data leaves real tables untouched
        rst = client.post("/api/live-demo/reset")
        assert rst.status_code == 200
        assert len(rst.json()["state"]["orders"]) == 0

        with read_db() as conn:
            after_counts = {
                "users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
                "listings": conn.execute("SELECT COUNT(*) FROM product_listings").fetchone()[0],
                "orders": conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
                "parent_orders": conn.execute("SELECT COUNT(*) FROM parent_orders").fetchone()[0],
            }
        assert before_counts == after_counts
    finally:
        cfg.APP_ENV = orig_env


if __name__ == "__main__":
    test_all_entities_exist()
    test_thirteen_step_demo_and_aggregation_integrity()
    test_farmer_onboarding_fee_and_admin_verification()
    test_multifarmer_cart_centralized_payment_5pct_commission_and_delivery_otp_gps()
    test_bilingual_voice_idempotency_partial_cancel_and_webhook()
    test_voice_category_extraction_and_manual_independence()
    test_phase_a_security_and_hardening()
    test_phase_b_real_payment_flow()
    test_phase_d_voice_and_tts()
    test_phase_e_reliability_perf_i18n_and_pwa()
    test_phase_g_production_readiness_audit()
    test_render_free_config_and_test_mode_only()
    test_interactive_live_demo_isolation_and_flow()
    print("ALL TESTS PASSED!")
    if TEST_DB.exists():
        TEST_DB.unlink()
