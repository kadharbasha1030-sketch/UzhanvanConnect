"""Centralized marketplace payment gateway, reservation lifecycle, webhook verification, 5% commission & settlement engine."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import sqlite3
from typing import Any

from fastapi import HTTPException
import httpx

from . import config
from .ai.logistics import find_compatible_group_cluster, quote_delivery_options
from .database import log_audit, new_id, read_db, utc_now_iso


def get_commission_pct(conn: sqlite3.Connection | None = None) -> float:
    if conn is not None:
        row = conn.execute("SELECT value FROM marketplace_settings WHERE key = 'platform_commission_pct'").fetchone()
        if row:
            return float(row["value"])
    return config.PLATFORM_COMMISSION_PCT


def get_registration_fee_inr(conn: sqlite3.Connection | None = None) -> float:
    if conn is not None:
        row = conn.execute("SELECT value FROM marketplace_settings WHERE key = 'farmer_registration_fee_inr'").fetchone()
        if row:
            return float(row["value"])
    return config.FARMER_REGISTRATION_FEE_INR


def compute_commission(eligible_subtotal_inr: float, commission_pct: float = 5.0) -> tuple[float, float]:
    """Return (commission_inr, farmer_net_settlement_inr) on eligible product subtotal only."""
    gross = round(max(0.0, float(eligible_subtotal_inr)), 2)
    commission = round(gross * (float(commission_pct) / 100.0), 2)
    net = round(max(0.0, gross - commission), 2)
    return commission, net


def _gateway_secret() -> str:
    return config.RAZORPAY_KEY_SECRET if config.HAS_RAZORPAY else f"sandbox_{config.SECRET_KEY}"


def compute_gateway_signature(gateway_order_id: str, gateway_payment_id: str) -> str:
    msg = f"{gateway_order_id}|{gateway_payment_id}".encode("utf-8")
    return hmac.new(_gateway_secret().encode("utf-8"), msg, hashlib.sha256).hexdigest()


def verify_gateway_signature(gateway_order_id: str, gateway_payment_id: str, signature: str) -> bool:
    if not gateway_order_id or not gateway_payment_id or not signature:
        return False
    expected = compute_gateway_signature(gateway_order_id, gateway_payment_id)
    return hmac.compare_digest(expected, signature.strip())


def verify_webhook_signature(raw_body: bytes, signature_header: str) -> bool:
    if not signature_header:
        return False
    if config.HAS_RAZORPAY:
        if not config.RAZORPAY_WEBHOOK_SECRET:
            return False
        secret = config.RAZORPAY_WEBHOOK_SECRET
    else:
        secret = config.RAZORPAY_WEBHOOK_SECRET or _gateway_secret()
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header.strip())


def create_gateway_order(amount_inr: float, receipt_id: str, notes: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    Create a payment order with Razorpay when configured (failing loudly on error, never falling
    back silently to sandbox), or a Sandbox gateway order in development mode only.
    """
    amount_paise = int(round(float(amount_inr) * 100))
    if config.HAS_RAZORPAY:
        try:
            resp = httpx.post(
                "https://api.razorpay.com/v1/orders",
                auth=(config.RAZORPAY_KEY_ID, config.RAZORPAY_KEY_SECRET),
                json={"amount": amount_paise, "currency": "INR", "receipt": receipt_id, "notes": notes or {}},
                timeout=8.0,
            )
        except Exception as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Razorpay gateway error while creating order: {exc}",
            ) from exc

        if resp.status_code not in (200, 201):
            raise HTTPException(
                status_code=502,
                detail=f"Razorpay order creation failed ({resp.status_code}): {resp.text[:240]}",
            )
        data = resp.json()
        return {
            "provider": "razorpay",
            "gateway_order_id": data["id"],
            "key_id": config.RAZORPAY_KEY_ID,
            "amount_paise": data.get("amount", amount_paise),
            "currency": data.get("currency", "INR"),
            "sandbox": False,
        }

    if not config.is_sandbox_payment_allowed():
        raise HTTPException(
            status_code=503,
            detail="Payment gateway is not configured for production. Configure RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET.",
        )

    gw_order_id = f"sbx_order_{new_id()}"
    return {
        "provider": "sandbox",
        "gateway_order_id": gw_order_id,
        "key_id": "sandbox_key_uzhavan",
        "amount_paise": amount_paise,
        "currency": "INR",
        "sandbox": True,
        "sandbox_notice": "SANDBOX MODE: No real money charged. Configure RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET in .env for live gateway.",
    }


