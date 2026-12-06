# UzhavanConnect Changelog

> Note: `git` is not installed in this environment and the workspace has no `.git` repository, so phase checkpoints are documented in this changelog instead of `git commit` calls.

---

## Phase A — Critical Bugs & Security

- **A1 (Undefined `os` & `pyflakes` cleanup):** Added `import os` in `backend/seed.py` and removed unused imports/variables across `backend/assets_gen.py`, `backend/main.py`, `backend/payments.py`, `backend/seed.py`, `backend/routes/admin_routes.py`, `backend/routes/delivery_routes.py`, `backend/routes/farmer_routes.py`, `backend/routes/consumer_routes.py`, `backend/routes/payment_routes.py`, and `tests/test_uzhavanconnect.py`. `pyflakes backend tests run.py` passes with zero diagnostics.
- **A2 (Demo reset gating):** Gated `POST /api/demo/reset` (`backend/routes/shared_routes.py`) and `POST /api/admin/demo/reset` (`backend/routes/admin_routes.py`) so they are only allowed when `UZHAVAN_ENV=development` (returning HTTP 403 otherwise). Also guarded `seed_database(force=True)` in `backend/seed.py` against running in production.
- **A3 (Demo login gating & `demo_mode` flag):** Gated `POST /api/auth/demo-login` (`backend/routes/auth_routes.py`) to `UZHAVAN_ENV=development`. Added `demo_mode` boolean to `GET /api/health` (`backend/routes/shared_routes.py`). Updated `frontend/static/js/app.js` and `frontend/static/js/adminDashboard.js` so Quick Demo Login buttons, the "Live Demo" button, "Switch Role" dropdown, and "Reset Demo Database" button render only when `demo_mode` is `true` (landing CTAs navigate to `#signin` when `demo_mode` is `false`).
- **A4 (Production secret & origin validation):** Added `is_placeholder_secret` and `validate_production_settings` in `backend/config.py` (invoked on import and FastAPI lifespan startup in `backend/main.py`) requiring non-placeholder `UZHAVAN_SECRET_KEY` (>=32 chars), `UZHAVAN_PAYOUT_KEY` (>=32 chars), explicit `ALLOWED_ORIGINS` (not empty or `*`), and `RAZORPAY_WEBHOOK_SECRET` when Razorpay is active in `UZHAVAN_ENV=production`. In development, placeholder or missing secrets are replaced with random per-process keys so payment/webhook/encryption keys are never derived from placeholders. Updated `backend/payments.py` so Razorpay webhooks never fall back to `RAZORPAY_KEY_SECRET` or `SECRET_KEY`.
- **A5 (Production seeding):** Updated `backend/seed.py` so `UZHAVAN_ENV=production` seeds only `products`, `marketplace_settings`, `price_history`, and an optional admin account from `ADMIN_EMAIL` / `ADMIN_PASSWORD` (no demo users or sample orders). Replaced `<DEMO_USER_PASSWORD>` / `<DEMO_ADMIN_PASSWORD>` defaults with `uzhavan-dev-demo-user` / `uzhavan-dev-demo-admin`. Updated `.env.example`.
- **A6 (Telephony IVR gating):** Gated `POST /api/telephony/missed-call` and `POST /api/telephony/ivr-confirm` (`backend/routes/shared_routes.py`) to development demo mode only and required a matching `X-Telephony-Secret` header against `TELEPHONY_SECRET` (added to `backend/config.py` and `.env.example`).
- **A7 (Hardened image uploads):** Added `backend/uploads.py` (`save_validated_image`) enforcing jpg/png/webp only, Pillow `verify()` + `load()` content validation, explicit rejection of SVG/HTML, 5 MB max size, and random generated filenames (ignoring user filenames). Applied to all 4 image `UploadFile` endpoints (`backend/routes/farmer_routes.py` photo & quality-inspect, `backend/routes/consumer_routes.py` dispute photo, `backend/routes/delivery_routes.py` issue photo). `/uploads` responses include `X-Content-Type-Options: nosniff`.
- **A8 (Rate limiting):** Added `backend/rate_limit.py` (in-memory sliding window + SQLite `rate_limits` table fallback in `backend/schema.sql`) and enforced limits on `/api/auth/login` (5 failed attempts / 15 min per IP+identifier), `/api/auth/register` (10 / 15 min per IP), `/api/delivery/assignments/{id}/verify-otp` (5 failed attempts / 15 min per IP+assignment), and `/api/support/ask` (20 / 15 min per IP+user).
- **A9 (Production hardening & security headers):** Disabled `/docs`, `/redoc`, and `/openapi.json` in `backend/main.py` when `UZHAVAN_ENV=production`. Added middleware setting `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Permissions-Policy: microphone=(self), geolocation=(self)`. Updated `firebase.json` `Permissions-Policy` to match.
- **A10 (Fernet encryption & migration):** Replaced the custom SHA-256 stream cipher in `backend/security.py` with `cryptography.fernet.Fernet` (`v2$` prefix), preserving legacy `v1$` decryption and adding `migrate_secret_to_v2`. Added `cryptography` to `requirements.txt`.
- **Tests:** Added `test_phase_a_security_and_hardening` to `tests/test_uzhavanconnect.py` and verified all 7 tests pass (`ALL TESTS PASSED!`).

