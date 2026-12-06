PRAGMA foreign_keys = ON;

-- 1. Users (4 roles: consumer/customer, farmer, delivery_partner, admin)
CREATE TABLE IF NOT EXISTS users (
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

-- 2. FarmerProfiles
CREATE TABLE IF NOT EXISTS farmer_profiles (
    id TEXT PRIMARY KEY,
    user_id TEXT UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    farm_name TEXT NOT NULL,
    village TEXT NOT NULL,
    district TEXT NOT NULL,
    street_area TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    bio_ta TEXT NOT NULL DEFAULT '',
    bio_en TEXT NOT NULL DEFAULT '',
    is_verified INTEGER NOT NULL DEFAULT 0,
    approval_status TEXT NOT NULL DEFAULT 'pending' CHECK (approval_status IN ('pending', 'approved', 'rejected', 'suspended')),
    rejection_reason TEXT NOT NULL DEFAULT '',
    verification_notes TEXT NOT NULL DEFAULT '',
    supporting_doc_ref TEXT NOT NULL DEFAULT '',
    supporting_doc_url TEXT NOT NULL DEFAULT '',
    registration_fee_paid INTEGER NOT NULL DEFAULT 0,
    registration_fee_status TEXT NOT NULL DEFAULT 'unpaid' CHECK (registration_fee_status IN ('unpaid', 'pending', 'verified', 'failed')),
    registration_fee_txn_id TEXT NOT NULL DEFAULT '',
    avg_rating REAL NOT NULL DEFAULT 4.8,
    total_reviews INTEGER NOT NULL DEFAULT 0,
    min_order_kg REAL NOT NULL DEFAULT 0.25,
    delivery_radius_km REAL NOT NULL DEFAULT 25.0,
    missed_call_code TEXT NOT NULL DEFAULT 'UZH-101',
    created_at TEXT NOT NULL
);

-- 3. ConsumerProfiles
CREATE TABLE IF NOT EXISTS consumer_profiles (
    id TEXT PRIMARY KEY,
    user_id TEXT UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    street_area TEXT NOT NULL,
    locality TEXT NOT NULL,
    city TEXT NOT NULL DEFAULT 'Chennai',
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    dietary_preferences TEXT NOT NULL DEFAULT 'vegetables,fruits,greens',
    monthly_budget_inr REAL NOT NULL DEFAULT 4000.0,
    created_at TEXT NOT NULL
);

-- 3b. DeliveryPartnerProfiles
CREATE TABLE IF NOT EXISTS delivery_partner_profiles (
    id TEXT PRIMARY KEY,
    user_id TEXT UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    address TEXT NOT NULL,
    city TEXT NOT NULL DEFAULT 'Chennai',
    service_area TEXT NOT NULL DEFAULT 'Chennai Metro',
    vehicle_type TEXT NOT NULL DEFAULT 'two_wheeler' CHECK (vehicle_type IN ('two_wheeler', 'three_wheeler', 'mini_van', 'pickup_truck')),
    vehicle_registration TEXT NOT NULL,
    max_capacity_kg REAL NOT NULL DEFAULT 60.0 CHECK (max_capacity_kg > 0),
    id_doc_ref TEXT NOT NULL DEFAULT '',
    license_number TEXT NOT NULL DEFAULT '',
    supporting_doc_url TEXT NOT NULL DEFAULT '',
    approval_status TEXT NOT NULL DEFAULT 'pending' CHECK (approval_status IN ('pending', 'approved', 'rejected', 'suspended')),
    rejection_reason TEXT NOT NULL DEFAULT '',
    is_online INTEGER NOT NULL DEFAULT 0,
    current_lat REAL,
    current_lng REAL,
    last_location_at TEXT,
    location_permission_granted INTEGER NOT NULL DEFAULT 0,
    total_deliveries INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 3c. CustomerAddresses
CREATE TABLE IF NOT EXISTS customer_addresses (
    id TEXT PRIMARY KEY,
    consumer_id TEXT NOT NULL REFERENCES consumer_profiles(id) ON DELETE CASCADE,
    label TEXT NOT NULL DEFAULT 'Home',
    recipient_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    street_area TEXT NOT NULL,
    locality TEXT NOT NULL,
    city TEXT NOT NULL DEFAULT 'Chennai',
    pincode TEXT NOT NULL DEFAULT '600040',
    latitude REAL NOT NULL DEFAULT 13.0850,
    longitude REAL NOT NULL DEFAULT 80.2101,
    is_default INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

-- 4. Products (Canonical Produce Catalog)
CREATE TABLE IF NOT EXISTS products (
    id TEXT PRIMARY KEY,
    slug TEXT UNIQUE NOT NULL,
    name_en TEXT NOT NULL,
    name_ta TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('vegetables', 'fruits', 'greens', 'grains', 'pulses')),
    unit TEXT NOT NULL DEFAULT 'kg',
    default_min_qty_kg REAL NOT NULL DEFAULT 0.25,
    shelf_life_days INTEGER NOT NULL DEFAULT 5,
    base_market_price_inr REAL NOT NULL,
    image_url TEXT NOT NULL,
    description_ta TEXT NOT NULL,
    description_en TEXT NOT NULL
);

-- 5. ProductListings
CREATE TABLE IF NOT EXISTS product_listings (
    id TEXT PRIMARY KEY,
    farmer_id TEXT NOT NULL REFERENCES farmer_profiles(id) ON DELETE CASCADE,
    product_id TEXT NOT NULL REFERENCES products(id),
    title_ta TEXT NOT NULL,
    title_en TEXT NOT NULL,
    description_ta TEXT NOT NULL DEFAULT '',
    description_en TEXT NOT NULL DEFAULT '',
    price_per_kg REAL NOT NULL CHECK (price_per_kg > 0),
    unit TEXT NOT NULL DEFAULT 'kg',
    harvest_date TEXT NOT NULL,
    available_from TEXT NOT NULL DEFAULT '',
    available_until TEXT NOT NULL,
    location_label TEXT NOT NULL,
    min_order_kg REAL NOT NULL DEFAULT 0.25 CHECK (min_order_kg > 0),
    max_order_kg REAL DEFAULT NULL,
    pickup_available INTEGER NOT NULL DEFAULT 1,
    delivery_available INTEGER NOT NULL DEFAULT 1,
    is_surplus_discounted INTEGER NOT NULL DEFAULT 0,
    discount_pct REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'active', 'unavailable', 'sold_out', 'expired', 'archived')),
    created_via TEXT NOT NULL DEFAULT 'manual' CHECK (created_via IN ('voice', 'manual', 'missed_call', 'harvest_plan')),
    quality_grade TEXT NOT NULL DEFAULT 'Uninspected',
    quality_notes TEXT NOT NULL DEFAULT '',
    quality_image_url TEXT NOT NULL DEFAULT '',
    image_url_custom TEXT NOT NULL DEFAULT '',
    confirmed_by_farmer INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 5b. Wishlists
CREATE TABLE IF NOT EXISTS wishlists (
    id TEXT PRIMARY KEY,
    consumer_id TEXT NOT NULL REFERENCES consumer_profiles(id) ON DELETE CASCADE,
    listing_id TEXT NOT NULL REFERENCES product_listings(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    UNIQUE (consumer_id, listing_id)
);

-- 6. StockInventory
CREATE TABLE IF NOT EXISTS stock_inventory (
    id TEXT PRIMARY KEY,
    listing_id TEXT UNIQUE NOT NULL REFERENCES product_listings(id) ON DELETE CASCADE,
    initial_qty_kg REAL NOT NULL CHECK (initial_qty_kg >= 0),
    available_qty_kg REAL NOT NULL CHECK (available_qty_kg >= 0),
    reserved_qty_kg REAL NOT NULL DEFAULT 0.0 CHECK (reserved_qty_kg >= 0),
    low_stock_threshold_kg REAL NOT NULL DEFAULT 15.0,
    version INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL
);

-- 6b. StockMovements (audit trail for deductions, restocks & restorations)
CREATE TABLE IF NOT EXISTS stock_movements (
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

-- 7. GroupOrders (Economy Group Delivery clusters)
CREATE TABLE IF NOT EXISTS group_orders (
    id TEXT PRIMARY KEY,
    group_code TEXT UNIQUE NOT NULL,
    farmer_id TEXT NOT NULL REFERENCES farmer_profiles(id),
    listing_id TEXT NOT NULL REFERENCES product_listings(id),
    product_id TEXT NOT NULL REFERENCES products(id),
    area_cluster TEXT NOT NULL,
    collection_point TEXT NOT NULL,
    target_min_kg REAL NOT NULL DEFAULT 10.0,
    current_total_kg REAL NOT NULL DEFAULT 0.0,
    participant_count INTEGER NOT NULL DEFAULT 0,
    aggregation_window_end TEXT NOT NULL,
    delivery_window_label TEXT NOT NULL DEFAULT 'Same-Day Evening (4 PM - 7 PM)',
    max_stops INTEGER NOT NULL DEFAULT 8,
    route_distance_km REAL NOT NULL DEFAULT 0.0,
    estimated_route_cost_inr REAL NOT NULL DEFAULT 40.0,
    per_order_fee_inr REAL NOT NULL DEFAULT 10.0,
    fallback_notified INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'confirmed', 'dispatched', 'completed', 'expired')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 7b. ParentOrders (one centralized customer checkout & payment across multiple farmers)
CREATE TABLE IF NOT EXISTS parent_orders (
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

-- 8. Orders (Farmer-Specific Suborders)
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    order_code TEXT UNIQUE NOT NULL,
    parent_order_id TEXT REFERENCES parent_orders(id) ON DELETE CASCADE,
    suborder_code TEXT NOT NULL DEFAULT '',
    consumer_id TEXT NOT NULL REFERENCES consumer_profiles(id),
    farmer_id TEXT NOT NULL REFERENCES farmer_profiles(id),
    group_order_id TEXT REFERENCES group_orders(id),
    order_type TEXT NOT NULL CHECK (order_type IN ('individual', 'group')),
    status TEXT NOT NULL DEFAULT 'confirmed' CHECK (status IN (
        'pending_aggregation', 'awaiting_farmer', 'confirmed', 'packed',
        'dispatched', 'in_transit', 'delivered', 'cancellation_requested',
        'cancelled', 'partially_refunded', 'refunded', 'rejected'
    )),
    subtotal_inr REAL NOT NULL CHECK (subtotal_inr >= 0),
    delivery_fee_inr REAL NOT NULL DEFAULT 0.0 CHECK (delivery_fee_inr >= 0),
    discount_inr REAL NOT NULL DEFAULT 0.0 CHECK (discount_inr >= 0),
    total_inr REAL NOT NULL CHECK (total_inr >= 0),
    commission_rate_pct REAL NOT NULL DEFAULT 5.0,
    commission_inr REAL NOT NULL DEFAULT 0.0,
    farmer_settlement_inr REAL NOT NULL DEFAULT 0.0,
    settlement_status TEXT NOT NULL DEFAULT 'pending_fulfillment',
    farmer_accepted INTEGER NOT NULL DEFAULT 1,
    rejection_reason TEXT NOT NULL DEFAULT '',
    delivery_mode TEXT NOT NULL DEFAULT 'group_hub' CHECK (delivery_mode IN ('group_hub', 'doorstep', 'farm_pickup')),
    delivery_area TEXT NOT NULL,
    delivery_address TEXT NOT NULL,
    delivery_assignment_id TEXT,
    stock_restored INTEGER NOT NULL DEFAULT 0,
    cancelled_qty_kg REAL NOT NULL DEFAULT 0.0,
    idempotency_key TEXT UNIQUE,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 9. OrderItems
CREATE TABLE IF NOT EXISTS order_items (
    id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    listing_id TEXT NOT NULL REFERENCES product_listings(id),
    product_id TEXT NOT NULL REFERENCES products(id),
    quantity_kg REAL NOT NULL CHECK (quantity_kg > 0),
    unit_price_inr REAL NOT NULL CHECK (unit_price_inr > 0),
    line_total_inr REAL NOT NULL CHECK (line_total_inr >= 0),
    cancelled_qty_kg REAL NOT NULL DEFAULT 0.0,
    refunded_inr REAL NOT NULL DEFAULT 0.0
);

-- 9b. DeliveryAssignments (Delivery Partner Workflow, Live GPS, Capacity, Earnings)
CREATE TABLE IF NOT EXISTS delivery_assignments (
    id TEXT PRIMARY KEY,
    assignment_code TEXT UNIQUE NOT NULL,
    delivery_mode TEXT NOT NULL DEFAULT 'express' CHECK (delivery_mode IN ('express', 'economy_group')),
    group_order_id TEXT REFERENCES group_orders(id),
    parent_order_id TEXT REFERENCES parent_orders(id),
    partner_id TEXT REFERENCES delivery_partner_profiles(id),
    status TEXT NOT NULL DEFAULT 'unassigned' CHECK (status IN (
        'unassigned', 'assigned', 'accepted', 'arrived_pickup',
        'picked_up', 'in_transit', 'delivered', 'failed', 'cancelled'
    )),
    stops_json TEXT NOT NULL DEFAULT '[]',
    total_weight_kg REAL NOT NULL DEFAULT 0.0,
    total_distance_km REAL NOT NULL DEFAULT 0.0,
    estimated_duration_min INTEGER NOT NULL DEFAULT 0,
    partner_earning_inr REAL NOT NULL DEFAULT 0.0,
    pickup_confirmed_at TEXT,
    delivered_at TEXT,
    gps_active INTEGER NOT NULL DEFAULT 0,
    current_lat REAL,
    current_lng REAL,
    last_gps_at TEXT,
    failure_reason TEXT NOT NULL DEFAULT '',
    evidence_image_url TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 10. Deliveries (Route Log & Compatibility Table)
CREATE TABLE IF NOT EXISTS deliveries (
    id TEXT PRIMARY KEY,
    group_order_id TEXT REFERENCES group_orders(id),
    order_id TEXT REFERENCES orders(id),
    delivery_assignment_id TEXT REFERENCES delivery_assignments(id),
    farmer_id TEXT NOT NULL REFERENCES farmer_profiles(id),
    delivery_area TEXT NOT NULL,
    route_sequence_json TEXT NOT NULL,
    total_distance_km REAL NOT NULL DEFAULT 0.0,
    estimated_duration_min INTEGER NOT NULL DEFAULT 0,
    driver_note TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'planned' CHECK (status IN ('planned', 'in_transit', 'delivered', 'failed')),
    scheduled_date TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 10b. DeliveryPartnerEarnings
CREATE TABLE IF NOT EXISTS delivery_partner_earnings (
    id TEXT PRIMARY KEY,
    assignment_id TEXT UNIQUE NOT NULL REFERENCES delivery_assignments(id) ON DELETE CASCADE,
    partner_id TEXT NOT NULL REFERENCES delivery_partner_profiles(id),
    amount_inr REAL NOT NULL CHECK (amount_inr >= 0),
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'eligible', 'settled')),
    payout_ref TEXT NOT NULL DEFAULT '',
    settled_at TEXT,
    created_at TEXT NOT NULL
);

-- 10c. PaymentTransactions (Centralized Gateway Ledger)
CREATE TABLE IF NOT EXISTS payment_transactions (
    id TEXT PRIMARY KEY,
    parent_order_id TEXT REFERENCES parent_orders(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id),
    purpose TEXT NOT NULL DEFAULT 'order_payment' CHECK (purpose IN ('order_payment', 'farmer_registration', 'express_upgrade')),
    consumer_id TEXT REFERENCES consumer_profiles(id),
    amount_inr REAL NOT NULL CHECK (amount_inr >= 0),
    currency TEXT NOT NULL DEFAULT 'INR',
    gateway_provider TEXT NOT NULL DEFAULT 'sandbox' CHECK (gateway_provider IN ('sandbox', 'razorpay')),
    gateway_order_id TEXT UNIQUE NOT NULL,
    gateway_payment_id TEXT NOT NULL DEFAULT '',
    gateway_signature TEXT NOT NULL DEFAULT '',
    payment_method TEXT NOT NULL DEFAULT 'upi_sandbox',
    status TEXT NOT NULL DEFAULT 'initiated' CHECK (status IN ('initiated', 'authorized', 'captured', 'failed', 'partially_refunded', 'refunded')),
    idempotency_key TEXT UNIQUE,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    verified_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 10d. PaymentAttempts (Webhook & Verification Logs)
CREATE TABLE IF NOT EXISTS payment_attempts (
    id TEXT PRIMARY KEY,
    payment_transaction_id TEXT NOT NULL REFERENCES payment_transactions(id) ON DELETE CASCADE,
    event_type TEXT NOT NULL,
    status TEXT NOT NULL,
    gateway_payload_json TEXT NOT NULL DEFAULT '{}',
    error_message TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

-- 11. Payments (Legacy/Order Link Compatibility Table)
CREATE TABLE IF NOT EXISTS payments (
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

-- 11b. FarmerPayoutAccounts (Encrypted private bank/UPI payout details)
CREATE TABLE IF NOT EXISTS farmer_payout_accounts (
    id TEXT PRIMARY KEY,
    farmer_id TEXT UNIQUE NOT NULL REFERENCES farmer_profiles(id) ON DELETE CASCADE,
    account_holder_name TEXT NOT NULL,
    bank_name TEXT NOT NULL DEFAULT '',
    account_number_encrypted TEXT NOT NULL DEFAULT '',
    account_last4 TEXT NOT NULL DEFAULT '',
    ifsc_code TEXT NOT NULL DEFAULT '',
    upi_id_encrypted TEXT NOT NULL DEFAULT '',
    upi_masked TEXT NOT NULL DEFAULT '',
    is_verified INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 11c. FarmerSettlements (5% Commission Ledger)
CREATE TABLE IF NOT EXISTS farmer_settlements (
    id TEXT PRIMARY KEY,
    suborder_id TEXT UNIQUE NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    parent_order_id TEXT REFERENCES parent_orders(id) ON DELETE CASCADE,
    farmer_id TEXT NOT NULL REFERENCES farmer_profiles(id),
    gross_subtotal_inr REAL NOT NULL CHECK (gross_subtotal_inr >= 0),
    commission_rate_pct REAL NOT NULL DEFAULT 5.0,
    commission_inr REAL NOT NULL DEFAULT 0.0,
    net_settlement_inr REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL DEFAULT 'pending_fulfillment' CHECK (status IN ('pending_fulfillment', 'on_hold', 'eligible', 'processing', 'settled', 'cancelled')),
    hold_reason TEXT NOT NULL DEFAULT '',
    payout_ref TEXT NOT NULL DEFAULT '',
    settled_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 11d. CancellationRequests
CREATE TABLE IF NOT EXISTS cancellation_requests (
    id TEXT PRIMARY KEY,
    suborder_id TEXT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    parent_order_id TEXT REFERENCES parent_orders(id) ON DELETE CASCADE,
    consumer_id TEXT NOT NULL REFERENCES consumer_profiles(id),
    farmer_id TEXT NOT NULL REFERENCES farmer_profiles(id),
    request_type TEXT NOT NULL DEFAULT 'full' CHECK (request_type IN ('full', 'partial')),
    requested_items_json TEXT NOT NULL DEFAULT '[]',
    refund_amount_inr REAL NOT NULL DEFAULT 0.0,
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'farmer_approved', 'approved', 'rejected')),
    farmer_note TEXT NOT NULL DEFAULT '',
    admin_note TEXT NOT NULL DEFAULT '',
    reviewed_by TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 11e. Refunds
CREATE TABLE IF NOT EXISTS refunds (
    id TEXT PRIMARY KEY,
    parent_order_id TEXT REFERENCES parent_orders(id) ON DELETE CASCADE,
    suborder_id TEXT REFERENCES orders(id) ON DELETE CASCADE,
    payment_transaction_id TEXT REFERENCES payment_transactions(id),
    consumer_id TEXT NOT NULL REFERENCES consumer_profiles(id),
    amount_inr REAL NOT NULL CHECK (amount_inr >= 0),
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'requested' CHECK (status IN ('requested', 'approved', 'rejected', 'processed', 'failed')),
    gateway_refund_id TEXT NOT NULL DEFAULT '',
    reviewed_by TEXT,
    processed_at TEXT,
    created_at TEXT NOT NULL
);

-- 12. Reviews
CREATE TABLE IF NOT EXISTS reviews (
    id TEXT PRIMARY KEY,
    order_id TEXT UNIQUE NOT NULL REFERENCES orders(id),
    consumer_id TEXT NOT NULL REFERENCES consumer_profiles(id),
    farmer_id TEXT NOT NULL REFERENCES farmer_profiles(id),
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment_en TEXT NOT NULL DEFAULT '',
    comment_ta TEXT NOT NULL DEFAULT '',
    verified_purchase INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

-- 13. Notifications
CREATE TABLE IF NOT EXISTS notifications (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title_ta TEXT NOT NULL,
    title_en TEXT NOT NULL,
    message_ta TEXT NOT NULL,
    message_en TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('order', 'stock', 'surplus', 'system', 'payment', 'delivery', 'dispute')),
    is_read INTEGER NOT NULL DEFAULT 0,
    audio_url TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

-- 14. VoiceInteractions
CREATE TABLE IF NOT EXISTS voice_interactions (
    id TEXT PRIMARY KEY,
    farmer_id TEXT NOT NULL REFERENCES farmer_profiles(id) ON DELETE CASCADE,
    language TEXT NOT NULL DEFAULT 'ta',
    raw_transcript_ta TEXT NOT NULL,
    detected_intent TEXT NOT NULL,
    extracted_json TEXT NOT NULL,
    missing_fields_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'parsed' CHECK (status IN ('parsed', 'needs_followup', 'awaiting_confirmation', 'confirmed', 'cancelled')),
    listing_id TEXT REFERENCES product_listings(id),
    ai_mode TEXT NOT NULL DEFAULT 'local_tamil_nlp',
    created_at TEXT NOT NULL
);

-- 15. PriceHistory
CREATE TABLE IF NOT EXISTS price_history (
    id TEXT PRIMARY KEY,
    product_id TEXT NOT NULL REFERENCES products(id),
    market_name TEXT NOT NULL,
    district TEXT NOT NULL,
    min_price_inr REAL NOT NULL,
    modal_price_inr REAL NOT NULL,
    max_price_inr REAL NOT NULL,
    recorded_date TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'TN Agri Market Reference'
);

-- 16. HarvestSchedules
CREATE TABLE IF NOT EXISTS harvest_schedules (
    id TEXT PRIMARY KEY,
    farmer_id TEXT NOT NULL REFERENCES farmer_profiles(id) ON DELETE CASCADE,
    product_id TEXT NOT NULL REFERENCES products(id),
    expected_harvest_date TEXT NOT NULL,
    estimated_qty_kg REAL NOT NULL CHECK (estimated_qty_kg > 0),
    reserved_qty_kg REAL NOT NULL DEFAULT 0.0 CHECK (reserved_qty_kg >= 0),
    expected_price_per_kg REAL NOT NULL CHECK (expected_price_per_kg > 0),
    status TEXT NOT NULL DEFAULT 'accepting_reservations' CHECK (status IN ('announced', 'accepting_reservations', 'harvested', 'converted_to_listing')),
    notes_ta TEXT NOT NULL DEFAULT '',
    notes_en TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

-- 17. DemandPredictions
CREATE TABLE IF NOT EXISTS demand_predictions (
    id TEXT PRIMARY KEY,
    product_id TEXT NOT NULL REFERENCES products(id),
    district TEXT NOT NULL,
    prediction_date TEXT NOT NULL,
    predicted_demand_kg REAL NOT NULL,
    confidence_score REAL NOT NULL,
    seasonal_factor REAL NOT NULL DEFAULT 1.0,
    model_info TEXT NOT NULL DEFAULT 'sklearn_gradient_boosting',
    created_at TEXT NOT NULL
);

-- 18. Expenses
CREATE TABLE IF NOT EXISTS expenses (
    id TEXT PRIMARY KEY,
    farmer_id TEXT NOT NULL REFERENCES farmer_profiles(id) ON DELETE CASCADE,
    category TEXT NOT NULL CHECK (category IN ('seeds', 'fertilizer', 'labor', 'transport', 'irrigation', 'other')),
    amount_inr REAL NOT NULL CHECK (amount_inr >= 0),
    description_ta TEXT NOT NULL DEFAULT '',
    description_en TEXT NOT NULL DEFAULT '',
    expense_date TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- 19. SupportTickets & Disputes
CREATE TABLE IF NOT EXISTS support_tickets (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    order_id TEXT REFERENCES orders(id),
    parent_order_id TEXT REFERENCES parent_orders(id),
    role TEXT NOT NULL,
    subject TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('complaint', 'dispute', 'refund', 'question', 'delivery_issue')),
    dispute_type TEXT NOT NULL DEFAULT '',
    evidence_image_url TEXT NOT NULL DEFAULT '',
    farmer_response TEXT NOT NULL DEFAULT '',
    partner_note TEXT NOT NULL DEFAULT '',
    refund_requested_inr REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'in_review', 'resolved', 'rejected', 'escalated')),
    resolution_note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Harvest Advance Reservations
CREATE TABLE IF NOT EXISTS harvest_reservations (
    id TEXT PRIMARY KEY,
    harvest_id TEXT NOT NULL REFERENCES harvest_schedules(id) ON DELETE CASCADE,
    consumer_id TEXT NOT NULL REFERENCES consumer_profiles(id),
    quantity_kg REAL NOT NULL CHECK (quantity_kg > 0),
    status TEXT NOT NULL DEFAULT 'reserved' CHECK (status IN ('reserved', 'converted', 'cancelled')),
    created_at TEXT NOT NULL
);

-- Marketplace Settings
CREATE TABLE IF NOT EXISTS marketplace_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

-- Immutable Audit Logs
CREATE TABLE IF NOT EXISTS audit_logs (
    id TEXT PRIMARY KEY,
    actor_user_id TEXT,
    actor_role TEXT NOT NULL,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    details_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

-- Rate limits (sliding-window fallback storage)
CREATE TABLE IF NOT EXISTS rate_limits (
    key TEXT NOT NULL,
    ts REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_listings_status ON product_listings(status);
CREATE INDEX IF NOT EXISTS idx_listings_farmer ON product_listings(farmer_id);
CREATE INDEX IF NOT EXISTS idx_orders_consumer ON orders(consumer_id);
CREATE INDEX IF NOT EXISTS idx_orders_farmer ON orders(farmer_id);
CREATE INDEX IF NOT EXISTS idx_orders_parent ON orders(parent_order_id);
CREATE INDEX IF NOT EXISTS idx_orders_group ON orders(group_order_id);
CREATE INDEX IF NOT EXISTS idx_parent_orders_consumer ON parent_orders(consumer_id);
CREATE INDEX IF NOT EXISTS idx_group_orders_lookup ON group_orders(farmer_id, listing_id, area_cluster, status);
CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id, is_read);
CREATE INDEX IF NOT EXISTS idx_delivery_assignments_partner ON delivery_assignments(partner_id, status);
CREATE INDEX IF NOT EXISTS idx_settlements_farmer ON farmer_settlements(farmer_id, status);
CREATE INDEX IF NOT EXISTS idx_stock_movements_listing ON stock_movements(listing_id, created_at);
CREATE INDEX IF NOT EXISTS idx_audit_logs_entity ON audit_logs(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_rate_limits_key_ts ON rate_limits(key, ts);

-- ============================================================================
-- ISOLATED INTERACTIVE LIVE MARKETPLACE DEMO TABLES
-- Completely separated from production users, listings, orders & payments.
-- Safe to run and reset publicly in both development and production showcase mode.
-- ============================================================================

CREATE TABLE IF NOT EXISTS live_demo_products (
    id TEXT PRIMARY KEY,
    product_code TEXT UNIQUE NOT NULL,
    farmer_name TEXT NOT NULL,
    farm_name TEXT NOT NULL,
    farm_location TEXT NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('vegetables', 'fruits', 'greens', 'grains')),
    price_per_kg REAL NOT NULL CHECK (price_per_kg > 0),
    available_stock_kg REAL NOT NULL CHECK (available_stock_kg >= 0),
    description TEXT NOT NULL DEFAULT '',
    image_url TEXT NOT NULL DEFAULT '/static/images/tomato.jpg',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS live_demo_orders (
    id TEXT PRIMARY KEY,
    order_code TEXT UNIQUE NOT NULL,
    customer_name TEXT NOT NULL,
    customer_phone TEXT NOT NULL,
    delivery_area TEXT NOT NULL,
    delivery_address TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    farmer_name TEXT NOT NULL,
    delivery_partner_name TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL CHECK (status IN (
        'Placed', 'Accepted', 'Rejected', 'Packed',
        'Assigned', 'Picked Up', 'Out for Delivery', 'Delivered'
    )),
    rejection_reason TEXT NOT NULL DEFAULT '',
    total_inr REAL NOT NULL CHECK (total_inr >= 0),
    timeline_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS live_demo_order_items (
    id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL REFERENCES live_demo_orders(id) ON DELETE CASCADE,
    product_id TEXT NOT NULL REFERENCES live_demo_products(id),
    product_name TEXT NOT NULL,
    category TEXT NOT NULL,
    quantity_kg REAL NOT NULL CHECK (quantity_kg > 0),
    price_per_kg REAL NOT NULL CHECK (price_per_kg > 0),
    line_total_inr REAL NOT NULL CHECK (line_total_inr >= 0),
    image_url TEXT NOT NULL DEFAULT '/static/images/tomato.jpg'
);

CREATE TABLE IF NOT EXISTS live_demo_notifications (
    id TEXT PRIMARY KEY,
    target_role TEXT NOT NULL CHECK (target_role IN ('all', 'farmer', 'customer', 'delivery')),
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    order_code TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_live_demo_products_active ON live_demo_products(is_active, created_at);
CREATE INDEX IF NOT EXISTS idx_live_demo_orders_status ON live_demo_orders(status, updated_at);
CREATE INDEX IF NOT EXISTS idx_live_demo_notifs_role ON live_demo_notifications(target_role, created_at);