def fetch_razorpay_payment(gateway_payment_id: str) -> dict[str, Any] | None:
    if not config.HAS_RAZORPAY or not gateway_payment_id:
        return None
    try:
        resp = httpx.get(
            f"https://api.razorpay.com/v1/payments/{gateway_payment_id}",
            auth=(config.RAZORPAY_KEY_ID, config.RAZORPAY_KEY_SECRET),
            timeout=8.0,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Razorpay payment lookup failed: {exc}") from exc

    if resp.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=f"Razorpay payment lookup failed ({resp.status_code}): {resp.text[:240]}",
        )
    return resp.json()


def issue_gateway_refund(txn_row: sqlite3.Row, amount_inr: float, reason: str) -> dict[str, Any]:
    """Process refund via Razorpay if live, or Sandbox simulator in development only."""
    if txn_row["gateway_provider"] == "razorpay" and config.HAS_RAZORPAY and txn_row["gateway_payment_id"]:
        try:
            resp = httpx.post(
                f"https://api.razorpay.com/v1/payments/{txn_row['gateway_payment_id']}/refund",
                auth=(config.RAZORPAY_KEY_ID, config.RAZORPAY_KEY_SECRET),
                json={"amount": int(round(amount_inr * 100)), "notes": {"reason": reason[:120]}},
                timeout=8.0,
            )
        except Exception as exc:
            return {"gateway_refund_id": "", "status": "failed", "mode": "razorpay", "error": str(exc)}
        if resp.status_code in (200, 201):
            data = resp.json()
            return {"gateway_refund_id": data["id"], "status": "processed", "mode": "razorpay"}
        return {"gateway_refund_id": "", "status": "failed", "mode": "razorpay", "error": resp.text}

    if not config.is_sandbox_payment_allowed():
        return {"gateway_refund_id": "", "status": "failed", "mode": "razorpay", "error": "Razorpay refund requires live credentials in production."}

    return {
        "gateway_refund_id": f"sbx_rfnd_{new_id()}",
        "status": "processed",
        "mode": "sandbox",
    }


def record_payment_attempt(
    conn: sqlite3.Connection,
    payment_transaction_id: str,
    event_type: str,
    status: str,
    payload: dict[str, Any] | None = None,
    error_message: str = "",
) -> None:
    conn.execute(
        "INSERT INTO payment_attempts (id, payment_transaction_id, event_type, status, gateway_payload_json, error_message, created_at) VALUES (?,?,?,?,?,?,?)",
        (
            new_id("patt"),
            payment_transaction_id,
            event_type,
            status,
            json.dumps(payload or {}, ensure_ascii=False),
            error_message,
            utc_now_iso(),
        ),
    )


