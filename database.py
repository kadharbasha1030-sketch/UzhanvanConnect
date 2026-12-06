"""SQLite database helper with transactional concurrency protection & safe migrations."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .config import DB_PATH

_WRITE_LOCK = threading.RLock()
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def _resolve_db_path(db_path: Path | None = None) -> Path:
    if db_path is not None:
        return db_path
    env_path = (os.getenv("UZHAVAN_DB_PATH") or os.getenv("DB_PATH") or "").strip()
    return Path(env_path) if env_path else DB_PATH


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def new_id(prefix: str = "") -> str:
    uid = uuid.uuid4().hex[:12]
    return f"{prefix}_{uid}" if prefix else uid


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    path = _resolve_db_path(db_path)
    conn = sqlite3.connect(str(path), timeout=30.0, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA busy_timeout = 30000;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    return conn


def backup_database(dest_path: str | Path, db_path: Path | None = None) -> Path:
    """Create a consistent online snapshot of the SQLite database using sqlite3 backup()."""
    target = Path(dest_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with _WRITE_LOCK:
        src = get_connection(db_path)
        dst = sqlite3.connect(str(target))
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
    return target


def _table_columns(conn: sqlite3.Connection, table_name: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    return {r[1] for r in rows}


def _ensure_column(conn: sqlite3.Connection, table: str, col: str, ddl: str) -> None:
    cols = _table_columns(conn, table)
    if cols and col not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")


def _migrate_existing_schema(conn: sqlite3.Connection) -> None:
    """Safely upgrade an existing pre-upgrade SQLite database without losing data."""
    row = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='users'").fetchone()
    if row and row[0] and "delivery_partner" not in row[0]:
        conn.execute("PRAGMA foreign_keys = OFF;")
        conn.execute("PRAGMA legacy_alter_table = ON;")
        conn.execute("ALTER TABLE users RENAME TO users_legacy;")
        conn.execute(
            """
            CREATE TABLE users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                phone TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('farmer', 'consumer', 'delivery_partner', 'admin')),
                full_name TEXT NOT NULL,
                preferred_language TEXT NOT NULL DEFAULT 'ta',
                is_active INTEGER NOT NULL DEFAULT 1,
                mic_consent INTEGER NOT NULL DEFAULT 0,
                location_consent INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            """
        )
        conn.execute(
            """
            INSERT INTO users (id, email, phone, password_hash, role, full_name, preferred_language, is_active, mic_consent, location_consent, created_at)
            SELECT id, email, phone, password_hash, role, full_name, preferred_language, is_active, mic_consent, location_consent, created_at FROM users_legacy;
            """
        )
        conn.execute("DROP TABLE users_legacy;")
        conn.execute("PRAGMA legacy_alter_table = OFF;")
        conn.execute("PRAGMA foreign_keys = ON;")

    # Add missing columns to pre-existing tables if upgrading in place
    _ensure_column(conn, "farmer_profiles", "approval_status", "TEXT NOT NULL DEFAULT 'pending'")
    _ensure_column(conn, "farmer_profiles", "rejection_reason", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "farmer_profiles", "supporting_doc_ref", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "farmer_profiles", "supporting_doc_url", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "farmer_profiles", "registration_fee_paid", "INTEGER NOT NULL DEFAULT 0")
    _ensure_column(conn, "farmer_profiles", "registration_fee_status", "TEXT NOT NULL DEFAULT 'unpaid'")
    _ensure_column(conn, "farmer_profiles", "registration_fee_txn_id", "TEXT NOT NULL DEFAULT ''")

    _ensure_column(conn, "product_listings", "available_from", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "product_listings", "max_order_kg", "REAL DEFAULT NULL")
    _ensure_column(conn, "product_listings", "pickup_available", "INTEGER NOT NULL DEFAULT 1")
    _ensure_column(conn, "product_listings", "delivery_available", "INTEGER NOT NULL DEFAULT 1")
    _ensure_column(conn, "product_listings", "image_url_custom", "TEXT NOT NULL DEFAULT ''")

    _ensure_column(conn, "group_orders", "delivery_window_label", "TEXT NOT NULL DEFAULT 'Same-Day Evening (4 PM - 7 PM)'")
    _ensure_column(conn, "group_orders", "max_stops", "INTEGER NOT NULL DEFAULT 8")
    _ensure_column(conn, "group_orders", "route_distance_km", "REAL NOT NULL DEFAULT 0.0")
    _ensure_column(conn, "group_orders", "estimated_route_cost_inr", "REAL NOT NULL DEFAULT 40.0")
    _ensure_column(conn, "group_orders", "per_order_fee_inr", "REAL NOT NULL DEFAULT 10.0")
    _ensure_column(conn, "group_orders", "fallback_notified", "INTEGER NOT NULL DEFAULT 0")

    _ensure_column(conn, "orders", "parent_order_id", "TEXT")
    _ensure_column(conn, "orders", "suborder_code", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "orders", "commission_rate_pct", "REAL NOT NULL DEFAULT 5.0")
    _ensure_column(conn, "orders", "commission_inr", "REAL NOT NULL DEFAULT 0.0")
    _ensure_column(conn, "orders", "farmer_settlement_inr", "REAL NOT NULL DEFAULT 0.0")
    _ensure_column(conn, "orders", "settlement_status", "TEXT NOT NULL DEFAULT 'pending_fulfillment'")
    _ensure_column(conn, "orders", "farmer_accepted", "INTEGER NOT NULL DEFAULT 1")
    _ensure_column(conn, "orders", "rejection_reason", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "orders", "delivery_assignment_id", "TEXT")
    _ensure_column(conn, "orders", "stock_restored", "INTEGER NOT NULL DEFAULT 0")
    _ensure_column(conn, "orders", "cancelled_qty_kg", "REAL NOT NULL DEFAULT 0.0")

    _ensure_column(conn, "order_items", "cancelled_qty_kg", "REAL NOT NULL DEFAULT 0.0")
    _ensure_column(conn, "order_items", "refunded_inr", "REAL NOT NULL DEFAULT 0.0")

    _ensure_column(conn, "deliveries", "delivery_assignment_id", "TEXT")

    _ensure_column(conn, "payments", "parent_order_id", "TEXT")
    _ensure_column(conn, "payments", "payment_transaction_id", "TEXT")

    _ensure_column(conn, "voice_interactions", "language", "TEXT NOT NULL DEFAULT 'ta'")

    _ensure_column(conn, "parent_orders", "reservation_expires_at", "TEXT")
    _ensure_column(conn, "support_tickets", "parent_order_id", "TEXT")
    _ensure_column(conn, "support_tickets", "dispute_type", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "support_tickets", "evidence_image_url", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "support_tickets", "farmer_response", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "support_tickets", "partner_note", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "support_tickets", "refund_requested_inr", "REAL NOT NULL DEFAULT 0.0")

    # Upgrade CHECK constraints on existing pre-Phase-B databases if needed
    po_row = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='parent_orders'").fetchone()
    if po_row and po_row[0] and "cod_pending" not in po_row[0]:
        conn.execute("PRAGMA foreign_keys = OFF;")
        conn.execute("PRAGMA legacy_alter_table = ON;")
        conn.execute("ALTER TABLE parent_orders RENAME TO parent_orders_legacy;")
        conn.execute(
            """
            CREATE TABLE parent_orders (
                id TEXT PRIMARY KEY,
                parent_order_code TEXT UNIQUE NOT NULL,
                consumer_id TEXT NOT NULL REFERENCES consumer_profiles(id),
                delivery_mode TEXT NOT NULL DEFAULT 'economy_group' CHECK (delivery_mode IN ('express', 'economy_group')),
                fulfillment_mode TEXT NOT NULL DEFAULT 'group_hub' CHECK (fulfillment_mode IN ('doorstep', 'group_hub', 'farm_pickup')),
                delivery_area TEXT NOT NULL,
                delivery_address TEXT NOT NULL,
                delivery_lat REAL NOT NULL DEFAULT 13.0850,
                delivery_lng REAL NOT NULL DEFAULT 80.2101,
                subtotal_inr REAL NOT NULL CHECK (subtotal_inr >= 0),
                delivery_fee_inr REAL NOT NULL DEFAULT 0.0 CHECK (delivery_fee_inr >= 0),
                tax_inr REAL NOT NULL DEFAULT 0.0 CHECK (tax_inr >= 0),
                gateway_fee_inr REAL NOT NULL DEFAULT 0.0 CHECK (gateway_fee_inr >= 0),
                discount_inr REAL NOT NULL DEFAULT 0.0 CHECK (discount_inr >= 0),
                total_inr REAL NOT NULL CHECK (total_inr >= 0),
                payment_status TEXT NOT NULL DEFAULT 'pending' CHECK (payment_status IN ('pending', 'cod_pending', 'authorized', 'captured', 'failed', 'partially_refunded', 'refunded')),
                order_status TEXT NOT NULL DEFAULT 'confirmed' CHECK (order_status IN ('pending_aggregation', 'confirmed', 'in_progress', 'partially_fulfilled', 'delivered', 'cancelled', 'refunded')),
                reservation_expires_at TEXT,
                delivery_otp_hash TEXT NOT NULL DEFAULT '',
                delivery_otp_code TEXT NOT NULL DEFAULT '',
                otp_attempts INTEGER NOT NULL DEFAULT 0,
                otp_verified_at TEXT,
                idempotency_key TEXT UNIQUE,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )
        conn.execute(
            """
            INSERT INTO parent_orders (
                id, parent_order_code, consumer_id, delivery_mode, fulfillment_mode, delivery_area, delivery_address,
                delivery_lat, delivery_lng, subtotal_inr, delivery_fee_inr, tax_inr, gateway_fee_inr, discount_inr,
                total_inr, payment_status, order_status, reservation_expires_at, delivery_otp_hash, delivery_otp_code,
                otp_attempts, otp_verified_at, idempotency_key, created_at, updated_at
            )
            SELECT id, parent_order_code, consumer_id, delivery_mode, fulfillment_mode, delivery_area, delivery_address,
                   delivery_lat, delivery_lng, subtotal_inr, delivery_fee_inr, tax_inr, gateway_fee_inr, discount_inr,
                   total_inr, payment_status, order_status, reservation_expires_at, delivery_otp_hash, delivery_otp_code,
                   otp_attempts, otp_verified_at, idempotency_key, created_at, updated_at
            FROM parent_orders_legacy;
            """
        )
        conn.execute("DROP TABLE parent_orders_legacy;")
        conn.execute("PRAGMA legacy_alter_table = OFF;")
        conn.execute("PRAGMA foreign_keys = ON;")

    pay_row = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='payments'").fetchone()
    if pay_row and pay_row[0] and "cod_pending" not in pay_row[0]:
        conn.execute("PRAGMA foreign_keys = OFF;")
        conn.execute("PRAGMA legacy_alter_table = ON;")
        conn.execute("ALTER TABLE payments RENAME TO payments_legacy;")
        conn.execute(
            """
            CREATE TABLE payments (
                id TEXT PRIMARY KEY,
                order_id TEXT REFERENCES orders(id) ON DELETE CASCADE,
                parent_order_id TEXT REFERENCES parent_orders(id) ON DELETE CASCADE,
                payment_transaction_id TEXT REFERENCES payment_transactions(id),
                consumer_id TEXT NOT NULL REFERENCES consumer_profiles(id),
                amount_inr REAL NOT NULL CHECK (amount_inr >= 0),
                currency TEXT NOT NULL DEFAULT 'INR',
                method TEXT NOT NULL DEFAULT 'upi_test' CHECK (method IN ('upi_test', 'card_test', 'cod', 'upi_sandbox', 'card_sandbox', 'razorpay')),
                gateway_mode TEXT NOT NULL DEFAULT 'sandbox',
                status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'cod_pending', 'authorized', 'captured', 'partially_refunded', 'refunded', 'failed')),
                transaction_ref TEXT UNIQUE NOT NULL,
                confirmed_by_user INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );
            """
        )
        conn.execute("INSERT INTO payments SELECT * FROM payments_legacy;")
        conn.execute("DROP TABLE payments_legacy;")
        conn.execute("PRAGMA legacy_alter_table = OFF;")
        conn.execute("PRAGMA foreign_keys = ON;")

    smv_row = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='stock_movements'").fetchone()
    if smv_row and smv_row[0] and "reservation_hold" not in smv_row[0]:
        conn.execute("PRAGMA foreign_keys = OFF;")
        conn.execute("PRAGMA legacy_alter_table = ON;")
        conn.execute("ALTER TABLE stock_movements RENAME TO stock_movements_legacy;")
        conn.execute(
            """
            CREATE TABLE stock_movements (
                id TEXT PRIMARY KEY,
                listing_id TEXT NOT NULL REFERENCES product_listings(id) ON DELETE CASCADE,
                movement_type TEXT NOT NULL CHECK (movement_type IN ('initial', 'reservation_hold', 'reservation_release', 'sale_deduction', 'restock', 'cancellation_restore', 'refund_restore', 'surplus_archive', 'adjustment')),
                quantity_delta_kg REAL NOT NULL,
                balance_after_kg REAL NOT NULL CHECK (balance_after_kg >= 0),
                reference_type TEXT NOT NULL DEFAULT '',
                reference_id TEXT NOT NULL DEFAULT '',
                note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            """
        )
        conn.execute("INSERT INTO stock_movements SELECT * FROM stock_movements_legacy;")
        conn.execute("DROP TABLE stock_movements_legacy;")
        conn.execute("PRAGMA legacy_alter_table = OFF;")
        conn.execute("PRAGMA foreign_keys = ON;")


