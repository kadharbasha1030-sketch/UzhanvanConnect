# UZHAVANCONNECT (உழவன் கனெக்ட்)

**"Fresh From Farmers. Naturally Yours."**  
*"Empowering Farmers. Connecting Every Home."* — *"Express When Needed. Shared Delivery When Possible."*

AI-Powered Farmer-to-Consumer Agricultural Marketplace connecting **Customers**, **Farmers**, **Delivery Partners**, and **Marketplace Administrators**.

## Architecture & Stack
- **Backend:** Python 3.12 + FastAPI + Uvicorn (matches `Dockerfile`)
- **Database:** SQLite (`uzhavanconnect.db`, configurable via `UZHAVAN_DB_PATH` / `DB_PATH`) with `BEGIN IMMEDIATE` write-locking, optimistic stock version checks (`version`), stock movement ledger (`stock_movements`), foreign keys, and automatic schema migration. Uploads directory is configurable via `UZHAVAN_UPLOAD_DIR` / `UPLOAD_DIR`.
- **4 User Roles & Dashboards:**
  - **Customer (`consumer`):** Free registration, search/filter marketplace, wishlist, multiple delivery addresses, multi-farmer cart -> single centralized checkout (Parent Order + Farmer Suborders), Express vs Economy Group Delivery + fallback choices, delivery OTP, live post-pickup GPS tracking, cancellations/partial cancellations, disputes with photo uploads, and refunds.
  - **Farmer (`farmer`):** Farm onboarding with ₹50 registration fee (verified server-side / via signed webhook) + Admin approval, bilingual Tamil & English Voice listing + full Manual product CRUD with camera/gallery photo upload (unified inventory), suborder accept/reject/dispatch, 5% commission ledger, encrypted private Bank/UPI payout settings, and dispute responses.
  - **Delivery Partner (`delivery_partner`):** Vehicle & ID verification, Admin approval, online/offline availability, Express & Economy Group job acceptance (capacity-checked), pickup confirmation, permission-gated post-pickup GPS tracking, customer OTP delivery verification, issue reporting, and earnings ledger.
  - **Admin (`admin`):** Verification & status management (Approve/Reject/Suspend/Reactivate) for Farmers & Delivery Partners, delivery partner assignment, centralized payment gateway & 5% commission settlements (Hold/Release/Settle), full/partial cancellation & refund approvals, marketplace settings, demand forecasts, and audit logs.
- **Bilingual Support:** Live **தமிழ் / English** UI switcher (`frontend/static/js/i18n.js`) + Tamil/English voice NLP (`backend/ai/tamil_nlp.py`).
- **Frontend:** Self-hosted modular ES6 SPA (`frontend/index.html`, `frontend/static/js/`, `frontend/static/css/app.css`).

## Quick Start

1. Configure environment (optional `.env` from `.env.example`):
   ```powershell
   copy .env.example .env
   ```
   - Without `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET`, payments run in clearly labelled **Sandbox Gateway Mode**.
   - Without `OPENAI_API_KEY` / `GEMINI_API_KEY`, speech input uses the browser Web Speech API (`ta-IN` / `en-IN`) + local bilingual NLP engine.
2. Run the automated end-to-end verification suite:
   ```powershell
   python tests\test_uzhavanconnect.py
   ```
3. Start the full-stack server:
   ```powershell
   python run.py
   ```
4. Open `http://127.0.0.1:8000` in your browser and use **Quick Demo Login** across all 4 roles (`murugan@farm.uz`, `priya@home.uz`, `ravi@delivery.uz`, `admin@uzhavan.uz`).

## Production & Cloud Run Deployment (SQLite Persistence & Storage Warning)
- **Important SQLite Storage Warning:** Cloud Run's default container disk is ephemeral, AND **Google Cloud Storage FUSE (`type=cloud-storage`) is NOT safe for SQLite writes** (object-store FUSE lacks shared POSIX byte-range locking, WAL `-shm` mmap coherency, and atomic `fsync()` guarantees, which can cause `disk I/O error` or database corruption).
- **Safe SQLite Deployment Options:**
  - **Single-host VM / Docker with local Persistent Disk (`--volume`):** Mount a real POSIX block volume at `/data` and run a single FastAPI worker (`UZHAVAN_DB_PATH=/data/uzhavanconnect.db`, `UZHAVAN_UPLOAD_DIR=/data/uploads`).
  - **Cloud Run with Filestore NFS (`type=nfs`) + `--max-instances=1`:** If deploying on Cloud Run with SQLite, mount a POSIX-compliant Filestore NFS volume at `/data` and enforce `--max-instances=1` (`--min-instances=1` recommended). Do **not** mount Cloud Storage FUSE for SQLite, and do **not** scale SQLite horizontally across multiple instances.
  - **Multi-instance Cloud Run:** Migrate the SQLite persistence layer to **Cloud SQL (PostgreSQL)** and store uploaded images in Cloud Storage before scaling `--max-instances > 1`.
- **SQLite Backup & Recovery:**
  - Create consistent online snapshots (safe while WAL is active) using `backup_database`:
    ```bash
    python -c "from backend.database import backup_database; print(backup_database('/data/backups/uzhavanconnect_backup.db'))"
    ```
  - Restore by stopping the server, removing stale `-wal`/`-shm` sidecar files if restoring a clean snapshot, and copying the snapshot over `$UZHAVAN_DB_PATH`.
- Required production env vars: `UZHAVAN_ENV=production`, `UZHAVAN_SECRET_KEY` (>=32 chars), `UZHAVAN_PAYOUT_KEY` (>=32 chars), `ALLOWED_ORIGINS` (explicit origins, no `*` — auto-populated from `RENDER_EXTERNAL_URL` on Render if omitted), `UZHAVAN_DB_PATH`, `UZHAVAN_UPLOAD_DIR`, plus `RAZORPAY_WEBHOOK_SECRET` if `RAZORPAY_KEY_ID` & `RAZORPAY_KEY_SECRET` are configured.
- **Temporary Render FREE Docker Demo (`render.yaml` / `Dockerfile`):** Render Free instances have ephemeral storage (no Persistent Disk). [Dockerfile](Dockerfile) defaults to `UZHAVAN_DB_PATH=/tmp/uzhavanconnect.db` and `UZHAVAN_UPLOAD_DIR=/tmp/uploads`, initializes the SQLite schema on startup, listens on `0.0.0.0:$PORT`, and [render.yaml](render.yaml) sets `PAYMENT_TEST_MODE_ONLY=true` to block live Razorpay keys (`rzp_live_*`) while allowing `rzp_test_*` or Sandbox Test Mode. Note that `/tmp` data resets on container sleep/redeploy; for durable production storage, mount a POSIX disk at `/data` and override `UZHAVAN_DB_PATH=/data/uzhavanconnect.db` and `UZHAVAN_UPLOAD_DIR=/data/uploads`.
- Install dev/test dependencies separately from runtime dependencies:
  ```bash
  pip install -r requirements.txt
  pip install -r requirements-dev.txt
  ```