def release_expired_reservations(conn: sqlite3.Connection, now_iso: str | None = None) -> int:
    """Release reserved stock for pending online orders whose 15-minute payment window expired."""
    now = now_iso or utc_now_iso()
    expired_parents = conn.execute(
        """
        SELECT id, parent_order_code
        FROM parent_orders
        WHERE payment_status = 'pending'
          AND reservation_expires_at IS NOT NULL
          AND reservation_expires_at <= ?
        """,
        (now,),
    ).fetchall()

    released = 0
    for po in expired_parents:
        pid = po["id"]
        suborders = conn.execute(
            "SELECT * FROM orders WHERE parent_order_id = ? AND stock_restored = 0",
            (pid,),
        ).fetchall()
        for sub in suborders:
            items = conn.execute("SELECT * FROM order_items WHERE order_id = ?", (sub["id"],)).fetchall()
            for it in items:
                qty = max(0.0, float(it["quantity_kg"]) - float(it["cancelled_qty_kg"]))
                if qty > 0:
                    conn.execute(
                        """
                        UPDATE stock_inventory
                        SET available_qty_kg = available_qty_kg + ?,
                            reserved_qty_kg = MAX(0.0, reserved_qty_kg - ?),
                            version = version + 1,
                            updated_at = ?
                        WHERE listing_id = ?
                        """,
                        (qty, qty, now, it["listing_id"]),
                    )
                    stk = conn.execute(
                        "SELECT available_qty_kg FROM stock_inventory WHERE listing_id = ?",
                        (it["listing_id"],),
                    ).fetchone()
                    conn.execute(
                        "INSERT INTO stock_movements (id, listing_id, movement_type, quantity_delta_kg, balance_after_kg, reference_type, reference_id, note, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                        (
                            new_id("smv"),
                            it["listing_id"],
                            "reservation_release",
                            qty,
                            stk["available_qty_kg"] if stk else qty,
                            "reservation_expired",
                            pid,
                            f"Released unpaid stock reservation for {po['parent_order_code']}",
                            now,
                        ),
                    )
                    conn.execute(
                        "UPDATE product_listings SET status = 'active', updated_at = ? WHERE id = ? AND status = 'sold_out'",
                        (now, it["listing_id"]),
                    )
            conn.execute(
                "UPDATE orders SET status = 'cancelled', stock_restored = 1, settlement_status = 'cancelled', updated_at = ? WHERE id = ?",
                (now, sub["id"]),
            )
            conn.execute(
                "UPDATE farmer_settlements SET status = 'cancelled', hold_reason = 'Payment reservation expired', updated_at = ? WHERE suborder_id = ?",
                (now, sub["id"]),
            )

        conn.execute(
            "UPDATE parent_orders SET payment_status = 'failed', order_status = 'cancelled', updated_at = ? WHERE id = ?",
            (now, pid),
        )
        conn.execute(
            "UPDATE payment_transactions SET status = 'failed', updated_at = ? WHERE parent_order_id = ? AND status = 'initiated'",
            (now, pid),
        )
        conn.execute(
            "UPDATE payments SET status = 'failed' WHERE parent_order_id = ? AND status = 'pending'",
            (pid,),
        )
        log_audit(conn, None, "system", "reservation_expired", "parent_order", pid, {"parent_order_code": po["parent_order_code"]})
        released += 1
    return released