### Files Touched (Phase A)
- `backend/config.py`, `backend/security.py`, `backend/uploads.py`, `backend/rate_limit.py`, `backend/schema.sql`, `backend/seed.py`, `backend/payments.py`, `backend/auth.py`, `backend/assets_gen.py`, `backend/main.py`
- `backend/routes/shared_routes.py`, `backend/routes/auth_routes.py`, `backend/routes/admin_routes.py`, `backend/routes/farmer_routes.py`, `backend/routes/consumer_routes.py`, `backend/routes/delivery_routes.py`, `backend/routes/payment_routes.py`
- `frontend/static/js/app.js`, `frontend/static/js/adminDashboard.js`
- `.env.example`, `firebase.json`, `requirements.txt`, `tests/test_uzhavanconnect.py`, `CHANGELOG.md`

---

## Phase B — Real Payment Flow

- **B1 (Pending order + 15-minute stock reservation):** Updated `POST /api/consumer/orders` (`backend/routes/consumer_routes.py`) so online checkouts create `parent_orders` with `payment_status='pending'` and `reservation_expires_at` (+15 minutes), reserve stock (`available_qty_kg` deducted, `reserved_qty_kg` incremented, `reservation_hold` logged in `stock_movements`), and create + return the gateway order without prematurely marking payments `captured`. Added `release_expired_reservations` (`backend/payments.py`) and hooked it into marketplace preview, consumer marketplace, order list, order placement, and payment verification to release unpaid stock after 15 minutes.
- **B2 (Verification endpoint & idempotent webhook):** Added `POST /api/payments/orders/verify` (`backend/routes/payment_routes.py`) to verify the HMAC gateway signature, fetch live Razorpay payment status/order/amount when Razorpay is active, and only then mark `parent_orders`, `payments`, and `payment_transactions` `captured` while finalizing stock reservation, Economy Group clustering, Express delivery assignments, and notifications via `finalize_paid_parent_order`. Hardened `POST /api/payments/webhook` to require `RAZORPAY_WEBHOOK_SECRET` when Razorpay is configured and handle duplicate `payment.captured` / `order.paid` / `payment.failed` events idempotently.
- **B3 (COD lifecycle):** Added `'cod_pending'` to `parent_orders.payment_status` and `payments.status` in `backend/schema.sql` and `backend/database.py` migrations. COD orders start as `payment_status='cod_pending'` and transition to `'captured'` when the delivery partner verifies the customer OTP in `POST /api/delivery/assignments/{id}/verify-otp` (`backend/routes/delivery_routes.py`), making farmer settlements eligible.
- **B4 (Strict gateway error handling):** Updated `create_gateway_order` and `fetch_razorpay_payment` (`backend/payments.py`) so Razorpay API failures return HTTP 502 errors and never silently fall back to sandbox. Sandbox checkout and `POST /api/payments/sandbox/sign-test-payment` are restricted to `UZHAVAN_ENV=development` (HTTP 503/403 in production).
- **B5 (Frontend checkout integration):** Updated `frontend/static/js/consumerDashboard.js`, `frontend/static/js/farmerDashboard.js`, `frontend/static/js/api.js` (`loadRazorpayCheckout`), and `frontend/static/js/app.js` (`runThirteenStepDemo`) so development mode routes sandbox payments cleanly through `create -> sign-test-payment -> verify`, COD orders complete directly, and live Razorpay mode opens Razorpay Checkout and verifies the callback via `/api/payments/orders/verify`.
- **B6 (Tests):** Updated existing checkout tests and added `test_phase_b_real_payment_flow` in `tests/test_uzhavanconnect.py` covering pending orders + hidden OTP, invalid signature rejection, successful verification, expired 15-minute reservations, duplicate idempotent webhooks, COD completion via OTP, and strict Razorpay/production failure handling. `pyflakes` and all 8 tests pass (`ALL TESTS PASSED!`).