def init_db(db_path: Path | None = None) -> None:
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with _WRITE_LOCK:
        conn = get_connection(db_path)
        try:
            _migrate_existing_schema(conn)
            conn.executescript(schema_sql)
        finally:
            conn.close()


@contextmanager
def transaction(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Acquire an immediate write lock & SQLite IMMEDIATE transaction for atomic updates."""
    with _WRITE_LOCK:
        conn = get_connection(db_path)
        try:
            conn.execute("BEGIN IMMEDIATE;")
            yield conn
            conn.execute("COMMIT;")
        except Exception:
            try:
                conn.execute("ROLLBACK;")
            except sqlite3.Error:
                pass
            raise
        finally:
            conn.close()


@contextmanager
def read_db(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = get_connection(db_path)
    try:
        yield conn
    finally:
        conn.close()


def log_audit(
    conn: sqlite3.Connection,
    actor_user_id: str | None,
    actor_role: str,
    action: str,
    entity_type: str,
    entity_id: str,
    details: dict[str, Any] | None = None,
) -> None:
    """Append an immutable audit log entry inside the active transaction."""
    conn.execute(
        "INSERT INTO audit_logs (id, actor_user_id, actor_role, action, entity_type, entity_id, details_json, created_at) VALUES (?,?,?,?,?,?,?,?)",
        (
            new_id("aud"),
            actor_user_id,
            actor_role,
            action,
            entity_type,
            entity_id,
            json.dumps(details or {}, ensure_ascii=False),
            utc_now_iso(),
        ),
    )