def finalize_paid_parent_order(
    conn: sqlite3.Connection,
    parent_id: str,
    now: str,
    was_reserved: bool = True,
) -> dict[str, Any]:
    """
    Finalize stock reservation (when online payment captured), Economy Group clustering,
    Express delivery assignment, and farmer/consumer notifications.
    Safe to call once per parent order capture or COD order placement.
    """
    po = conn.execute("SELECT * FROM parent_orders WHERE id = ?", (parent_id,)).fetchone()
    if not po:
        raise HTTPException(status_code=404, detail="Parent order not found.")

    cp = conn.execute(
        """
        SELECT cp.*, u.id AS consumer_user_id, u.full_name AS consumer_full_name
        FROM consumer_profiles cp
        JOIN users u ON u.id = cp.user_id
        WHERE cp.id = ?
        """,
        (po["consumer_id"],),
    ).fetchone()

    suborders = conn.execute(
        """
        SELECT o.*, fp.user_id AS farmer_user_id, fp.farm_name, fp.village, fp.district,
               fp.latitude AS farm_lat, fp.longitude AS farm_lng
        FROM orders o
        JOIN farmer_profiles fp ON fp.id = o.farmer_id
        WHERE o.parent_order_id = ?
        ORDER BY o.created_at ASC
        """,
        (parent_id,),
    ).fetchall()

    checkout_mode = po["delivery_mode"]
    is_pickup = po["fulfillment_mode"] == "farm_pickup"
    area_cluster = po["delivery_area"]
    c_lat = float(po["delivery_lat"])
    c_lng = float(po["delivery_lng"])

    all_items_for_quote = []
    sub_items_map: dict[str, list[sqlite3.Row]] = {}
    for sub in suborders:
        its = conn.execute(
            """
            SELECT oi.*, pl.unit, p.name_en, p.name_ta, si.available_qty_kg
            FROM order_items oi
            JOIN product_listings pl ON pl.id = oi.listing_id
            JOIN products p ON p.id = oi.product_id
            JOIN stock_inventory si ON si.listing_id = oi.listing_id
            WHERE oi.order_id = ?
            """,
            (sub["id"],),
        ).fetchall()
        sub_items_map[sub["id"]] = its
        for it in its:
            all_items_for_quote.append({"listing_id": it["listing_id"], "quantity_kg": float(it["quantity_kg"])})

    quote = quote_delivery_options(conn, dict(cp), all_items_for_quote, area_cluster, c_lat, c_lng)

    express_stops: list[dict[str, Any]] = []
    total_weight_kg = 0.0
    finalized_suborders: list[dict[str, Any]] = []

    for sub in suborders:
        items = sub_items_map[sub["id"]]
        sub_weight = sum(float(it["quantity_kg"]) for it in items)
        total_weight_kg = round(total_weight_kg + sub_weight, 3)

        if was_reserved:
            for it in items:
                qty = float(it["quantity_kg"])
                conn.execute(
                    "UPDATE stock_inventory SET reserved_qty_kg = MAX(0.0, reserved_qty_kg - ?), updated_at = ? WHERE listing_id = ?",
                    (qty, now, it["listing_id"]),
                )
                conn.execute(
                    "INSERT INTO stock_movements (id, listing_id, movement_type, quantity_delta_kg, balance_after_kg, reference_type, reference_id, note, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                    (new_id("smv"), it["listing_id"], "sale_deduction", -qty, float(it["available_qty_kg"]), "parent_order", parent_id, f"Order {po['parent_order_code']} confirmed", now),
                )

        group_order_id = sub["group_order_id"]
        group_summary = None
        order_status = sub["status"]

        if checkout_mode == "economy_group" and not is_pickup and not group_order_id and items:
            first_it = items[0]
            open_grp = find_compatible_group_cluster(
                conn, sub["farmer_id"], first_it["listing_id"], area_cluster, c_lat, c_lng, sub_weight, now
            )
            if open_grp:
                group_order_id = open_grp["id"]
                new_grp_total = round(float(open_grp["current_total_kg"]) + sub_weight, 3)
                new_participants = int(open_grp["participant_count"]) + 1
                grp_status = "confirmed" if new_grp_total >= float(open_grp["target_min_kg"]) else "waiting"
                conn.execute(
                    "UPDATE group_orders SET current_total_kg = ?, participant_count = ?, status = ?, updated_at = ? WHERE id = ?",
                    (new_grp_total, new_participants, grp_status, now, group_order_id),
                )
                if grp_status == "confirmed":
                    conn.execute(
                        "UPDATE orders SET status = 'confirmed', updated_at = ? WHERE group_order_id = ? AND status = 'pending_aggregation'",
                        (now, group_order_id),
                    )
                    order_status = "confirmed"
                else:
                    order_status = "pending_aggregation"
                group_code = open_grp["group_code"]
                collection_point = open_grp["collection_point"]
                target_min_kg = float(open_grp["target_min_kg"])
                win_end = open_grp["aggregation_window_end"]
            else:
                group_order_id = new_id("grp")
                group_code = f"GRP-{group_order_id[-5:].upper()}"
                collection_point = f"{area_cluster} Community Hub"
                target_min_kg = config.DEFAULT_GROUP_MIN_KG
                new_grp_total = round(sub_weight, 3)
                new_participants = 1
                grp_status = "confirmed" if new_grp_total >= target_min_kg else "waiting"
                order_status = "confirmed" if grp_status == "confirmed" else "pending_aggregation"
                win_end = (datetime.now(timezone.utc) + timedelta(minutes=config.AGGREGATION_WINDOW_MINUTES)).replace(microsecond=0).isoformat()
                conn.execute(
                    """
                    INSERT INTO group_orders (
                        id, group_code, farmer_id, listing_id, product_id, area_cluster, collection_point,
                        target_min_kg, current_total_kg, participant_count, aggregation_window_end,
                        delivery_window_label, estimated_route_cost_inr, per_order_fee_inr, status, created_at, updated_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?, ?,?)
                    """,
                    (
                        group_order_id, group_code, sub["farmer_id"], first_it["listing_id"], first_it["product_id"],
                        area_cluster, collection_point, target_min_kg, new_grp_total, 1, win_end,
                        quote["economy_group"]["delivery_window"],
                        quote["economy_group"]["estimated_route_cost_inr"],
                        float(po["delivery_fee_inr"]), grp_status, now, now,
                    ),
                )

            conn.execute(
                "UPDATE orders SET group_order_id = ?, status = ?, updated_at = ? WHERE id = ?",
                (group_order_id, order_status, now, sub["id"]),
            )
            group_summary = {
                "group_order_id": group_order_id,
                "group_code": group_code,
                "area_cluster": area_cluster,
                "collection_point": collection_point,
                "current_total_kg": new_grp_total,
                "target_min_kg": target_min_kg,
                "participant_count": new_participants,
                "group_status": grp_status,
                "aggregation_window_end": win_end,
            }

        item_desc = ", ".join(f"{float(x['quantity_kg']):g} {x['unit']} {x['name_en']}" for x in items)
        conn.execute(
            "INSERT INTO notifications (id, user_id, title_ta, title_en, message_ta, message_en, category, is_read, created_at) VALUES (?,?,?,?,?,?, 'order', 0, ?)",
            (
                new_id("ntf"), sub["farmer_user_id"],
                "புதிய ஆர்டர் வந்தது!", f"New Suborder {sub['suborder_code']}",
                f"புதிய ஆர்டர் {sub['suborder_code']}: {item_desc} (₹{float(sub['subtotal_inr']):g}). நிகர தொகை (5% கமிஷன் கழிவு): ₹{float(sub['farmer_settlement_inr']):g}.",
                f"New Suborder {sub['suborder_code']}: {item_desc} (Subtotal ₹{float(sub['subtotal_inr']):g}, Est. Net Settlement ₹{float(sub['farmer_settlement_inr']):g}).",
                now,
            ),
        )

        express_stops.append({
            "type": "pickup",
            "farmer_id": sub["farmer_id"],
            "label": sub["farm_name"],
            "area": f"{sub['village']}, {sub['district']}",
            "latitude": float(sub["farm_lat"]),
            "longitude": float(sub["farm_lng"]),
            "load_kg": sub_weight,
        })

        first_it = items[0] if items else None
        finalized_suborders.append({
            "order_id": sub["id"],
            "order_code": sub["order_code"],
            "suborder_code": sub["suborder_code"],
            "parent_order_id": parent_id,
            "parent_order_code": po["parent_order_code"],
            "farmer_id": sub["farmer_id"],
            "farm_name": sub["farm_name"],
            "product_name_en": first_it["name_en"] if first_it else "",
            "quantity_kg": sub_weight,
            "subtotal_inr": float(sub["subtotal_inr"]),
            "total_inr": float(sub["total_inr"]),
            "commission_inr": float(sub["commission_inr"]),
            "farmer_settlement_inr": float(sub["farmer_settlement_inr"]),
            "status": order_status,
            "remaining_farmer_stock_kg": float(first_it["available_qty_kg"]) if first_it else 0.0,
            "group_order": group_summary,
            "delivery_otp": po["delivery_otp_code"],
        })

    if finalized_suborders and all(s["status"] == "pending_aggregation" for s in finalized_suborders):
        conn.execute("UPDATE parent_orders SET order_status = 'pending_aggregation', updated_at = ? WHERE id = ?", (now, parent_id))

    assignment_code = None
    existing_asg = conn.execute(
        "SELECT assignment_code FROM delivery_assignments WHERE parent_order_id = ?",
        (parent_id,),
    ).fetchone()
    if existing_asg:
        assignment_code = existing_asg["assignment_code"]
    elif checkout_mode == "express" and not is_pickup:
        express_stops.append({
            "type": "drop",
            "parent_order_id": parent_id,
            "label": cp["consumer_full_name"] if cp else "Customer",
            "area": area_cluster,
            "address": po["delivery_address"],
            "latitude": c_lat,
            "longitude": c_lng,
            "load_kg": total_weight_kg,
        })
        asg_id = new_id("dasg")
        assignment_code = f"DLV-{asg_id[-6:].upper()}"
        partner_earning = round(max(30.0, float(po["delivery_fee_inr"]) * 0.8), 2)
        conn.execute(
            """
            INSERT INTO delivery_assignments (
                id, assignment_code, delivery_mode, group_order_id, parent_order_id, partner_id, status,
                stops_json, total_weight_kg, total_distance_km, estimated_duration_min, partner_earning_inr,
                created_at, updated_at
            ) VALUES (?,?,'express',NULL,?,NULL,'unassigned',?,?,?,?,?,?,?)
            """,
            (
                asg_id, assignment_code, parent_id,
                json.dumps(express_stops, ensure_ascii=False),
                total_weight_kg, quote["max_distance_km"], quote["express"]["estimated_minutes"],
                partner_earning, now, now,
            ),
        )
        conn.execute("UPDATE orders SET delivery_assignment_id = ?, updated_at = ? WHERE parent_order_id = ?", (asg_id, now, parent_id))

    if cp:
        conn.execute(
            "INSERT INTO notifications (id, user_id, title_ta, title_en, message_ta, message_en, category, is_read, created_at) VALUES (?,?,?,?,?,?, 'order', 0, ?)",
            (
                new_id("ntf"), cp["consumer_user_id"],
                f"ஆர்டர் உறுதி: {po['parent_order_code']}", f"Order Confirmed: {po['parent_order_code']}",
                f"உங்கள் ஆர்டர் ({po['parent_order_code']}, ₹{float(po['total_inr']):g}) உறுதி செய்யப்பட்டது. டெலிவரி OTP: {po['delivery_otp_code']}.",
                f"Parent Order {po['parent_order_code']} (₹{float(po['total_inr']):g}, {len(finalized_suborders)} farmer suborder(s)) confirmed. Your Delivery OTP: {po['delivery_otp_code']}.",
                now,
            ),
        )

    return {
        "assignment_code": assignment_code,
        "orders": finalized_suborders,
    }