### Files Touched (Phase B)
- `backend/schema.sql`, `backend/database.py`, `backend/payments.py`
- `backend/routes/consumer_routes.py`, `backend/routes/payment_routes.py`, `backend/routes/delivery_routes.py`, `backend/routes/shared_routes.py`
- `frontend/static/js/api.js`, `frontend/static/js/consumerDashboard.js`, `frontend/static/js/farmerDashboard.js`, `frontend/static/js/app.js`
- `tests/test_uzhavanconnect.py`, `CHANGELOG.md`

---

## Phase C — Mobile Responsive Fixes (No Desktop Look Changes)

- **C1 (Replaced fixed inline widths with CSS classes):** Replaced inline width/flex styles on marketplace filter controls and quantity inputs (`frontend/static/js/consumerDashboard.js`), OTP input (`frontend/static/js/deliveryDashboard.js`), partner assign/dispute note/report date inputs (`frontend/static/js/adminDashboard.js`), listing meta/order status/report date/CV file input (`frontend/static/js/farmerDashboard.js`), support chat input (`frontend/static/js/supportWidget.js`), and role switcher (`frontend/static/js/app.js`) with CSS classes in `frontend/static/css/app.css` that preserve desktop dimensions while stacking full-width under `@media (max-width: 680px)`.
- **C2 (Responsive tables):** Wrapped the earnings table in `frontend/static/js/deliveryDashboard.js` inside `<div class="table-wrap">` and verified every table across all dashboards is wrapped. Added `max-width: 100%; -webkit-overflow-scrolling: touch;` to `.table-wrap`.
- **C3 (Stop iOS zoom-on-focus):** Set `font-size: 16px` on inputs, selects, and textareas inside `@media (max-width: 680px)`.
- **C4 (Compact mobile topbar):** Under `@media (max-width: 680px)`, hid `.brand-sub`, scaled `.brand-logo` to 34px, and made `.topbar-actions` a single horizontally scrollable row (`flex-wrap: nowrap; overflow-x: auto;`) so the topbar stays compact without covering content.
- **C5 (Scrollable mobile tabs):** Under `@media (max-width: 680px)`, converted `.tabs` to a single horizontally scrollable row with `flex-shrink: 0` on `.tab-btn`.
- **C6 (iOS viewport, overflow, safe-area & theme-color):** Replaced `100vh` and `max-height: 90vh` with `dvh` (+ `vh` fallbacks) in `frontend/static/css/app.css`. Removed `overflow-x: hidden` from `html` and applied `overflow-x: clip` + safe-area inset padding on `body`, `.topbar`, and `.toast-container`. Added `min-width: 0` on `.grid > *` and `.card` and `minmax(min(278px, 100%), 1fr)` on `.grid-auto`. Added `viewport-fit=cover` and `<meta name="theme-color" content="#15803D" />` in `frontend/index.html`.
- **C7 (Touch targets & hover isolation):** Added `touch-action: manipulation` on interactive elements, enforced `min-height: 44px` on buttons, tabs, pills, and mobile icon controls under `@media (max-width: 680px)`, and scoped `:hover` visual styles inside `@media (hover: hover) and (pointer: fine)`.
- **C8 (Image optimization & lazy loading):** Compressed large `.jpg` assets in `frontend/static/images/` in place (max width 1200px, quality ~74–78, all <=141 KB; left small <40 KB/CV sample JPGs intact). Added `loading="lazy"`, `decoding="async"`, and `width`/`height` attributes to all `<img>` tags in JS templates except the hero image (`hero-farm.jpg`).
- **C9 (`#dashboard` deep-link routing):** Updated `frontend/static/js/app.js` so visiting `#dashboard` while logged out displays the Sign In page and returns to `#dashboard` immediately after login (and resets hash to `#home` on logout).
- **Tests:** `pyflakes` and all 8 tests pass (`ALL TESTS PASSED!`).