def create_settlement_for_suborder(
    conn: sqlite3.Connection,
    suborder_id: str,
    parent_order_id: str | None,
    farmer_id: str,
    gross_subtotal_inr: float,
) -> dict[str, Any]:
    pct = get_commission_pct(conn)
    commission_inr, net_inr = compute_commission(gross_subtotal_inr, pct)
    now = utc_now_iso()
    sid = new_id("stl")
    conn.execute(
        """
        INSERT INTO farmer_settlements (
            id, suborder_id, parent_order_id, farmer_id, gross_subtotal_inr,
            commission_rate_pct, commission_inr, net_settlement_inr, status, hold_reason, created_at, updated_at
        ) VALUES (?,?,?,?,?,?,?,?,'pending_fulfillment','',?,?)
        """,
        (sid, suborder_id, parent_order_id, farmer_id, gross_subtotal_inr, pct, commission_inr, net_inr, now, now),
    )
    conn.execute(
        "UPDATE orders SET commission_rate_pct = ?, commission_inr = ?, farmer_settlement_inr = ?, settlement_status = 'pending_fulfillment' WHERE id = ?",
        (pct, commission_inr, net_inr, suborder_id),
    )
    return {
        "settlement_id": sid,
        "gross_subtotal_inr": gross_subtotal_inr,
        "commission_rate_pct": pct,
        "commission_inr": commission_inr,
        "net_settlement_inr": net_inr,
    }