### Files Touched (Phase C)
- `frontend/index.html`, `frontend/static/css/app.css`
- `frontend/static/js/app.js`, `frontend/static/js/consumerDashboard.js`, `frontend/static/js/deliveryDashboard.js`, `frontend/static/js/adminDashboard.js`, `frontend/static/js/farmerDashboard.js`, `frontend/static/js/supportWidget.js`
- `frontend/static/images/*.jpg`, `CHANGELOG.md`

---

## Phase D — Reliable AI Voice Flow

- **D1 (`MediaRecorder` server fallback):** Added automatic `MediaRecorder` fallback (`startMediaRecorderFallback` in `frontend/static/js/farmerDashboard.js`) that picks `audio/webm` or `audio/mp4` (iOS Safari), records via mic, uploads to `POST /api/farmer/voice/transcribe`, fills `#tamil-voice-input`, and runs `processVoiceTranscript`. Triggers automatically when `SpeechRecognition` is unavailable or emits `network`, `service-not-allowed`, `language-not-supported`, or `audio-capture` via `shouldUseServerVoiceFallback`, reusing the existing mic button and `#voice-studio-alert`.
- **D2 (Mobile `continuous = false` & Android Chrome deduplication):** Set `rec.continuous = !isMobileVoiceDevice()` (`false` on mobile) and replaced append-style transcript handling with index-keyed `finalSegmentsByIndex` tracking in `rec.onresult` to stop Android Chrome duplicate text.
- **D3 (Removed `getUserMedia` probe):** Removed the pre-recognition `getUserMedia` hardware probe before `rec.start()` so mobile microphones are never locked prior to `SpeechRecognition`.
- **D4 (Backend transcribe hardening):** Updated `transcribe_uploaded_audio` (`backend/ai/tamil_nlp.py`) and `POST /api/farmer/voice/transcribe` (`backend/routes/farmer_routes.py`) to accept `audio/webm`, `audio/mp4`, `audio/ogg`, and `audio/wav`, derive matching filenames (`voice.webm`, `voice.mp4`, `voice.ogg`, `voice.wav`), raise HTTP timeouts to 30 seconds, fall back to Gemini automatically if OpenAI Whisper fails, return clear error details, and support `ta` and `en`.
- **D5 (Draft-stage voice access for unapproved farmers):** Updated `/api/farmer/voice/transcribe`, `/api/farmer/voice/parse`, and `/api/farmer/voice/followup` to require `farmer` role (`require_role("farmer")`) while keeping live publish (`confirm=True` in `/api/farmer/voice/confirm`) gated with a clear approval-required message. Updated `frontend/static/js/farmerDashboard.js` to allow draft creation and show the approval notice inline.
- **D6 (TTS caching & mobile autoplay compliance):** Added in-memory + disk hash caching (`_TTS_MEMORY_CACHE`) in `synthesize_tamil_speech` (`backend/ai/tamil_nlp.py`). Removed automatic TTS calls after async API fetches in `farmerDashboard.js` and `supportWidget.js` so playback starts only from explicit user taps; updated `speakText` (`frontend/static/js/api.js`) to pre-allocate `Audio` on tap and handle `NotAllowedError` / playback failures cleanly.
- **D7 (Tests):** Added `test_phase_d_voice_and_tts` to `tests/test_uzhavanconnect.py` covering mocked OpenAI/Gemini transcription, MIME extension selection, 30s timeout, Gemini fallback, unapproved farmer draft vs publish block, TTS hash caching, and frontend fallback/mobile rules. All 9 tests and `pyflakes` pass.

### Files Touched (Phase D)
- `backend/ai/tamil_nlp.py`, `backend/routes/farmer_routes.py`
- `frontend/static/js/api.js`, `frontend/static/js/farmerDashboard.js`, `frontend/static/js/supportWidget.js`
- `tests/test_uzhavanconnect.py`, `CHANGELOG.md`

---

## Phase E — Reliability, Performance, i18n, PWA & Dependency Alignment

- **E1 (Persistence & Cloud Run warning):** Made `DB_PATH` (`UZHAVAN_DB_PATH` / `DB_PATH`) and `UPLOAD_DIR` (`UZHAVAN_UPLOAD_DIR` / `UPLOAD_DIR`) configurable in `backend/config.py` and `backend/database.py`. Added `is_ephemeral_cloud_run_sqlite` and a startup `WARNING` log in `backend/main.py` when `K_SERVICE` is set with a non-persistent local SQLite path. Updated `Dockerfile` (creates `/data/uploads`, sets `VOLUME ["/data"]`, defaults `UZHAVAN_DB_PATH=/data/uzhavanconnect.db` & `UZHAVAN_UPLOAD_DIR=/data/uploads`), `.env.example`, `firebase.json` (static/PWA cache headers + Cloud Run rewrites), and `README.md` with single-instance `--max-instances=1` + persistent volume instructions.
- **E2 (`GZipMiddleware`, `Cache-Control`, and lazy-loaded dashboards):** Enabled `GZipMiddleware(minimum_size=500)` in `backend/main.py` and added `Cache-Control` headers (`public, max-age=2592000, immutable` for `/static/images/` & `/static/audio/`; `public, max-age=300, must-revalidate` for `/static/js/` & `/static/css/`; `no-cache` for `/`, `/index.html`, `/sw.js`, `/manifest.webmanifest`). Refactored `frontend/static/js/app.js` to dynamically `import()` each role's dashboard module only on login for that role.
- **E3 (Full bilingual i18n & Tamil typography):** Expanded `frontend/static/js/i18n.js` to 426 matched `en`/`ta` keys and wired labels, headings, buttons, table headers, placeholders, and notices across `app.js`, `supportWidget.js`, `charts.js`, `consumerDashboard.js`, `farmerDashboard.js`, `deliveryDashboard.js`, and `adminDashboard.js`. Updated `frontend/static/js/api.js` (`setLang` + module init) to sync `document.documentElement.lang` (`en`/`ta`) and added `html[lang="ta"]` `--font-tamil` styling in `frontend/static/css/app.css`.
- **E4 (PWA manifest, icons & service worker):** Generated `frontend/static/images/icon-192.png` and `frontend/static/images/icon-512.png` from `logo.svg`, added `frontend/manifest.webmanifest` and `frontend/sw.js` (caching app shell & static assets; network-only for `/api/` and `/uploads/`), served `/manifest.webmanifest` and `/sw.js` from `backend/main.py`, linked manifest/apple-touch-icon in `frontend/index.html`, and registered `/sw.js` in `frontend/static/js/app.js`.
- **E5 (Dependency pinning & Python alignment):** Switched `requirements.txt` to pinned runtime versions (`opencv-python-headless==5.1.0.95` instead of `opencv-python`), moved dev/test packages (`pytest`, `pyflakes`, `playwright`) into `requirements-dev.txt`, dropped unused X11/OpenGL apt deps from `Dockerfile`, and aligned `README.md` to Python 3.12 matching `Dockerfile`.
- **Tests:** Added `test_phase_e_reliability_perf_i18n_and_pwa` to `tests/test_uzhavanconnect.py` verifying config paths, Cloud Run warning logic, gzip + cache headers, dynamic imports, 100% i18n parity, PWA endpoints/icons, pinned dependencies, and headless OpenCV analysis.