def mark_settlement_eligible_if_clear(conn: sqlite3.Connection, suborder_id: str) -> str:
    """
    Promote a farmer settlement to 'eligible' ONLY after:
    - Parent payment is captured
    - Suborder is delivered (via OTP/proof)
    - No open disputes, refund requests, or pending cancellation requests exist.
    """
    now = utc_now_iso()
    sub = conn.execute("SELECT * FROM orders WHERE id = ?", (suborder_id,)).fetchone()
    if not sub or sub["status"] != "delivered":
        return "pending_fulfillment"

    if sub["parent_order_id"]:
        po = conn.execute("SELECT payment_status FROM parent_orders WHERE id = ?", (sub["parent_order_id"],)).fetchone()
        if not po or po["payment_status"] not in ("captured", "partially_refunded"):
            return "pending_fulfillment"

    open_disputes = conn.execute(
        "SELECT COUNT(*) FROM support_tickets WHERE order_id = ? AND status IN ('open', 'in_review', 'escalated')",
        (suborder_id,),
    ).fetchone()[0]
    open_cancels = conn.execute(
        "SELECT COUNT(*) FROM cancellation_requests WHERE suborder_id = ? AND status IN ('pending', 'farmer_approved')",
        (suborder_id,),
    ).fetchone()[0]
    open_refunds = conn.execute(
        "SELECT COUNT(*) FROM refunds WHERE suborder_id = ? AND status IN ('requested', 'approved')",
        (suborder_id,),
    ).fetchone()[0]

    if open_disputes > 0 or open_cancels > 0 or open_refunds > 0:
        reason = "Open dispute, cancellation, or refund hold"
        conn.execute(
            "UPDATE farmer_settlements SET status = 'on_hold', hold_reason = ?, updated_at = ? WHERE suborder_id = ? AND status NOT IN ('settled', 'cancelled')",
            (reason, now, suborder_id),
        )
        conn.execute(
            "UPDATE orders SET settlement_status = 'on_hold', updated_at = ? WHERE id = ?",
            (now, suborder_id),
        )
        return "on_hold"

    conn.execute(
        "UPDATE farmer_settlements SET status = 'eligible', hold_reason = '', updated_at = ? WHERE suborder_id = ? AND status IN ('pending_fulfillment', 'on_hold')",
        (now, suborder_id),
    )
    conn.execute(
        "UPDATE orders SET settlement_status = 'eligible', updated_at = ? WHERE id = ? AND settlement_status IN ('pending_fulfillment', 'on_hold')",
        (now, suborder_id),
    )
    return "eligible"


def recalculate_settlement_after_partial_refund(conn: sqlite3.Connection, suborder_id: str, refunded_product_amount_inr: float) -> None:
    """Adjust eligible farmer settlement & 5% commission after a partial cancellation/refund."""
    stl = conn.execute("SELECT * FROM farmer_settlements WHERE suborder_id = ?", (suborder_id,)).fetchone()
    if not stl or stl["status"] in ("settled", "cancelled"):
        return
    new_gross = round(max(0.0, float(stl["gross_subtotal_inr"]) - float(refunded_product_amount_inr)), 2)
    pct = float(stl["commission_rate_pct"])
    new_comm, new_net = compute_commission(new_gross, pct)
    now = utc_now_iso()
    new_status = "cancelled" if new_gross <= 0 else stl["status"]
    conn.execute(
        "UPDATE farmer_settlements SET gross_subtotal_inr = ?, commission_inr = ?, net_settlement_inr = ?, status = ?, updated_at = ? WHERE id = ?",
        (new_gross, new_comm, new_net, new_status, now, stl["id"]),
    )
    conn.execute(
        "UPDATE orders SET commission_inr = ?, farmer_settlement_inr = ?, settlement_status = ?, updated_at = ? WHERE id = ?",
        (new_comm, new_net, new_status, now, suborder_id),
    )


def get_gateway_status_summary() -> dict[str, Any]:
    with read_db() as conn:
        settings_rows = conn.execute("SELECT key, value FROM marketplace_settings").fetchall()
    settings = {r["key"]: r["value"] for r in settings_rows}
    return {
        "gateway_provider": "razorpay" if config.HAS_RAZORPAY else "sandbox",
        "is_live": config.HAS_RAZORPAY and not config.PAYMENT_TEST_MODE_ONLY,
        "sandbox_mode": not config.HAS_RAZORPAY,
        "test_mode_only": config.PAYMENT_TEST_MODE_ONLY,
        "commission_pct": float(settings.get("platform_commission_pct", config.PLATFORM_COMMISSION_PCT)),
        "farmer_registration_fee_inr": float(settings.get("farmer_registration_fee_inr", config.FARMER_REGISTRATION_FEE_INR)),
        "configuration_note": (
            "Razorpay live/test gateway active via environment credentials."
            if config.HAS_RAZORPAY
            else "Running in Sandbox Payment Gateway mode. Set RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET, and RAZORPAY_WEBHOOK_SECRET in .env to enable live Razorpay transactions and split payouts."
        ),
    }