### Files Touched (Phase E)
- `backend/config.py`, `backend/database.py`, `backend/main.py`
- `frontend/index.html`, `frontend/manifest.webmanifest`, `frontend/sw.js`, `frontend/static/css/app.css`
- `frontend/static/images/icon-192.png`, `frontend/static/images/icon-512.png`
- `frontend/static/js/i18n.js`, `frontend/static/js/api.js`, `frontend/static/js/app.js`, `frontend/static/js/charts.js`, `frontend/static/js/supportWidget.js`, `frontend/static/js/consumerDashboard.js`, `frontend/static/js/farmerDashboard.js`, `frontend/static/js/deliveryDashboard.js`, `frontend/static/js/adminDashboard.js`
- `.env.example`, `Dockerfile`, `firebase.json`, `README.md`, `requirements.txt`, `requirements-dev.txt`, `tests/test_uzhavanconnect.py`, `CHANGELOG.md`

---

## Phase F — Verification & Final Hardening

- **F1 (`pyflakes` & unit/API test suite):** Ran `pyflakes backend tests run.py` (exit 0, zero warnings), `pytest tests/test_uzhavanconnect.py -v` (`10 passed`), and `tests/test_uzhavanconnect.py` (`ALL TESTS PASSED!`). Note: `git` CLI and `.git` repository are absent in this workspace environment, so changes could not be committed with `git commit`.
- **F2 & F3 (Mobile Playwright & Voice Fallback script):** Added `tests/playwright_mobile_verify.py` (takes `BASE_URL`, defaults to `http://127.0.0.1:8000`; supports `--serve` on configurable `VERIFY_PORT`). Verified both `360x640` and `390x844` across all 4 demo roles (`consumer`, `farmer`, `delivery_partner`, `admin`) and all 24 role tabs, language toggling (`en` <-> `ta`), zero horizontal overflow, zero console/page errors, zero failed same-origin requests, >=44px mobile touch targets, and the `MediaRecorder` + mocked `/api/farmer/voice/transcribe` voice fallback (`qty=25`, `price=30` parsed into `#tamil-voice-input` and draft card).
- **Mobile CSS fixes discovered during F2:** Fixed `.toast-container` on `@media (max-width: 640px)` (`top: auto; bottom: calc(16px + env(safe-area-inset-bottom));`) so toasts never stretch over the mobile topbar, added `min-width: 44px` to `.btn`, `.btn-sm`, `.role-pill-btn`, `.qty-pill`, `.voice-chip` on mobile, and set mobile `.topbar` (`<= 680px`) to `position: static;` so it never covers scrolled dashboard controls.
- **F4 (Live tunnel vs localhost comparison):** Probed the temporary Cloudflare quick tunnel URL (`/api/health`) and observed `HTTP 530` (tunnel offline / origin disconnected); full Playwright E2E mobile verification ran and passed against local server (`task-623`, port 18000).

### Files Touched (Phase F)
- `frontend/static/css/app.css`
- `tests/playwright_mobile_verify.py`, `CHANGELOG.md`

---

## Phase G — Final Production Readiness Audit

- **Pre-Audit Backup:** Created a timestamped zip backup (`pre_phase_g_backup.zip`, 92 files, excluding `.env`, `.db`, caches, and uploads) in the session scratch directory before making Phase G modifications.
- **Audit Fixes Applied:**
  - **SQLite Storage & Recovery (`README.md`, `backend/database.py`):** Replaced unsafe Cloud Storage FUSE (`type=cloud-storage`) Cloud Run deployment instructions in `README.md` with explicit warnings that Cloud Storage FUSE is not POSIX-lock/WAL safe for SQLite, documenting POSIX Filestore NFS / Persistent Disk single-instance (`--max-instances=1`) and Cloud SQL PostgreSQL migration options. Added `PRAGMA busy_timeout = 30000`, `PRAGMA synchronous = NORMAL`, and an online WAL-safe snapshot helper `backup_database()` in `backend/database.py`.
  - **Payment & Refund Integrity (`backend/routes/payment_routes.py`, `backend/routes/farmer_routes.py`, `backend/routes/admin_routes.py`, `backend/routes/consumer_routes.py`):** Added Razorpay `order_id` and `amount` validation to `verify_farmer_registration_fee`, handled malformed JSON webhook bodies cleanly (HTTP 400), prevented bogus refund creation when rejecting or cancelling unpaid/COD orders (`txn["status"] == "captured"` guard), and blocked `request_cancellation` submissions on already cancelled/refunded/dispatched orders.
- **Verification Results:**
  - `pyflakes backend tests run.py`: exit code 0, zero warnings.
  - `tests/test_uzhavanconnect.py` (including new `test_phase_g_production_readiness_audit` covering RBAC, IDOR checks, manual product CRUD/search, mocked Razorpay test-mode flow, amount mismatch blocking, webhook failure stock release, admin `.xlsx` workbook export, and `backup_database` snapshots): `ALL TESTS PASSED!` across all 11 test functions.
  - `tests/playwright_mobile_verify.py --serve`: passed across `360x640`, `390x844`, and `430x932` across all 4 demo roles, all 24 tabs, both English (`en`) and Tamil (`ta`) UI modes, zero blank microphone popup verification, and the `MediaRecorder` + mocked `/api/farmer/voice/transcribe` fallback check.

### Files Touched (Phase G)
- `backend/database.py`, `backend/routes/payment_routes.py`, `backend/routes/consumer_routes.py`, `backend/routes/farmer_routes.py`, `backend/routes/admin_routes.py`
- `README.md`, `tests/test_uzhavanconnect.py`, `tests/playwright_mobile_verify.py`, `CHANGELOG.md`

---

## Render FREE Docker Preparation (Temporary Ephemeral Hosting)

- **Ephemeral `/tmp` storage defaults (`Dockerfile`, `render.yaml`):** Configured default container paths `UZHAVAN_DB_PATH=/tmp/uzhavanconnect.db` and `UZHAVAN_UPLOAD_DIR=/tmp/uploads` (and `/tmp/uploads` directory creation in `Dockerfile`) so Render FREE containers without persistent disks have guaranteed writable storage while still supporting `/data/...` overrides on persistent hosts. Added `render.yaml` (`plan: free`, `runtime: docker`, `healthCheckPath: /api/health`).
- **`PORT` & `0.0.0.0` binding (`run.py`, `backend/config.py`):** Hardened `run.py` `PORT` parsing (`os.getenv("PORT") or ...`) and added automatic `RENDER_EXTERNAL_URL` fallback into `ALLOWED_ORIGINS` if `ALLOWED_ORIGINS` is unset on Render.
- **Test-mode-only payment guard (`backend/config.py`, `backend/payments.py`, `backend/routes/payment_routes.py`, `.env.example`):** Added `PAYMENT_TEST_MODE_ONLY` flag. When `PAYMENT_TEST_MODE_ONLY=true`, live `rzp_live_*` Razorpay keys are rejected at startup while `rzp_test_*` keys or Sandbox Test Mode (`is_sandbox_payment_allowed()`) remain usable cleanly.
- **Verification:** Added `test_render_free_config_and_test_mode_only` to `tests/test_uzhavanconnect.py` and verified `pyflakes`, full test suite (`ALL TESTS PASSED!`), and fresh production subprocess schema/health initialization.







