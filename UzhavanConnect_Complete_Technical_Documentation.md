# UzhavanConnect — Complete Technical Stack, Architecture & Working Documentation

> **Audit Basis:** Generated strictly from read-only source code, database schema, dependency manifests, and configuration inspection of `D:\uzhavanconnect` on **2026-12-05**. No code, database records, or runtime configurations were modified during this audit.

## Implementation Status Legend
- **Implemented:** Complete working logic verified end-to-end across frontend, backend APIs, and SQLite persistence.
- **Partially Implemented / Optional External Dependency:** Core workflow works with local simulator/fallback, while live third-party execution requires external credentials (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `RAZORPAY_*`, `TWILIO_*`).
- **Declared / Not Implemented:** Present only as unused package declaration (`gTTS`) or absent feature (native UPI QR image generation, WebSockets, Leaflet/Google Maps tiles).

---

## 1. Complete Technology Stack (Verified Breakdown)

### Summary Table (Section 9)

| No. | Technology | Version | Category | Status | Where Used | Purpose |
|-----|------------|---------|----------|--------|------------|---------|
| 1 | **HTML5** | `HTML5` | Frontend Markup | Implemented | `frontend/index.html` | Provides mount root, Tamil/English font links, PWA manifest, and responsive viewport meta |
| 2 | **CSS3 (Custom Properties + Grid/Flexbox)** | `CSS3` | UI / Styling Framework (Custom) | Implemented | `frontend/static/css/app.css (43,405 B)` | Delivers SaaS light/green agricultural theme, blue/white demo order tracker, animations, >=44px mobile touch targets |
| 3 | **Vanilla JavaScript (ES Modules)** | `ES2022+ (Browser Native)` | Frontend Framework / Language | Implemented (No React/Vue/Angular) | `frontend/static/js/*.js (10 modules)` | Powers SPA hash routing, state management, cart, checkout, voice capture, SVG charts, and live demo views |
| 4 | **Self-Hosted SVG Charts & Route Map** | `SVG 1.1` | UI Visualization | Implemented | `frontend/static/js/charts.js` | Renders bar charts, 7-day demand forecast bars, and farm-to-hub delivery stop route SVG maps |
| 5 | **Google Fonts (Inter & Noto Sans Tamil)** | `Web Fonts CSS2` | Typography / UI Library | Implemented (External CDN) | `frontend/index.html` | Ensures Tamil labels and numerals render legibly across Windows, Android, and iOS |
| 6 | **Web App Manifest & Service Worker (PWA)** | `PWA Standard` | Frontend Offline Shell | Implemented | `frontend/manifest.webmanifest, frontend/sw.js` | Caches app shell assets while bypassing /api/* and /uploads/* so API data stays live |
| 7 | **Python** | `3.12 (Docker) / 3.14 (Local Verified)` | Programming Language (Backend) | Implemented | `backend/**, run.py, tests/**` | Supports rapid backend, ML, NLP, cryptography, and test execution |
| 8 | **FastAPI** | `0.165.0` | Backend Web Framework | Implemented | `backend/main.py, backend/routes/*.py` | Serves all 108 API endpoints, SPA index, static assets, uploads, and health checks |
| 9 | **Starlette** | `1.10.0 (via FastAPI)` | ASGI Toolkit | Implemented | `backend/main.py (Middleware, StaticFiles, FileResponse)` | Serves /static, /uploads, /, /sw.js, /manifest.webmanifest, and custom security headers |
| 10 | **Uvicorn** | `0.54.0` | ASGI Web Server | Implemented | `run.py` | Listens on HOST:PORT (0.0.0.0:8080 in production) and forwards HTTPS proxy headers |
| 11 | **Pydantic** | `2.14.4` | Request/Response Validation | Implemented | `backend/routes/*.py` | Prevents malformed payloads, negative prices/quantities, and invalid category/status strings |
| 12 | **SQLite 3 (WAL Mode + RLock)** | `Python stdlib sqlite3` | Database & DB Management | Implemented | `backend/database.py, backend/schema.sql, uzhavanconnect.db` | Stores 40 tables (36 core marketplace + 4 isolated live_demo_* tables) and 17 indexes |
| 13 | **Custom PBKDF2-SHA256 & HS256 JWT Auth** | `Python stdlib hashlib, hmac, secrets` | Authentication & Authorization | Implemented | `backend/auth.py` | Hashes passwords (120,000 iterations + 16-byte random salt) and signs 24h Bearer JWT tokens |
| 14 | **Cryptography (Fernet v2$ + HMAC OTP)** | `cryptography==51.0.1` | Security & Encryption | Implemented | `backend/security.py` | Encrypts payout account details as v2$ Fernet tokens; migrates legacy v1$ tokens; hashes 6-digit delivery OTPs |
| 15 | **Sliding-Window Rate Limiter** | `Custom In-Memory + SQLite` | Security / Abuse Prevention | Implemented | `backend/rate_limit.py, rate_limits table` | Blocks brute-force login or spam requests with HTTP 429 |
| 16 | **scikit-learn & NumPy** | `scikit-learn==1.9.1, numpy==2.5.5` | AI / Machine Learning | Implemented (Heuristic + Per-Product Model) | `backend/ai/pricing_demand.py` | Forecasts 7-day product demand via GradientBoostingRegressor and calculates price recommendation bands |
| 17 | **OpenCV Headless & Pillow (PIL)** | `opencv-python-headless==5.1.0.95, pillow==12.3.0` | Computer Vision & Image Validation | Implemented | `backend/ai/quality_cv.py, backend/uploads.py` | Scores blemish %, vibrancy, and Laplacian sharpness (Grades A/B/C); verifies JPG/PNG/WEBP magic/pixels up to 5 MB |
| 18 | **Tamil/English Rule-Based NLP + Gemini Hybrid** | `Custom Regex/Glossary + Gemini 2.0 Flash REST` | AI NLP & Translation | Implemented (Local Default; Gemini Optional) | `backend/ai/tamil_nlp.py, backend/routes/demo_routes.py` | Extracts produce, category, kg/unit, ₹ price, date, location from Tamil/Tanglish/English + word-level EN<->TA translation |
| 19 | **Web Speech API (SpeechRecognition / webkitSpeechRecognition)** | `Browser Native API` | Speech-to-Text (STT - Browser) | Implemented (Browser-dependent fallback) | `frontend/static/js/farmerDashboard.js, demoPortal.js` | Streams spoken farmer commands directly into text transcripts with error handling for denied/unsupported mics |
| 20 | **OpenAI Whisper & Gemini Audio APIs** | `whisper-1 / gemini-2.0-flash via httpx` | Speech-to-Text (STT - Server Audio) | Partially Implemented (Requires API Keys; returns 503 if absent) | `backend/ai/tamil_nlp.py (transcribe_uploaded_audio)` | Transcribes webm/mp4/ogg/wav audio uploads in Real Farmer Dashboard; not used in Live Demo |
| 21 | **Microsoft Edge Neural TTS + Web Speech Synthesis** | `edge-tts==7.3.1 + window.speechSynthesis` | Text-to-Speech (TTS) | Implemented | `backend/ai/tamil_nlp.py, api.js, demoPortal.js` | Speaks voice assistant confirmations, support answers, and alerts aloud |
| 22 | **gTTS** | `gTTS==2.5.4 (in requirements.txt)` | TTS Dependency | Declared Only (Not Imported) | `requirements.txt` | Unused in runtime code; superseded by edge-tts + browser speechSynthesis |
| 23 | **Haversine Geo + 2-opt TSP + Economy Grouping Engine** | `Python stdlib math` | Location & Logistics AI | Implemented | `backend/ai/logistics.py, deliveryDashboard.js` | Computes km radius matching, groups orders by farm+area hub, and optimizes multi-stop delivery sequences |
| 24 | **Razorpay REST API & Checkout.js + HMAC Sandbox Gateway** | `httpx REST v1 + checkout.razorpay.com/v1/checkout.js` | Payments & Webhooks | Implemented (Sandbox Default / Razorpay Optional) | `backend/payments.py, payment_routes.py, api.js` | Handles ₹50 farmer onboarding fee, centralized multi-farmer cart checkout, signature/webhook verification, and refunds |
| 25 | **UPI QR Code Generation / Scanning** | `None` | Payment QR Code | Not Implemented (UI/Docs Clarification) | `N/A` | No local QR code library or QR image generator exists in the repo |
| 26 | **Pure-Python OOXML Excel (.xlsx) & CSV Generator** | `Python stdlib zipfile + csv + xml.sax.saxutils` | Excel Export & Reports | Implemented | `backend/reports.py` | Powers Farmer and Admin daily operational, settlement, and item-level Excel/CSV exports |
| 27 | **HTTPX** | `httpx==0.29.0` | HTTP Client (External APIs & TestClient) | Implemented | `backend/payments.py, backend/ai/tamil_nlp.py, tests/test_uzhavanconnect.py` | Performs external payment & AI REST calls and drives automated API integration tests |
| 28 | **python-dotenv & python-multipart** | `python-dotenv==1.2.4, python-multipart==0.0.34` | Config & Multipart Form Parsing | Implemented | `backend/config.py, fastapi UploadFile routes` | Parses .env in dev and multipart/form-data files in FastAPI endpoints |
| 29 | **Missed-Call Tamil IVR Simulator (Twilio Webhook Shape)** | `FastAPI + X-Telephony-Secret Gate` | Telephony / IVR Integration | Partially Implemented (Simulator; Live PSTN requires Twilio creds) | `backend/routes/shared_routes.py` | Simulates missed-call voice extraction and DTMF '1' confirmation to publish listings |
| 30 | **Docker, Render Blueprint & Firebase Hosting Config** | `Dockerfile (python:3.12-slim), render.yaml, firebase.json` | Hosting & Deployment | Implemented Configs | `Dockerfile, render.yaml, firebase.json` | Configures non-persistent /tmp SQLite/uploads for Render Free, health check /api/health, and security headers |
| 31 | **Pytest, Pyflakes & Playwright** | `pytest==9.2.0, pyflakes==4.1.0, playwright==1.65.3` | Testing & QA | Implemented | `tests/test_uzhavanconnect.py, tests/playwright_mobile_verify.py` | Verifies all 4 roles, isolation of live_demo_* tables, mobile touch targets, Tamil rendering, and E2E flows |

### Detailed Technical & Beginner-Friendly Analysis by Category

#### 1. HTML5 (`HTML5`) — *Frontend Markup* [Implemented]
- **Where Used:** `frontend/index.html`
- **Why Selected:** Lightweight semantic entry shell for SPA without bundler overhead
- **What Problem It Solves:** Provides mount root, Tamil/English font links, PWA manifest, and responsive viewport meta
- **How It Works:** Serves #app, #toast-container, #modal-root and loads app.js via type='module'
- **Interacts With:** CSS3, Vanilla ES Modules, PWA Manifest

#### 2. CSS3 (Custom Properties + Grid/Flexbox) (`CSS3`) — *UI / Styling Framework (Custom)* [Implemented]
- **Where Used:** `frontend/static/css/app.css (43,405 B)`
- **Why Selected:** Zero build step, fast load, full responsive control across desktop and 360px mobile
- **What Problem It Solves:** Delivers SaaS light/green agricultural theme, blue/white demo order tracker, animations, >=44px mobile touch targets
- **How It Works:** Uses CSS variables (--green-dark, --border, etc.), media queries (@media max-width: 900px/680px), and keyframe animations
- **Interacts With:** HTML5, Vanilla JS Views

#### 3. Vanilla JavaScript (ES Modules) (`ES2022+ (Browser Native)`) — *Frontend Framework / Language* [Implemented (No React/Vue/Angular)]
- **Where Used:** `frontend/static/js/*.js (10 modules)`
- **Why Selected:** Avoids Node/npm build toolchains while keeping modular lazy-loaded role dashboards
- **What Problem It Solves:** Powers SPA hash routing, state management, cart, checkout, voice capture, SVG charts, and live demo views
- **How It Works:** Dynamic import() loads role-specific dashboards on login or #demo/* navigation; communicates via Fetch API
- **Interacts With:** FastAPI REST APIs, Browser APIs, i18n.js

#### 4. Self-Hosted SVG Charts & Route Map (`SVG 1.1`) — *UI Visualization* [Implemented]
- **Where Used:** `frontend/static/js/charts.js`
- **Why Selected:** Avoids external chart/map JS libraries and API keys
- **What Problem It Solves:** Renders bar charts, 7-day demand forecast bars, and farm-to-hub delivery stop route SVG maps
- **How It Works:** Projects lat/lng stop coordinates into an SVG viewBox grid with polylines and stop markers
- **Interacts With:** backend/ai/logistics.py, pricing_demand.py

#### 5. Google Fonts (Inter & Noto Sans Tamil) (`Web Fonts CSS2`) — *Typography / UI Library* [Implemented (External CDN)]
- **Where Used:** `frontend/index.html`
- **Why Selected:** Crisp bilingual rendering of English and Tamil Unicode script
- **What Problem It Solves:** Ensures Tamil labels and numerals render legibly across Windows, Android, and iOS
- **How It Works:** Loaded via <link> tags from fonts.googleapis.com / fonts.gstatic.com
- **Interacts With:** CSS3 typography

#### 6. Web App Manifest & Service Worker (PWA) (`PWA Standard`) — *Frontend Offline Shell* [Implemented]
- **Where Used:** `frontend/manifest.webmanifest, frontend/sw.js`
- **Why Selected:** Allows mobile home-screen installation and cached static asset loading
- **What Problem It Solves:** Caches app shell assets while bypassing /api/* and /uploads/* so API data stays live
- **How It Works:** sw.js registers in app.js init(); intercepts same-origin GET requests cleanly
- **Interacts With:** FastAPI static routes, Browser Cache Storage

#### 7. Python (`3.12 (Docker) / 3.14 (Local Verified)`) — *Programming Language (Backend)* [Implemented]
- **Where Used:** `backend/**, run.py, tests/**`
- **Why Selected:** Unified language for REST APIs, SQLite transactions, OpenCV, scikit-learn, and Excel XML
- **What Problem It Solves:** Supports rapid backend, ML, NLP, cryptography, and test execution
- **How It Works:** Runs FastAPI via Uvicorn ASGI server
- **Interacts With:** FastAPI, SQLite, scikit-learn, OpenCV, Cryptography

#### 8. FastAPI (`0.165.0`) — *Backend Web Framework* [Implemented]
- **Where Used:** `backend/main.py, backend/routes/*.py`
- **Why Selected:** Typed async/sync REST endpoints with Pydantic validation and dependency injection RBAC
- **What Problem It Solves:** Serves all 108 API endpoints, SPA index, static assets, uploads, and health checks
- **How It Works:** Mounts 8 APIRouter modules, GZip/CORS/security middleware, and lifespan DB startup
- **Interacts With:** Uvicorn, Starlette, Pydantic

#### 9. Starlette (`1.10.0 (via FastAPI)`) — *ASGI Toolkit* [Implemented]
- **Where Used:** `backend/main.py (Middleware, StaticFiles, FileResponse)`
- **Why Selected:** Core HTTP routing, static serving, and middleware layer under FastAPI
- **What Problem It Solves:** Serves /static, /uploads, /, /sw.js, /manifest.webmanifest, and custom security headers
- **How It Works:** Executed by Uvicorn on every HTTP request
- **Interacts With:** FastAPI, Uvicorn

#### 10. Uvicorn (`0.54.0`) — *ASGI Web Server* [Implemented]
- **Where Used:** `run.py`
- **Why Selected:** High-performance ASGI server with reverse-proxy header support for Render/Cloud Run
- **What Problem It Solves:** Listens on HOST:PORT (0.0.0.0:8080 in production) and forwards HTTPS proxy headers
- **How It Works:** Launched by CMD ["python", "run.py"] in Dockerfile
- **Interacts With:** FastAPI, Docker, Render

#### 11. Pydantic (`2.14.4`) — *Request/Response Validation* [Implemented]
- **Where Used:** `backend/routes/*.py`
- **Why Selected:** Strict schema validation for every JSON request body and type coercion
- **What Problem It Solves:** Prevents malformed payloads, negative prices/quantities, and invalid category/status strings
- **How It Works:** Used as BaseModel request schemas on POST/PATCH routes
- **Interacts With:** FastAPI

#### 12. SQLite 3 (WAL Mode + RLock) (`Python stdlib sqlite3`) — *Database & DB Management* [Implemented]
- **Where Used:** `backend/database.py, backend/schema.sql, uzhavanconnect.db`
- **Why Selected:** Zero-ops ACID embedded database suitable for single-instance deployment and portable demos
- **What Problem It Solves:** Stores 40 tables (36 core marketplace + 4 isolated live_demo_* tables) and 17 indexes
- **How It Works:** WAL mode + busy_timeout=30000 + RLock write serialization + atomic stock UPDATE guards + sqlite3.backup()
- **Interacts With:** FastAPI routes, reports.py, rate_limit.py

#### 13. Custom PBKDF2-SHA256 & HS256 JWT Auth (`Python stdlib hashlib, hmac, secrets`) — *Authentication & Authorization* [Implemented]
- **Where Used:** `backend/auth.py`
- **Why Selected:** Self-contained password hashing and stateless Bearer tokens without external JWT/passlib dependencies
- **What Problem It Solves:** Hashes passwords (120,000 iterations + 16-byte random salt) and signs 24h Bearer JWT tokens
- **How It Works:** FastAPI Depends() guards: get_current_user, require_role, require_approved_farmer, require_approved_delivery_partner
- **Interacts With:** users table, consumer/farmer/delivery routes

#### 14. Cryptography (Fernet v2$ + HMAC OTP) (`cryptography==51.0.1`) — *Security & Encryption* [Implemented]
- **Where Used:** `backend/security.py`
- **Why Selected:** Authenticated symmetric encryption at rest for farmer payout bank/UPI secrets
- **What Problem It Solves:** Encrypts payout account details as v2$ Fernet tokens; migrates legacy v1$ tokens; hashes 6-digit delivery OTPs
- **How It Works:** Key derived via SHA-256 from UZHAVAN_PAYOUT_KEY / SECRET_KEY; constant-time hmac.compare_digest
- **Interacts With:** farmer_payout_accounts, parent_orders

#### 15. Sliding-Window Rate Limiter (`Custom In-Memory + SQLite`) — *Security / Abuse Prevention* [Implemented]
- **Where Used:** `backend/rate_limit.py, rate_limits table`
- **Why Selected:** Protects auth, checkout, registration, support, and telephony endpoints without Redis
- **What Problem It Solves:** Blocks brute-force login or spam requests with HTTP 429
- **How It Works:** Tracks hits per IP/user key inside RLock dict + rate_limits SQLite table
- **Interacts With:** auth_routes, consumer_routes, payment_routes, shared_routes

#### 16. scikit-learn & NumPy (`scikit-learn==1.9.1, numpy==2.5.5`) — *AI / Machine Learning* [Implemented (Heuristic + Per-Product Model)]
- **Where Used:** `backend/ai/pricing_demand.py`
- **Why Selected:** Lightweight tabular regression & percentile stats without heavy GPU frameworks
- **What Problem It Solves:** Forecasts 7-day product demand via GradientBoostingRegressor and calculates price recommendation bands
- **How It Works:** Trains on historical orders + seasonal/day-of-week features; returns confidence & explicit forecast disclaimer
- **Interacts With:** admin_routes, shared_routes, charts.js

#### 17. OpenCV Headless & Pillow (PIL) (`opencv-python-headless==5.1.0.95, pillow==12.3.0`) — *Computer Vision & Image Validation* [Implemented]
- **Where Used:** `backend/ai/quality_cv.py, backend/uploads.py`
- **Why Selected:** Server-side visual produce inspection and strict upload security validation
- **What Problem It Solves:** Scores blemish %, vibrancy, and Laplacian sharpness (Grades A/B/C); verifies JPG/PNG/WEBP magic/pixels up to 5 MB
- **How It Works:** Pillow decodes/verifies uploads (rejecting SVG/HTML); OpenCV converts BGR->HSV/Gray for metrics
- **Interacts With:** farmer_routes, demo_routes

#### 18. Tamil/English Rule-Based NLP + Gemini Hybrid (`Custom Regex/Glossary + Gemini 2.0 Flash REST`) — *AI NLP & Translation* [Implemented (Local Default; Gemini Optional)]
- **Where Used:** `backend/ai/tamil_nlp.py, backend/routes/demo_routes.py`
- **Why Selected:** Works reliably offline without API keys while upgrading parsing cleanly if GEMINI_API_KEY is set
- **What Problem It Solves:** Extracts produce, category, kg/unit, ₹ price, date, location from Tamil/Tanglish/English + word-level EN<->TA translation
- **How It Works:** Local regex/synonym parser runs by default; Gemini REST call via httpx if GEMINI_API_KEY configured
- **Interacts With:** farmerDashboard.js, demoPortal.js

#### 19. Web Speech API (SpeechRecognition / webkitSpeechRecognition) (`Browser Native API`) — *Speech-to-Text (STT - Browser)* [Implemented (Browser-dependent fallback)]
- **Where Used:** `frontend/static/js/farmerDashboard.js, demoPortal.js`
- **Why Selected:** Zero-cost live voice capture in Tamil (ta-IN) and English (en-IN) without storing raw audio
- **What Problem It Solves:** Streams spoken farmer commands directly into text transcripts with error handling for denied/unsupported mics
- **How It Works:** Feature-detected constructor; strict recognition.lang = 'ta-IN' | 'en-IN'; manual text fallback always available
- **Interacts With:** tamil_nlp.py, demo_routes.py

#### 20. OpenAI Whisper & Gemini Audio APIs (`whisper-1 / gemini-2.0-flash via httpx`) — *Speech-to-Text (STT - Server Audio)* [Partially Implemented (Requires API Keys; returns 503 if absent)]
- **Where Used:** `backend/ai/tamil_nlp.py (transcribe_uploaded_audio)`
- **Why Selected:** Optional high-accuracy audio file transcription when MediaRecorder fallback records audio in Real Farmer Dashboard
- **What Problem It Solves:** Transcribes webm/mp4/ogg/wav audio uploads in Real Farmer Dashboard; not used in Live Demo
- **How It Works:** Called via httpx.post if OPENAI_API_KEY or GEMINI_API_KEY set; fails honestly with HTTP 503 without keys
- **Interacts With:** farmerDashboard.js, farmer_routes.py

#### 21. Microsoft Edge Neural TTS + Web Speech Synthesis (`edge-tts==7.3.1 + window.speechSynthesis`) — *Text-to-Speech (TTS)* [Implemented]
- **Where Used:** `backend/ai/tamil_nlp.py, api.js, demoPortal.js`
- **Why Selected:** Natural Tamil (ta-IN-PallaviNeural) & English (en-IN-NeerjaNeural) voices with offline browser fallback
- **What Problem It Solves:** Speaks voice assistant confirmations, support answers, and alerts aloud
- **How It Works:** Server caches MP3s in frontend/static/audio/ when edge-tts succeeds; falls back to browser speechSynthesis automatically
- **Interacts With:** farmerDashboard.js, demoPortal.js, api.js

#### 22. gTTS (`gTTS==2.5.4 (in requirements.txt)`) — *TTS Dependency* [Declared Only (Not Imported)]
- **Where Used:** `requirements.txt`
- **Why Selected:** Listed in dependencies from earlier prototyping
- **What Problem It Solves:** Unused in runtime code; superseded by edge-tts + browser speechSynthesis
- **How It Works:** Present in requirements.txt only; no Python import exists
- **Interacts With:** None

#### 23. Haversine Geo + 2-opt TSP + Economy Grouping Engine (`Python stdlib math`) — *Location & Logistics AI* [Implemented]
- **Where Used:** `backend/ai/logistics.py, deliveryDashboard.js`
- **Why Selected:** Provides distance sorting, 2-hour group delivery discounts, and route optimization without Google Maps fees
- **What Problem It Solves:** Computes km radius matching, groups orders by farm+area hub, and optimizes multi-stop delivery sequences
- **How It Works:** Uses browser navigator.geolocation (optional) + farm coordinates + 2-opt swap TSP + weighted clustering
- **Interacts With:** consumer_routes, farmer_routes, delivery_routes, charts.js

#### 24. Razorpay REST API & Checkout.js + HMAC Sandbox Gateway (`httpx REST v1 + checkout.razorpay.com/v1/checkout.js`) — *Payments & Webhooks* [Implemented (Sandbox Default / Razorpay Optional)]
- **Where Used:** `backend/payments.py, payment_routes.py, api.js`
- **Why Selected:** Supports live Razorpay verification when keys are configured while enabling safe test mode & Render free demos
- **What Problem It Solves:** Handles ₹50 farmer onboarding fee, centralized multi-farmer cart checkout, signature/webhook verification, and refunds
- **How It Works:** PAYMENT_TEST_MODE_ONLY=true forces sandbox mode unless test key configured; Live Demo bypasses payments completely
- **Interacts With:** orders, parent_orders, payment_transactions, farmer_settlements

#### 25. UPI QR Code Generation / Scanning (`None`) — *Payment QR Code* [Not Implemented (UI/Docs Clarification)]
- **Where Used:** `N/A`
- **Why Selected:** Sandbox UPI uses server-signed sandbox transaction tokens; Razorpay handles UPI UI externally inside Checkout modal
- **What Problem It Solves:** No local QR code library or QR image generator exists in the repo
- **How It Works:** Verified absent across backend and frontend
- **Interacts With:** N/A

#### 26. Pure-Python OOXML Excel (.xlsx) & CSV Generator (`Python stdlib zipfile + csv + xml.sax.saxutils`) — *Excel Export & Reports* [Implemented]
- **Where Used:** `backend/reports.py`
- **Why Selected:** Generates real multi-sheet .xlsx workbooks in memory with zero external Excel packages (no openpyxl)
- **What Problem It Solves:** Powers Farmer and Admin daily operational, settlement, and item-level Excel/CSV exports
- **How It Works:** Builds ZIP archive containing [Content_Types].xml, workbook.xml, styles.xml, and worksheet XMLs
- **Interacts With:** admin_routes, farmer_routes

#### 27. HTTPX (`httpx==0.29.0`) — *HTTP Client (External APIs & TestClient)* [Implemented]
- **Where Used:** `backend/payments.py, backend/ai/tamil_nlp.py, tests/test_uzhavanconnect.py`
- **Why Selected:** Modern sync HTTP client used for Razorpay, OpenAI, Gemini, and FastAPI TestClient
- **What Problem It Solves:** Performs external payment & AI REST calls and drives automated API integration tests
- **How It Works:** Called with explicit timeouts (6s–30s)
- **Interacts With:** FastAPI TestClient, External APIs

#### 28. python-dotenv & python-multipart (`python-dotenv==1.2.4, python-multipart==0.0.34`) — *Config & Multipart Form Parsing* [Implemented]
- **Where Used:** `backend/config.py, fastapi UploadFile routes`
- **Why Selected:** Loads .env variables locally and enables image/audio multipart file uploads
- **What Problem It Solves:** Parses .env in dev and multipart/form-data files in FastAPI endpoints
- **How It Works:** Loaded at config.py import time and inside UploadFile route handlers
- **Interacts With:** config.py, uploads.py

#### 29. Missed-Call Tamil IVR Simulator (Twilio Webhook Shape) (`FastAPI + X-Telephony-Secret Gate`) — *Telephony / IVR Integration* [Partially Implemented (Simulator; Live PSTN requires Twilio creds)]
- **Where Used:** `backend/routes/shared_routes.py`
- **Why Selected:** Demonstrates voice-first listing for feature-phone farmers without needing paid PSTN trunks locally
- **What Problem It Solves:** Simulates missed-call voice extraction and DTMF '1' confirmation to publish listings
- **How It Works:** Uses TELEPHONY_SECRET header gate or dev demo mode; TWILIO_* keys are config placeholders only
- **Interacts With:** tamil_nlp.py, product_listings

#### 30. Docker, Render Blueprint & Firebase Hosting Config (`Dockerfile (python:3.12-slim), render.yaml, firebase.json`) — *Hosting & Deployment* [Implemented Configs]
- **Where Used:** `Dockerfile, render.yaml, firebase.json`
- **Why Selected:** Enables containerized deployment on Render Free Tier or Cloud Run + optional Firebase static CDN
- **What Problem It Solves:** Configures non-persistent /tmp SQLite/uploads for Render Free, health check /api/health, and security headers
- **How It Works:** Dockerfile runs CMD python run.py; render.yaml injects env vars & PAYMENT_TEST_MODE_ONLY=true
- **Interacts With:** Uvicorn, FastAPI

#### 31. Pytest, Pyflakes & Playwright (`pytest==9.2.0, pyflakes==4.1.0, playwright==1.65.3`) — *Testing & QA* [Implemented]
- **Where Used:** `tests/test_uzhavanconnect.py, tests/playwright_mobile_verify.py`
- **Why Selected:** End-to-end backend API, security, payment, mobile layout (360/390/430px), and static Python linting
- **What Problem It Solves:** Verifies all 4 roles, isolation of live_demo_* tables, mobile touch targets, Tamil rendering, and E2E flows
- **How It Works:** Runs FastAPI TestClient and headless Chrome/Edge browser automation
- **Interacts With:** All backend & frontend modules

> **Explicit Corrections Against Common Assumptions:**
> 1. **No React / Tailwind / Bootstrap:** Frontend is 100% zero-build vanilla HTML5, CSS3, and native ES Modules (`<script type="module">`).
> 2. **No QR Code Generator:** There is no QR image generator library (`qrcode`, `segno`) anywhere in the project. Sandbox UPI payments use HMAC-signed sandbox gateway tokens (`/api/payments/sandbox/sign-test-payment`), live payments use Razorpay Checkout modal, and the Live Demo skips payment collection altogether.
> 3. **No WebSockets or SSE:** Real-time style updates across tabs/roles happen via standard REST HTTP calls and UI re-renders (`renderDemoPortal`, `renderApp`), not WebSockets (`ws://`) or `EventSource`.
> 4. **No Google Maps or Leaflet SDK:** Location matching and delivery route maps use browser `navigator.geolocation`, farm latitude/longitude records, server-side Haversine + 2-opt TSP optimization (`backend/ai/logistics.py`), and a self-hosted SVG coordinate map (`renderRouteMapSvg` in `frontend/static/js/charts.js`).
> 5. **No `openpyxl` or `pandas`:** Multi-sheet Excel `.xlsx` reports are constructed in pure Python using `zipfile` + OOXML XML (`backend/reports.py`).
> 6. **`gTTS` Declared Only:** Listed in `requirements.txt` (`gTTS==2.5.4`), but not imported anywhere; TTS actually uses **`edge-tts==7.3.1`** (`backend/ai/tamil_nlp.py`) and browser **`window.speechSynthesis`**.

---

## 2. Feature-Wise Internal Working Explanation

### Farmer Registration & Login
1. **User Action:** User fills Create Account (`#signup`) choosing Farmer role (farm name, village, district, crops, min order kg, optional UPI payout) or logs in via Sign In (`#signin`).
2. **Frontend Handler:** `frontend/static/js/app.js (`renderSignUpPage`, `bindSignUpEvents`, `renderSignInPage`, `bindSignInEvents`)`
3. **API Endpoint(s):** `POST /api/auth/register, POST /api/auth/login`
4. **Backend Processing:** Validates uniqueness of email/phone, checks login rate limit (`enforce_rate_limit`), hashes password with PBKDF2-SHA256 (120k iterations), assigns JWT (`role='farmer'`), encrypts optional payout UPI with Fernet `v2$`.
5. **Database Interaction:** Inserts into `users`, `farmer_profiles` (starts `is_verified=0`, `approval_status='pending'`, `registration_fee_paid=0`), optionally `farmer_payout_accounts`.
6. **API Response:** `{access_token, token_type, user}` or HTTP 400/401/409/429.
7. **Resulting UI:** User enters Farmer Dashboard showing onboarding status banner prompting ₹50 registration payment & Admin verification before listing active produce.

### Customer Registration & Login
1. **User Action:** User registers as Consumer (`#signup`) with locality, street address, monthly budget, or signs in.
2. **Frontend Handler:** `frontend/static/js/app.js`
3. **API Endpoint(s):** `POST /api/auth/register, POST /api/auth/login`
4. **Backend Processing:** Validates input, applies rate limiting, hashes password, creates Bearer JWT (`role='consumer'`). Consumers are active immediately.
5. **Database Interaction:** Inserts into `users`, `consumer_profiles`.
6. **API Response:** `{access_token, user}`.
7. **Resulting UI:** Customer opens Shop marketplace (`consumerDashboard.js`) immediately.

### Delivery Person Registration & Login
1. **User Action:** User registers as Delivery Partner (`#signup`) with vehicle type, registration number, max capacity kg, service area, and address.
2. **Frontend Handler:** `frontend/static/js/app.js`
3. **API Endpoint(s):** `POST /api/auth/register, POST /api/auth/login`
4. **Backend Processing:** Applies validation & PBKDF2 hashing, creates JWT (`role='delivery_partner'`). Account starts with `approval_status='pending'`.
5. **Database Interaction:** Inserts into `users`, `delivery_partner_profiles`.
6. **API Response:** `{access_token, user}`.
7. **Resulting UI:** Delivery dashboard opens but `require_approved_delivery_partner` blocks accepting assignments (HTTP 403) until Admin approves.

### Admin Dashboard
1. **User Action:** Admin signs in using configured Admin account (`ADMIN_EMAIL`/`ADMIN_PASSWORD` in production; seeded admin in dev only).
2. **Frontend Handler:** `frontend/static/js/adminDashboard.js`
3. **API Endpoint(s):** `GET /api/admin/overview, /users, /deliveries, /finance, /tickets, /settings, /reports/daily`
4. **Backend Processing:** `require_role('admin')` verifies JWT & admin role. Computes KPIs, `GradientBoostingRegressor` 7-day demand predictions, settlement holds/releases, verifications, cancellation/refund approvals, and system settings.
5. **Database Interaction:** Queries & updates `farmer_profiles`, `delivery_partner_profiles`, `orders`, `parent_orders`, `farmer_settlements`, `delivery_assignments`, `audit_logs`, `marketplace_settings`.
6. **API Response:** KPIs, demand forecasts, user tables, finance ledgers, reports, audit logs.
7. **Resulting UI:** 7-tab control panel (`analytics`, `users`, `deliveries`, `finance`, `tickets`, `reports`, `settings`).

### Farmer Product Management (Real Marketplace)
1. **User Action:** Verified farmer submits manual listing form or Voice-confirmed draft, updates stock/price, uploads photo, or executes surplus discount/donate actions.
2. **Frontend Handler:** `frontend/static/js/farmerDashboard.js`
3. **API Endpoint(s):** `POST /api/farmer/listings, PATCH /api/farmer/listings/{id}, DELETE /api/farmer/listings/{id}, POST /api/farmer/listings/{id}/photo, POST /api/farmer/listings/{id}/surplus-action`
4. **Backend Processing:** `require_approved_farmer` enforces Admin approval + ₹50 fee paid. Saves validated JPG/PNG/WEBP via Pillow (`save_validated_image`), logs stock movements.
5. **Database Interaction:** Writes to `product_listings`, `stock_inventory`, `stock_movements`, `audit_logs`.
6. **API Response:** Updated listing & inventory records.
7. **Resulting UI:** Produce card appears with live stock bar, peer price comparison, and quality grade controls.

### Farmer Demo – Add Produce & Multilingual Voice Assistant
1. **User Action:** In `#demo/farmer` (no login required), demo farmer adds produce manually or clicks Start Speaking / language (`ta-IN`/`en-IN`) / sample fallback, reviews editable preview, and clicks Confirm & Add Product.
2. **Frontend Handler:** `frontend/static/js/demoPortal.js`
3. **API Endpoint(s):** `POST /api/live-demo/voice/parse, POST /api/live-demo/upload-image, POST /api/live-demo/products`
4. **Backend Processing:** Stateless parser uses `parse_farmer_voice()` + fallback entity/category/description extraction without storing audio. Confirm writes solely to isolated `live_demo_products` & notifications.
5. **Database Interaction:** Inserts into `live_demo_products` and `live_demo_notifications` only.
6. **API Response:** Updated shared demo state (`products`, `orders`, `notifications`).
7. **Resulting UI:** Spoken confirmation (where TTS supported), toast alert, and immediate availability in Customer Demo.

### Product Listing, Customer Browsing, Search & Filtering
1. **User Action:** Guests view preview cards; signed-in consumers filter by search query, category, locality, max price, farmer, or Haversine distance radius (`max_distance_km`); demo visitors filter `#demo/customer`.
2. **Frontend Handler:** `app.js, consumerDashboard.js, demoPortal.js`
3. **API Endpoint(s):** `GET /api/marketplace-preview, GET /api/consumer/marketplace, GET /api/live-demo/state`
4. **Backend Processing:** Joins active listings with verified farmers and positive stock; applies query filters and Haversine distance computation.
5. **Database Interaction:** Reads `product_listings`, `products`, `farmer_profiles`, `stock_inventory`, `wishlist_items` (or `live_demo_products`).
6. **API Response:** Filtered listings JSON with price comparison & stock status.
7. **Resulting UI:** Responsive produce cards with Add to Cart, Favorite/Wishlist, Farmer Profile & Produce Detail modals.

### Shopping Cart
1. **User Action:** Real Customer adds items across multiple verified farmers in JS memory state (`consumerDashboard.js`); Customer Demo adds items in `sessionStorage` (`demoPortal.js`).
2. **Frontend Handler:** `consumerDashboard.js, demoPortal.js`
3. **API Endpoint(s):** `Real Checkout Quote: POST /api/consumer/checkout/quote`
4. **Backend Processing:** Client groups multi-farmer items & requests live delivery quotes (`express`, `economy_group`, `farm_pickup`). Demo cart syncs against live `live_demo_products` stock.
5. **Database Interaction:** Real quote reads `product_listings`, `stock_inventory`, `group_orders`.
6. **API Response:** Itemized subtotals, delivery fees per mode, group hub eligibility.
7. **Resulting UI:** Live cart total, `+`/`−` quantity steppers, delivery mode selector.

### Order Placement & Centralized Checkout
1. **User Action:** Consumer selects delivery address/mode and clicks Checkout; Customer Demo enters fictional demo address and clicks Place Demo Order (zero real payment).
2. **Frontend Handler:** `consumerDashboard.js, demoPortal.js`
3. **API Endpoint(s):** `POST /api/consumer/orders -> /api/payments/orders/verify; Demo: POST /api/live-demo/orders`
4. **Backend Processing:** Real order enforces idempotency key + atomic stock reservation (`UPDATE stock_inventory SET available_qty_kg = available_qty_kg - ? WHERE available_qty_kg >= ?`), splits into farmer suborders (`orders`), creates centralized `parent_orders` & `payment_transactions`. Demo skips payments completely.
5. **Database Interaction:** Inserts `parent_orders`, `orders`, `order_items`, `stock_reservations`, `payment_transactions`, `group_orders` (or `live_demo_orders` & `live_demo_order_items`).
6. **API Response:** Gateway order details + Parent/Suborder codes (or `DEMO-ORD-XXXXXX`).
7. **Resulting UI:** Razorpay modal or Sandbox confirmation -> delivery OTP shown to real customer; Demo shows confirmation banner & live blue tracker card.

### Order Management & Cancellation/Refunds
1. **User Action:** Farmers accept/reject/pack/dispatch orders; consumers request full or partial cancellation or submit photo-backed disputes; Admins decide partial refunds.
2. **Frontend Handler:** `farmerDashboard.js, consumerDashboard.js, adminDashboard.js, demoPortal.js`
3. **API Endpoint(s):** `POST /api/farmer/orders/{id}/accept|reject|status, POST /api/consumer/orders/{id}/cancel-request, POST /api/admin/cancellations/{id}/decide, PATCH /api/live-demo/orders/{id}/farmer-status`
4. **Backend Processing:** Validates ownership and state transitions, atomically restores stock on reject/cancel, recalculates 5% commission and `farmer_settlements`.
5. **Database Interaction:** Updates `orders`, `stock_inventory`, `farmer_settlements`, `cancellation_requests`, `refunds` (or `live_demo_orders` & `live_demo_products`).
6. **API Response:** Updated order status and financial recalculation.
7. **Resulting UI:** Live status badge updates, notifications, and restored inventory counts.

### Delivery Assignment & Live Tracking
1. **User Action:** When order is packed/ready, Delivery Partner views available jobs, accepts assignment, confirms pickup, shares browser GPS, and enters Customer 6-digit OTP to mark Delivered. In Live Demo (`#demo/delivery`), rider steps through `Assigned -> Picked Up -> Out for Delivery -> Delivered`.
2. **Frontend Handler:** `deliveryDashboard.js, adminDashboard.js, consumerDashboard.js, demoPortal.js`
3. **API Endpoint(s):** `GET /api/delivery/dashboard, POST /api/delivery/assignments/{id}/accept|confirm-pickup|location|verify-otp, POST /api/admin/deliveries/{id}/assign, PATCH /api/live-demo/orders/{id}/delivery-status`
4. **Backend Processing:** Enforces approved delivery partner role, verifies 6-digit HMAC delivery OTP (`verify_otp`), marks parent/suborders `delivered`, releases settlement eligibility, creates `delivery_partner_earnings`.
5. **Database Interaction:** Updates `delivery_assignments`, `deliveries`, `orders`, `parent_orders`, `farmer_settlements`, `delivery_partner_earnings` (or `live_demo_orders`).
6. **API Response:** Assignment state, OTP verification status, earnings.
7. **Resulting UI:** Customer Demo renders the Premium Blue & White 7-stage progress tracker with timestamps, item chips, rider info, and live feed.

### Payment & QR Code System
1. **User Action:** Real Farmers pay ₹50 onboarding fee; Real Consumers pay via Razorpay Checkout (when keys configured) or Sandbox Test Mode (`upi_sandbox`/`card_sandbox`/`netbanking_sandbox`).
2. **Frontend Handler:** `payments.py, payment_routes.py, api.js`
3. **API Endpoint(s):** `GET /api/payments/gateway-status, POST /api/payments/farmer-registration/initiate|verify, POST /api/payments/orders/verify, POST /api/payments/sandbox/sign-test-payment, POST /api/payments/webhook`
4. **Backend Processing:** Validates HMAC-SHA256 signatures (Razorpay `key_secret` / `webhook_secret` or Sandbox `sandbox_{SECRET_KEY}`), prevents double capture via `idempotency_key`.
5. **Database Interaction:** Updates `payment_transactions`, `payments`, `parent_orders`, `farmer_profiles`, `audit_logs`.
6. **API Response:** Verified capture confirmation.
7. **Resulting UI:** **Note on QR Code:** No QR code generation/scanning is implemented; sandbox UPI simulates card/UPI reference capture via HMAC-signed test payloads.

### AI Features (Pricing, Demand, CV Quality, Grounded Support)
1. **User Action:** Farmers click Price Guide, Demand Forecast, or upload photo to Quality Check; any logged-in user asks AI Support modal (`supportWidget.js`).
2. **Frontend Handler:** `farmerDashboard.js, adminDashboard.js, supportWidget.js`
3. **API Endpoint(s):** `GET /api/price-recommend/{slug}, GET /api/farmer/dashboard, POST /api/farmer/quality-inspect, POST /api/support/ask`
4. **Backend Processing:** Pricing uses NumPy percentile/median over `price_history`; Demand trains per-product scikit-learn `GradientBoostingRegressor`; Quality CV analyzes HSV blemishes & Laplacian sharpness via OpenCV; Support Agent queries real SQLite records only.
5. **Database Interaction:** Reads `price_history`, `orders`, `order_items`, `product_listings`, `farmer_settlements`, `delivery_assignments`.
6. **API Response:** JSON scores, predictions, disclaimers, bilingual answers.
7. **Resulting UI:** Progress bars, visual Grade A/B/C badge with clear non-certification disclaimer, grounded bilingual support chat.

### Notifications, Daily Reports & Excel Exports
1. **User Action:** Bell icon opens role notifications; Farmers & Admins load daily summary reports and download CSV or Excel `.xlsx` files.
2. **Frontend Handler:** `app.js, farmerDashboard.js, adminDashboard.js, demoPortal.js`
3. **API Endpoint(s):** `GET /api/notifications, POST /api/notifications/{id}/read, GET /api/admin|farmer/reports/daily, GET /api/admin|farmer/reports/daily/export?format=xlsx|csv`
4. **Backend Processing:** Aggregates daily order/commission/settlement metrics cleanly via SQLite and streams `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` bytes built by `build_xlsx_bytes()`.
5. **Database Interaction:** Reads `notifications`, `orders`, `order_items`, `farmer_settlements`.
6. **API Response:** JSON metrics, CSV, or multi-sheet OOXML `.xlsx` binary attachment.
7. **Resulting UI:** Interactive daily metrics table and instant downloadable `.xlsx` spreadsheet.

### User Profile & Language Management
1. **User Action:** Logged-in user opens Profile modal to edit full name, language (`ta`/`en`), farm bio, consumer locality/budget, or delivery address.
2. **Frontend Handler:** `app.js (`openProfileModal`)`
3. **API Endpoint(s):** `GET /api/auth/me, PATCH /api/auth/profile, POST /api/auth/language, POST /api/auth/consent`
4. **Backend Processing:** Validates ownership (`get_current_user`), updates `users` + role profile table, logs audit trail.
5. **Database Interaction:** Updates `users`, `farmer_profiles` / `consumer_profiles` / `delivery_partner_profiles`.
6. **API Response:** Updated `user` object.
7. **Resulting UI:** Toast confirmation and instant bilingual re-render across UI (`i18n.js`).

---

## 3. System Architecture & Data Flow

UzhavanConnect uses a **modular monolith architecture** served from a single FastAPI ASGI process (`run.py` → Uvicorn), with an optional static CDN rewrite path in `firebase.json` for Cloud Run + Firebase Hosting:
- **Browser Client (`frontend/`):** Vanilla ES Module SPA (`index.html`, `app.css`, 10 JS modules, `sw.js` PWA shell). Holds JWT in `localStorage`, demo cart in `sessionStorage`, accesses Web Speech API (`SpeechRecognition`, `speechSynthesis`) and `navigator.geolocation`.
- **API & Static Server (`backend/main.py`):** Starlette middleware adds `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy: microphone=(self), geolocation=(self)`, cache headers, GZip compression (`minimum_size >= 500`), and explicit CORS origin allowlisting.
- **Domain & AI Layer (`backend/routes/`, `backend/payments.py`, `backend/ai/`, `backend/reports.py`):** 8 route modules handle Auth, Farmer, Consumer, Delivery, Payments, Admin, Shared/Telephony, and Isolated Live Demo. Local AI engines (`tamil_nlp`, `pricing_demand`, `logistics`, `quality_cv`, `support_agent`) run in-process, calling external HTTP APIs (Razorpay, OpenAI Whisper, Gemini 2.0 Flash, Edge TTS) only when configured/needed.
- **Persistence & File Storage (`backend/database.py`, `backend/uploads.py`):** SQLite 3 (WAL mode + `RLock` write mutex) stores both the 36 production marketplace tables and 4 isolated `live_demo_*` tables; validated JPG/PNG/WEBP uploads reside on disk under `UZHAVAN_UPLOAD_DIR` (`/tmp/uploads` on Render Free, `/data/uploads` if mounted volume, local `uploads/` in dev).

```mermaid
flowchart TB
    U["User Browser (Desktop / Mobile PWA)"] -->|HTTPS / Static Assets| FE["Vanilla ES-Module SPA (app.js, demoPortal.js, 4 Role Dashboards)"]
    U -->|Mic / Speakers / GPS| BAPI["Browser APIs: SpeechRecognition, speechSynthesis, Geolocation"]
    BAPI <--> FE
    FE -->|REST JSON + Bearer JWT| ASGI["FastAPI + Starlette + Uvicorn (Security Headers, GZip, CORS)"]
    ASGI --> AUTH["Auth & RBAC (auth.py, rate_limit.py, security.py)"]
    ASGI --> ROUTES["8 API Routers (auth, farmer, consumer, delivery, payment, admin, shared, demo)"]
    ROUTES --> PAY["Payments & Settlements Engine (payments.py)"]
    ROUTES --> AI["AI Engines: tamil_nlp, pricing_demand (sklearn), logistics (Haversine/2-opt), quality_cv (OpenCV), support_agent"]
    ROUTES --> REP["OOXML Excel & CSV Reports (reports.py)"]
    AUTH --> DB[("SQLite 3 Database (WAL + RLock): 36 Core Tables + 4 live_demo_* Tables")]
    ROUTES --> DB
    PAY --> DB
    ROUTES -->|Pillow Verified Uploads / Audio Cache| FS[("Local / Container Filesystem: UPLOAD_DIR & static/audio")]
    PAY -.->|Optional HTTPS| RZP["Razorpay Orders / Verify / Webhooks"]
    AI -.->|Optional HTTPS| EXT_AI["OpenAI Whisper & Google Gemini 2.0 Flash"]
    AI -.->|Optional Neural Audio| TTS["Microsoft Edge TTS (edge-tts)"]
```

---

## 4. Complete Database Documentation (`SQLite 3` via `backend/schema.sql`)

- **Database Engine:** SQLite 3 (`PRAGMA foreign_keys = ON`, `journal_mode = WAL`, `busy_timeout = 30000`, `synchronous = NORMAL`).
- **Concurrency & Transactions:** Writes serialize safely through `_WRITE_LOCK = threading.RLock()` in `backend/database.py` inside atomic `BEGIN IMMEDIATE` transactions (`with transaction() as conn:`). Stock deductions verify `available_qty_kg >= requested` inside SQL updates to prevent overselling.
- **Total Verified Tables:** **40** tables (**36** core production tables + **4** isolated `live_demo_*` showcase tables).
- **Total Verified Indexes:** **17** explicit `CREATE INDEX` indexes (in addition to automatic `PRIMARY KEY` / `UNIQUE` B-tree indexes).

### Entity-Relationship Diagram (Core Marketplace + Isolated Live Demo)

```mermaid
erDiagram
    users ||--o| farmer_profiles : has_profile
    users ||--o| consumer_profiles : has_profile
    users ||--o| delivery_partner_profiles : has_profile
    users ||--o{ notifications : receives
    users ||--o{ support_tickets : files
    farmer_profiles ||--o{ product_listings : publishes
    products ||--o{ product_listings : categorizes
    product_listings ||--|| stock_inventory : tracks
    product_listings ||--o{ stock_movements : logs
    farmer_profiles ||--o{ farmer_payout_accounts : owns
    consumer_profiles ||--o{ parent_orders : places
    parent_orders ||--o{ orders : splits_into
    farmer_profiles ||--o{ orders : fulfills
    orders ||--o{ order_items : contains
    product_listings ||--o{ order_items : ordered_from
    parent_orders ||--o{ payment_transactions : paid_via
    orders ||--o{ farmer_settlements : settles
    delivery_partner_profiles ||--o{ delivery_assignments : accepts
    parent_orders ||--o{ delivery_assignments : routes
    group_orders ||--o{ orders : bundles
    live_demo_orders ||--o{ live_demo_order_items : demo_contains
    live_demo_products ||--o{ live_demo_order_items : demo_ordered_from
```

### Full Table-by-Table Schema & Live Row Counts

#### `users` (Live DB Rows: 10)
- **Foreign Keys:** None

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `email` | `TEXT` | NOT NULL | - |  |
| `phone` | `TEXT` | NOT NULL | - |  |
| `password_hash` | `TEXT` | NOT NULL | - |  |
| `role` | `TEXT` | NOT NULL | - |  |
| `full_name` | `TEXT` | NOT NULL | - |  |
| `preferred_language` | `TEXT` | NOT NULL | `'ta'` |  |
| `is_active` | `INTEGER` | NOT NULL | `1` |  |
| `mic_consent` | `INTEGER` | NOT NULL | `0` |  |
| `location_consent` | `INTEGER` | NOT NULL | `0` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `farmer_profiles` (Live DB Rows: 3)
- **Foreign Keys:** `user_id` -> `users(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `user_id` | `TEXT` | NOT NULL | - |  |
| `farm_name` | `TEXT` | NOT NULL | - |  |
| `village` | `TEXT` | NOT NULL | - |  |
| `district` | `TEXT` | NOT NULL | - |  |
| `street_area` | `TEXT` | NOT NULL | - |  |
| `latitude` | `REAL` | NOT NULL | - |  |
| `longitude` | `REAL` | NOT NULL | - |  |
| `bio_ta` | `TEXT` | NOT NULL | `''` |  |
| `bio_en` | `TEXT` | NOT NULL | `''` |  |
| `is_verified` | `INTEGER` | NOT NULL | `0` |  |
| `approval_status` | `TEXT` | NOT NULL | `'pending'` |  |
| `rejection_reason` | `TEXT` | NOT NULL | `''` |  |
| `verification_notes` | `TEXT` | NOT NULL | `''` |  |
| `supporting_doc_ref` | `TEXT` | NOT NULL | `''` |  |
| `supporting_doc_url` | `TEXT` | NOT NULL | `''` |  |
| `registration_fee_paid` | `INTEGER` | NOT NULL | `0` |  |
| `registration_fee_status` | `TEXT` | NOT NULL | `'unpaid'` |  |
| `registration_fee_txn_id` | `TEXT` | NOT NULL | `''` |  |
| `avg_rating` | `REAL` | NOT NULL | `4.8` |  |
| `total_reviews` | `INTEGER` | NOT NULL | `0` |  |
| `min_order_kg` | `REAL` | NOT NULL | `0.25` |  |
| `delivery_radius_km` | `REAL` | NOT NULL | `25.0` |  |
| `missed_call_code` | `TEXT` | NOT NULL | `'UZH-101'` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `consumer_profiles` (Live DB Rows: 4)
- **Foreign Keys:** `user_id` -> `users(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `user_id` | `TEXT` | NOT NULL | - |  |
| `street_area` | `TEXT` | NOT NULL | - |  |
| `locality` | `TEXT` | NOT NULL | - |  |
| `city` | `TEXT` | NOT NULL | `'Chennai'` |  |
| `latitude` | `REAL` | NOT NULL | - |  |
| `longitude` | `REAL` | NOT NULL | - |  |
| `dietary_preferences` | `TEXT` | NOT NULL | `'vegetables,fruits,greens'` |  |
| `monthly_budget_inr` | `REAL` | NOT NULL | `4000.0` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `delivery_partner_profiles` (Live DB Rows: 2)
- **Foreign Keys:** `user_id` -> `users(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `user_id` | `TEXT` | NOT NULL | - |  |
| `address` | `TEXT` | NOT NULL | - |  |
| `city` | `TEXT` | NOT NULL | `'Chennai'` |  |
| `service_area` | `TEXT` | NOT NULL | `'Chennai Metro'` |  |
| `vehicle_type` | `TEXT` | NOT NULL | `'two_wheeler'` |  |
| `vehicle_registration` | `TEXT` | NOT NULL | - |  |
| `max_capacity_kg` | `REAL` | NOT NULL | `60.0` |  |
| `id_doc_ref` | `TEXT` | NOT NULL | `''` |  |
| `license_number` | `TEXT` | NOT NULL | `''` |  |
| `supporting_doc_url` | `TEXT` | NOT NULL | `''` |  |
| `approval_status` | `TEXT` | NOT NULL | `'pending'` |  |
| `rejection_reason` | `TEXT` | NOT NULL | `''` |  |
| `is_online` | `INTEGER` | NOT NULL | `0` |  |
| `current_lat` | `REAL` | NULL | - |  |
| `current_lng` | `REAL` | NULL | - |  |
| `last_location_at` | `TEXT` | NULL | - |  |
| `location_permission_granted` | `INTEGER` | NOT NULL | `0` |  |
| `total_deliveries` | `INTEGER` | NOT NULL | `0` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `customer_addresses` (Live DB Rows: 5)
- **Foreign Keys:** `consumer_id` -> `consumer_profiles(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `consumer_id` | `TEXT` | NOT NULL | - |  |
| `label` | `TEXT` | NOT NULL | `'Home'` |  |
| `recipient_name` | `TEXT` | NOT NULL | - |  |
| `phone` | `TEXT` | NOT NULL | - |  |
| `street_area` | `TEXT` | NOT NULL | - |  |
| `locality` | `TEXT` | NOT NULL | - |  |
| `city` | `TEXT` | NOT NULL | `'Chennai'` |  |
| `pincode` | `TEXT` | NOT NULL | `'600040'` |  |
| `latitude` | `REAL` | NOT NULL | `13.0850` |  |
| `longitude` | `REAL` | NOT NULL | `80.2101` |  |
| `is_default` | `INTEGER` | NOT NULL | `0` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `products` (Live DB Rows: 12)
- **Foreign Keys:** None

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `slug` | `TEXT` | NOT NULL | - |  |
| `name_en` | `TEXT` | NOT NULL | - |  |
| `name_ta` | `TEXT` | NOT NULL | - |  |
| `category` | `TEXT` | NOT NULL | - |  |
| `unit` | `TEXT` | NOT NULL | `'kg'` |  |
| `default_min_qty_kg` | `REAL` | NOT NULL | `0.25` |  |
| `shelf_life_days` | `INTEGER` | NOT NULL | `5` |  |
| `base_market_price_inr` | `REAL` | NOT NULL | - |  |
| `image_url` | `TEXT` | NOT NULL | - |  |
| `description_ta` | `TEXT` | NOT NULL | - |  |
| `description_en` | `TEXT` | NOT NULL | - |  |

#### `product_listings` (Live DB Rows: 6)
- **Foreign Keys:** `product_id` -> `products(id)`, `farmer_id` -> `farmer_profiles(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `farmer_id` | `TEXT` | NOT NULL | - |  |
| `product_id` | `TEXT` | NOT NULL | - |  |
| `title_ta` | `TEXT` | NOT NULL | - |  |
| `title_en` | `TEXT` | NOT NULL | - |  |
| `description_ta` | `TEXT` | NOT NULL | `''` |  |
| `description_en` | `TEXT` | NOT NULL | `''` |  |
| `price_per_kg` | `REAL` | NOT NULL | - |  |
| `unit` | `TEXT` | NOT NULL | `'kg'` |  |
| `harvest_date` | `TEXT` | NOT NULL | - |  |
| `available_from` | `TEXT` | NOT NULL | `''` |  |
| `available_until` | `TEXT` | NOT NULL | - |  |
| `location_label` | `TEXT` | NOT NULL | - |  |
| `min_order_kg` | `REAL` | NOT NULL | `0.25` |  |
| `max_order_kg` | `REAL` | NULL | `NULL` |  |
| `pickup_available` | `INTEGER` | NOT NULL | `1` |  |
| `delivery_available` | `INTEGER` | NOT NULL | `1` |  |
| `is_surplus_discounted` | `INTEGER` | NOT NULL | `0` |  |
| `discount_pct` | `REAL` | NOT NULL | `0.0` |  |
| `status` | `TEXT` | NOT NULL | `'draft'` |  |
| `created_via` | `TEXT` | NOT NULL | `'manual'` |  |
| `quality_grade` | `TEXT` | NOT NULL | `'Uninspected'` |  |
| `quality_notes` | `TEXT` | NOT NULL | `''` |  |
| `quality_image_url` | `TEXT` | NOT NULL | `''` |  |
| `image_url_custom` | `TEXT` | NOT NULL | `''` |  |
| `confirmed_by_farmer` | `INTEGER` | NOT NULL | `0` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `wishlists` (Live DB Rows: 0)
- **Foreign Keys:** `listing_id` -> `product_listings(id)`, `consumer_id` -> `consumer_profiles(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `consumer_id` | `TEXT` | NOT NULL | - |  |
| `listing_id` | `TEXT` | NOT NULL | - |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `stock_inventory` (Live DB Rows: 6)
- **Foreign Keys:** `listing_id` -> `product_listings(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `listing_id` | `TEXT` | NOT NULL | - |  |
| `initial_qty_kg` | `REAL` | NOT NULL | - |  |
| `available_qty_kg` | `REAL` | NOT NULL | - |  |
| `reserved_qty_kg` | `REAL` | NOT NULL | `0.0` |  |
| `low_stock_threshold_kg` | `REAL` | NOT NULL | `15.0` |  |
| `version` | `INTEGER` | NOT NULL | `1` |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `stock_movements` (Live DB Rows: 6)
- **Foreign Keys:** `listing_id` -> `product_listings(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `listing_id` | `TEXT` | NOT NULL | - |  |
| `movement_type` | `TEXT` | NOT NULL | - |  |
| `quantity_delta_kg` | `REAL` | NOT NULL | - |  |
| `balance_after_kg` | `REAL` | NOT NULL | - |  |
| `reference_type` | `TEXT` | NOT NULL | `''` |  |
| `reference_id` | `TEXT` | NOT NULL | `''` |  |
| `note` | `TEXT` | NOT NULL | `''` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `group_orders` (Live DB Rows: 0)
- **Foreign Keys:** `product_id` -> `products(id)`, `listing_id` -> `product_listings(id)`, `farmer_id` -> `farmer_profiles(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `group_code` | `TEXT` | NOT NULL | - |  |
| `farmer_id` | `TEXT` | NOT NULL | - |  |
| `listing_id` | `TEXT` | NOT NULL | - |  |
| `product_id` | `TEXT` | NOT NULL | - |  |
| `area_cluster` | `TEXT` | NOT NULL | - |  |
| `collection_point` | `TEXT` | NOT NULL | - |  |
| `target_min_kg` | `REAL` | NOT NULL | `10.0` |  |
| `current_total_kg` | `REAL` | NOT NULL | `0.0` |  |
| `participant_count` | `INTEGER` | NOT NULL | `0` |  |
| `aggregation_window_end` | `TEXT` | NOT NULL | - |  |
| `delivery_window_label` | `TEXT` | NOT NULL | `'Same-Day Evening (4 PM - 7 PM)'` |  |
| `max_stops` | `INTEGER` | NOT NULL | `8` |  |
| `route_distance_km` | `REAL` | NOT NULL | `0.0` |  |
| `estimated_route_cost_inr` | `REAL` | NOT NULL | `40.0` |  |
| `per_order_fee_inr` | `REAL` | NOT NULL | `10.0` |  |
| `fallback_notified` | `INTEGER` | NOT NULL | `0` |  |
| `status` | `TEXT` | NOT NULL | `'waiting'` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `parent_orders` (Live DB Rows: 4)
- **Foreign Keys:** `consumer_id` -> `consumer_profiles(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `parent_order_code` | `TEXT` | NOT NULL | - |  |
| `consumer_id` | `TEXT` | NOT NULL | - |  |
| `delivery_mode` | `TEXT` | NOT NULL | `'economy_group'` |  |
| `fulfillment_mode` | `TEXT` | NOT NULL | `'group_hub'` |  |
| `delivery_area` | `TEXT` | NOT NULL | - |  |
| `delivery_address` | `TEXT` | NOT NULL | - |  |
| `delivery_lat` | `REAL` | NOT NULL | `13.0850` |  |
| `delivery_lng` | `REAL` | NOT NULL | `80.2101` |  |
| `subtotal_inr` | `REAL` | NOT NULL | - |  |
| `delivery_fee_inr` | `REAL` | NOT NULL | `0.0` |  |
| `tax_inr` | `REAL` | NOT NULL | `0.0` |  |
| `gateway_fee_inr` | `REAL` | NOT NULL | `0.0` |  |
| `discount_inr` | `REAL` | NOT NULL | `0.0` |  |
| `total_inr` | `REAL` | NOT NULL | - |  |
| `payment_status` | `TEXT` | NOT NULL | `'pending'` |  |
| `order_status` | `TEXT` | NOT NULL | `'confirmed'` |  |
| `reservation_expires_at` | `TEXT` | NULL | - |  |
| `delivery_otp_hash` | `TEXT` | NOT NULL | `''` |  |
| `delivery_otp_code` | `TEXT` | NOT NULL | `''` |  |
| `otp_attempts` | `INTEGER` | NOT NULL | `0` |  |
| `otp_verified_at` | `TEXT` | NULL | - |  |
| `idempotency_key` | `TEXT` | NULL | - |  |
| `created_at` | `TEXT` | NOT NULL | - |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `orders` (Live DB Rows: 4)
- **Foreign Keys:** `group_order_id` -> `group_orders(id)`, `farmer_id` -> `farmer_profiles(id)`, `consumer_id` -> `consumer_profiles(id)`, `parent_order_id` -> `parent_orders(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `order_code` | `TEXT` | NOT NULL | - |  |
| `parent_order_id` | `TEXT` | NULL | - |  |
| `suborder_code` | `TEXT` | NOT NULL | `''` |  |
| `consumer_id` | `TEXT` | NOT NULL | - |  |
| `farmer_id` | `TEXT` | NOT NULL | - |  |
| `group_order_id` | `TEXT` | NULL | - |  |
| `order_type` | `TEXT` | NOT NULL | - |  |
| `status` | `TEXT` | NOT NULL | `'confirmed'` |  |
| `subtotal_inr` | `REAL` | NOT NULL | - |  |
| `delivery_fee_inr` | `REAL` | NOT NULL | `0.0` |  |
| `discount_inr` | `REAL` | NOT NULL | `0.0` |  |
| `total_inr` | `REAL` | NOT NULL | - |  |
| `commission_rate_pct` | `REAL` | NOT NULL | `5.0` |  |
| `commission_inr` | `REAL` | NOT NULL | `0.0` |  |
| `farmer_settlement_inr` | `REAL` | NOT NULL | `0.0` |  |
| `settlement_status` | `TEXT` | NOT NULL | `'pending_fulfillment'` |  |
| `farmer_accepted` | `INTEGER` | NOT NULL | `1` |  |
| `rejection_reason` | `TEXT` | NOT NULL | `''` |  |
| `delivery_mode` | `TEXT` | NOT NULL | `'group_hub'` |  |
| `delivery_area` | `TEXT` | NOT NULL | - |  |
| `delivery_address` | `TEXT` | NOT NULL | - |  |
| `delivery_assignment_id` | `TEXT` | NULL | - |  |
| `stock_restored` | `INTEGER` | NOT NULL | `0` |  |
| `cancelled_qty_kg` | `REAL` | NOT NULL | `0.0` |  |
| `idempotency_key` | `TEXT` | NULL | - |  |
| `created_at` | `TEXT` | NOT NULL | - |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `order_items` (Live DB Rows: 4)
- **Foreign Keys:** `product_id` -> `products(id)`, `listing_id` -> `product_listings(id)`, `order_id` -> `orders(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `order_id` | `TEXT` | NOT NULL | - |  |
| `listing_id` | `TEXT` | NOT NULL | - |  |
| `product_id` | `TEXT` | NOT NULL | - |  |
| `quantity_kg` | `REAL` | NOT NULL | - |  |
| `unit_price_inr` | `REAL` | NOT NULL | - |  |
| `line_total_inr` | `REAL` | NOT NULL | - |  |
| `cancelled_qty_kg` | `REAL` | NOT NULL | `0.0` |  |
| `refunded_inr` | `REAL` | NOT NULL | `0.0` |  |

#### `delivery_assignments` (Live DB Rows: 1)
- **Foreign Keys:** `partner_id` -> `delivery_partner_profiles(id)`, `parent_order_id` -> `parent_orders(id)`, `group_order_id` -> `group_orders(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `assignment_code` | `TEXT` | NOT NULL | - |  |
| `delivery_mode` | `TEXT` | NOT NULL | `'express'` |  |
| `group_order_id` | `TEXT` | NULL | - |  |
| `parent_order_id` | `TEXT` | NULL | - |  |
| `partner_id` | `TEXT` | NULL | - |  |
| `status` | `TEXT` | NOT NULL | `'unassigned'` |  |
| `stops_json` | `TEXT` | NOT NULL | `'[]'` |  |
| `total_weight_kg` | `REAL` | NOT NULL | `0.0` |  |
| `total_distance_km` | `REAL` | NOT NULL | `0.0` |  |
| `estimated_duration_min` | `INTEGER` | NOT NULL | `0` |  |
| `partner_earning_inr` | `REAL` | NOT NULL | `0.0` |  |
| `pickup_confirmed_at` | `TEXT` | NULL | - |  |
| `delivered_at` | `TEXT` | NULL | - |  |
| `gps_active` | `INTEGER` | NOT NULL | `0` |  |
| `current_lat` | `REAL` | NULL | - |  |
| `current_lng` | `REAL` | NULL | - |  |
| `last_gps_at` | `TEXT` | NULL | - |  |
| `failure_reason` | `TEXT` | NOT NULL | `''` |  |
| `evidence_image_url` | `TEXT` | NOT NULL | `''` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `deliveries` (Live DB Rows: 0)
- **Foreign Keys:** `farmer_id` -> `farmer_profiles(id)`, `delivery_assignment_id` -> `delivery_assignments(id)`, `order_id` -> `orders(id)`, `group_order_id` -> `group_orders(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `group_order_id` | `TEXT` | NULL | - |  |
| `order_id` | `TEXT` | NULL | - |  |
| `delivery_assignment_id` | `TEXT` | NULL | - |  |
| `farmer_id` | `TEXT` | NOT NULL | - |  |
| `delivery_area` | `TEXT` | NOT NULL | - |  |
| `route_sequence_json` | `TEXT` | NOT NULL | - |  |
| `total_distance_km` | `REAL` | NOT NULL | `0.0` |  |
| `estimated_duration_min` | `INTEGER` | NOT NULL | `0` |  |
| `driver_note` | `TEXT` | NOT NULL | `''` |  |
| `status` | `TEXT` | NOT NULL | `'planned'` |  |
| `scheduled_date` | `TEXT` | NOT NULL | - |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `delivery_partner_earnings` (Live DB Rows: 1)
- **Foreign Keys:** `partner_id` -> `delivery_partner_profiles(id)`, `assignment_id` -> `delivery_assignments(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `assignment_id` | `TEXT` | NOT NULL | - |  |
| `partner_id` | `TEXT` | NOT NULL | - |  |
| `amount_inr` | `REAL` | NOT NULL | - |  |
| `status` | `TEXT` | NOT NULL | `'pending'` |  |
| `payout_ref` | `TEXT` | NOT NULL | `''` |  |
| `settled_at` | `TEXT` | NULL | - |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `payment_transactions` (Live DB Rows: 7)
- **Foreign Keys:** `consumer_id` -> `consumer_profiles(id)`, `user_id` -> `users(id)`, `parent_order_id` -> `parent_orders(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `parent_order_id` | `TEXT` | NULL | - |  |
| `user_id` | `TEXT` | NOT NULL | - |  |
| `purpose` | `TEXT` | NOT NULL | `'order_payment'` |  |
| `consumer_id` | `TEXT` | NULL | - |  |
| `amount_inr` | `REAL` | NOT NULL | - |  |
| `currency` | `TEXT` | NOT NULL | `'INR'` |  |
| `gateway_provider` | `TEXT` | NOT NULL | `'sandbox'` |  |
| `gateway_order_id` | `TEXT` | NOT NULL | - |  |
| `gateway_payment_id` | `TEXT` | NOT NULL | `''` |  |
| `gateway_signature` | `TEXT` | NOT NULL | `''` |  |
| `payment_method` | `TEXT` | NOT NULL | `'upi_sandbox'` |  |
| `status` | `TEXT` | NOT NULL | `'initiated'` |  |
| `idempotency_key` | `TEXT` | NULL | - |  |
| `metadata_json` | `TEXT` | NOT NULL | `'{}'` |  |
| `verified_at` | `TEXT` | NULL | - |  |
| `created_at` | `TEXT` | NOT NULL | - |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `payment_attempts` (Live DB Rows: 0)
- **Foreign Keys:** `payment_transaction_id` -> `payment_transactions(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `payment_transaction_id` | `TEXT` | NOT NULL | - |  |
| `event_type` | `TEXT` | NOT NULL | - |  |
| `status` | `TEXT` | NOT NULL | - |  |
| `gateway_payload_json` | `TEXT` | NOT NULL | `'{}'` |  |
| `error_message` | `TEXT` | NOT NULL | `''` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `payments` (Live DB Rows: 4)
- **Foreign Keys:** `consumer_id` -> `consumer_profiles(id)`, `payment_transaction_id` -> `payment_transactions(id)`, `parent_order_id` -> `parent_orders(id)`, `order_id` -> `orders(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `order_id` | `TEXT` | NULL | - |  |
| `parent_order_id` | `TEXT` | NULL | - |  |
| `payment_transaction_id` | `TEXT` | NULL | - |  |
| `consumer_id` | `TEXT` | NOT NULL | - |  |
| `amount_inr` | `REAL` | NOT NULL | - |  |
| `currency` | `TEXT` | NOT NULL | `'INR'` |  |
| `method` | `TEXT` | NOT NULL | `'upi_test'` |  |
| `gateway_mode` | `TEXT` | NOT NULL | `'sandbox'` |  |
| `status` | `TEXT` | NOT NULL | `'pending'` |  |
| `transaction_ref` | `TEXT` | NOT NULL | - |  |
| `confirmed_by_user` | `INTEGER` | NOT NULL | `1` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `farmer_payout_accounts` (Live DB Rows: 2)
- **Foreign Keys:** `farmer_id` -> `farmer_profiles(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `farmer_id` | `TEXT` | NOT NULL | - |  |
| `account_holder_name` | `TEXT` | NOT NULL | - |  |
| `bank_name` | `TEXT` | NOT NULL | `''` |  |
| `account_number_encrypted` | `TEXT` | NOT NULL | `''` |  |
| `account_last4` | `TEXT` | NOT NULL | `''` |  |
| `ifsc_code` | `TEXT` | NOT NULL | `''` |  |
| `upi_id_encrypted` | `TEXT` | NOT NULL | `''` |  |
| `upi_masked` | `TEXT` | NOT NULL | `''` |  |
| `is_verified` | `INTEGER` | NOT NULL | `0` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `farmer_settlements` (Live DB Rows: 4)
- **Foreign Keys:** `farmer_id` -> `farmer_profiles(id)`, `parent_order_id` -> `parent_orders(id)`, `suborder_id` -> `orders(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `suborder_id` | `TEXT` | NOT NULL | - |  |
| `parent_order_id` | `TEXT` | NULL | - |  |
| `farmer_id` | `TEXT` | NOT NULL | - |  |
| `gross_subtotal_inr` | `REAL` | NOT NULL | - |  |
| `commission_rate_pct` | `REAL` | NOT NULL | `5.0` |  |
| `commission_inr` | `REAL` | NOT NULL | `0.0` |  |
| `net_settlement_inr` | `REAL` | NOT NULL | `0.0` |  |
| `status` | `TEXT` | NOT NULL | `'pending_fulfillment'` |  |
| `hold_reason` | `TEXT` | NOT NULL | `''` |  |
| `payout_ref` | `TEXT` | NOT NULL | `''` |  |
| `settled_at` | `TEXT` | NULL | - |  |
| `created_at` | `TEXT` | NOT NULL | - |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `cancellation_requests` (Live DB Rows: 0)
- **Foreign Keys:** `farmer_id` -> `farmer_profiles(id)`, `consumer_id` -> `consumer_profiles(id)`, `parent_order_id` -> `parent_orders(id)`, `suborder_id` -> `orders(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `suborder_id` | `TEXT` | NOT NULL | - |  |
| `parent_order_id` | `TEXT` | NULL | - |  |
| `consumer_id` | `TEXT` | NOT NULL | - |  |
| `farmer_id` | `TEXT` | NOT NULL | - |  |
| `request_type` | `TEXT` | NOT NULL | `'full'` |  |
| `requested_items_json` | `TEXT` | NOT NULL | `'[]'` |  |
| `refund_amount_inr` | `REAL` | NOT NULL | `0.0` |  |
| `reason` | `TEXT` | NOT NULL | - |  |
| `status` | `TEXT` | NOT NULL | `'pending'` |  |
| `farmer_note` | `TEXT` | NOT NULL | `''` |  |
| `admin_note` | `TEXT` | NOT NULL | `''` |  |
| `reviewed_by` | `TEXT` | NULL | - |  |
| `created_at` | `TEXT` | NOT NULL | - |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `refunds` (Live DB Rows: 0)
- **Foreign Keys:** `consumer_id` -> `consumer_profiles(id)`, `payment_transaction_id` -> `payment_transactions(id)`, `suborder_id` -> `orders(id)`, `parent_order_id` -> `parent_orders(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `parent_order_id` | `TEXT` | NULL | - |  |
| `suborder_id` | `TEXT` | NULL | - |  |
| `payment_transaction_id` | `TEXT` | NULL | - |  |
| `consumer_id` | `TEXT` | NOT NULL | - |  |
| `amount_inr` | `REAL` | NOT NULL | - |  |
| `reason` | `TEXT` | NOT NULL | - |  |
| `status` | `TEXT` | NOT NULL | `'requested'` |  |
| `gateway_refund_id` | `TEXT` | NOT NULL | `''` |  |
| `reviewed_by` | `TEXT` | NULL | - |  |
| `processed_at` | `TEXT` | NULL | - |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `reviews` (Live DB Rows: 2)
- **Foreign Keys:** `farmer_id` -> `farmer_profiles(id)`, `consumer_id` -> `consumer_profiles(id)`, `order_id` -> `orders(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `order_id` | `TEXT` | NOT NULL | - |  |
| `consumer_id` | `TEXT` | NOT NULL | - |  |
| `farmer_id` | `TEXT` | NOT NULL | - |  |
| `rating` | `INTEGER` | NOT NULL | - |  |
| `comment_en` | `TEXT` | NOT NULL | `''` |  |
| `comment_ta` | `TEXT` | NOT NULL | `''` |  |
| `verified_purchase` | `INTEGER` | NOT NULL | `1` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `notifications` (Live DB Rows: 3)
- **Foreign Keys:** `user_id` -> `users(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `user_id` | `TEXT` | NOT NULL | - |  |
| `title_ta` | `TEXT` | NOT NULL | - |  |
| `title_en` | `TEXT` | NOT NULL | - |  |
| `message_ta` | `TEXT` | NOT NULL | - |  |
| `message_en` | `TEXT` | NOT NULL | - |  |
| `category` | `TEXT` | NOT NULL | - |  |
| `is_read` | `INTEGER` | NOT NULL | `0` |  |
| `audio_url` | `TEXT` | NOT NULL | `''` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `voice_interactions` (Live DB Rows: 5)
- **Foreign Keys:** `listing_id` -> `product_listings(id)`, `farmer_id` -> `farmer_profiles(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `farmer_id` | `TEXT` | NOT NULL | - |  |
| `language` | `TEXT` | NOT NULL | `'ta'` |  |
| `raw_transcript_ta` | `TEXT` | NOT NULL | - |  |
| `detected_intent` | `TEXT` | NOT NULL | - |  |
| `extracted_json` | `TEXT` | NOT NULL | - |  |
| `missing_fields_json` | `TEXT` | NOT NULL | `'[]'` |  |
| `status` | `TEXT` | NOT NULL | `'parsed'` |  |
| `listing_id` | `TEXT` | NULL | - |  |
| `ai_mode` | `TEXT` | NOT NULL | `'local_tamil_nlp'` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `price_history` (Live DB Rows: 252)
- **Foreign Keys:** `product_id` -> `products(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `product_id` | `TEXT` | NOT NULL | - |  |
| `market_name` | `TEXT` | NOT NULL | - |  |
| `district` | `TEXT` | NOT NULL | - |  |
| `min_price_inr` | `REAL` | NOT NULL | - |  |
| `modal_price_inr` | `REAL` | NOT NULL | - |  |
| `max_price_inr` | `REAL` | NOT NULL | - |  |
| `recorded_date` | `TEXT` | NOT NULL | - |  |
| `source` | `TEXT` | NOT NULL | `'TN Agri Market Reference'` |  |

#### `harvest_schedules` (Live DB Rows: 2)
- **Foreign Keys:** `product_id` -> `products(id)`, `farmer_id` -> `farmer_profiles(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `farmer_id` | `TEXT` | NOT NULL | - |  |
| `product_id` | `TEXT` | NOT NULL | - |  |
| `expected_harvest_date` | `TEXT` | NOT NULL | - |  |
| `estimated_qty_kg` | `REAL` | NOT NULL | - |  |
| `reserved_qty_kg` | `REAL` | NOT NULL | `0.0` |  |
| `expected_price_per_kg` | `REAL` | NOT NULL | - |  |
| `status` | `TEXT` | NOT NULL | `'accepting_reservations'` |  |
| `notes_ta` | `TEXT` | NOT NULL | `''` |  |
| `notes_en` | `TEXT` | NOT NULL | `''` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `demand_predictions` (Live DB Rows: 12)
- **Foreign Keys:** `product_id` -> `products(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `product_id` | `TEXT` | NOT NULL | - |  |
| `district` | `TEXT` | NOT NULL | - |  |
| `prediction_date` | `TEXT` | NOT NULL | - |  |
| `predicted_demand_kg` | `REAL` | NOT NULL | - |  |
| `confidence_score` | `REAL` | NOT NULL | - |  |
| `seasonal_factor` | `REAL` | NOT NULL | `1.0` |  |
| `model_info` | `TEXT` | NOT NULL | `'sklearn_gradient_boosting'` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `expenses` (Live DB Rows: 4)
- **Foreign Keys:** `farmer_id` -> `farmer_profiles(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `farmer_id` | `TEXT` | NOT NULL | - |  |
| `category` | `TEXT` | NOT NULL | - |  |
| `amount_inr` | `REAL` | NOT NULL | - |  |
| `description_ta` | `TEXT` | NOT NULL | `''` |  |
| `description_en` | `TEXT` | NOT NULL | `''` |  |
| `expense_date` | `TEXT` | NOT NULL | - |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `support_tickets` (Live DB Rows: 2)
- **Foreign Keys:** `parent_order_id` -> `parent_orders(id)`, `order_id` -> `orders(id)`, `user_id` -> `users(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `user_id` | `TEXT` | NOT NULL | - |  |
| `order_id` | `TEXT` | NULL | - |  |
| `parent_order_id` | `TEXT` | NULL | - |  |
| `role` | `TEXT` | NOT NULL | - |  |
| `subject` | `TEXT` | NOT NULL | - |  |
| `description` | `TEXT` | NOT NULL | - |  |
| `category` | `TEXT` | NOT NULL | - |  |
| `dispute_type` | `TEXT` | NOT NULL | `''` |  |
| `evidence_image_url` | `TEXT` | NOT NULL | `''` |  |
| `farmer_response` | `TEXT` | NOT NULL | `''` |  |
| `partner_note` | `TEXT` | NOT NULL | `''` |  |
| `refund_requested_inr` | `REAL` | NOT NULL | `0.0` |  |
| `status` | `TEXT` | NOT NULL | `'open'` |  |
| `resolution_note` | `TEXT` | NOT NULL | `''` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `harvest_reservations` (Live DB Rows: 1)
- **Foreign Keys:** `consumer_id` -> `consumer_profiles(id)`, `harvest_id` -> `harvest_schedules(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `harvest_id` | `TEXT` | NOT NULL | - |  |
| `consumer_id` | `TEXT` | NOT NULL | - |  |
| `quantity_kg` | `REAL` | NOT NULL | - |  |
| `status` | `TEXT` | NOT NULL | `'reserved'` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `marketplace_settings` (Live DB Rows: 8)
- **Foreign Keys:** None

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `key` | `TEXT` | NULL | - | PK |
| `value` | `TEXT` | NOT NULL | - |  |
| `description` | `TEXT` | NOT NULL | `''` |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `audit_logs` (Live DB Rows: 0)
- **Foreign Keys:** None

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `actor_user_id` | `TEXT` | NULL | - |  |
| `actor_role` | `TEXT` | NOT NULL | - |  |
| `action` | `TEXT` | NOT NULL | - |  |
| `entity_type` | `TEXT` | NOT NULL | - |  |
| `entity_id` | `TEXT` | NOT NULL | - |  |
| `details_json` | `TEXT` | NOT NULL | `'{}'` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

#### `rate_limits` (Live DB Rows: 0)
- **Foreign Keys:** None

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `key` | `TEXT` | NOT NULL | - |  |
| `ts` | `REAL` | NOT NULL | - |  |

#### `live_demo_products` (Live DB Rows: 6)
- **Foreign Keys:** None

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `product_code` | `TEXT` | NOT NULL | - |  |
| `farmer_name` | `TEXT` | NOT NULL | - |  |
| `farm_name` | `TEXT` | NOT NULL | - |  |
| `farm_location` | `TEXT` | NOT NULL | - |  |
| `name` | `TEXT` | NOT NULL | - |  |
| `category` | `TEXT` | NOT NULL | - |  |
| `price_per_kg` | `REAL` | NOT NULL | - |  |
| `available_stock_kg` | `REAL` | NOT NULL | - |  |
| `description` | `TEXT` | NOT NULL | `''` |  |
| `image_url` | `TEXT` | NOT NULL | `'/static/images/tomato.jpg'` |  |
| `is_active` | `INTEGER` | NOT NULL | `1` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `live_demo_orders` (Live DB Rows: 0)
- **Foreign Keys:** None

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `order_code` | `TEXT` | NOT NULL | - |  |
| `customer_name` | `TEXT` | NOT NULL | - |  |
| `customer_phone` | `TEXT` | NOT NULL | - |  |
| `delivery_area` | `TEXT` | NOT NULL | - |  |
| `delivery_address` | `TEXT` | NOT NULL | - |  |
| `notes` | `TEXT` | NOT NULL | `''` |  |
| `farmer_name` | `TEXT` | NOT NULL | - |  |
| `delivery_partner_name` | `TEXT` | NOT NULL | `''` |  |
| `status` | `TEXT` | NOT NULL | - |  |
| `rejection_reason` | `TEXT` | NOT NULL | `''` |  |
| `total_inr` | `REAL` | NOT NULL | - |  |
| `timeline_json` | `TEXT` | NOT NULL | `'[]'` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |
| `updated_at` | `TEXT` | NOT NULL | - |  |

#### `live_demo_order_items` (Live DB Rows: 0)
- **Foreign Keys:** `product_id` -> `live_demo_products(id)`, `order_id` -> `live_demo_orders(id)`

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `order_id` | `TEXT` | NOT NULL | - |  |
| `product_id` | `TEXT` | NOT NULL | - |  |
| `product_name` | `TEXT` | NOT NULL | - |  |
| `category` | `TEXT` | NOT NULL | - |  |
| `quantity_kg` | `REAL` | NOT NULL | - |  |
| `price_per_kg` | `REAL` | NOT NULL | - |  |
| `line_total_inr` | `REAL` | NOT NULL | - |  |
| `image_url` | `TEXT` | NOT NULL | `'/static/images/tomato.jpg'` |  |

#### `live_demo_notifications` (Live DB Rows: 1)
- **Foreign Keys:** None

| Column | Type | Nullable | Default | PK |
|--------|------|----------|---------|----|
| `id` | `TEXT` | NULL | - | PK |
| `target_role` | `TEXT` | NOT NULL | - |  |
| `title` | `TEXT` | NOT NULL | - |  |
| `message` | `TEXT` | NOT NULL | - |  |
| `order_code` | `TEXT` | NOT NULL | `''` |  |
| `created_at` | `TEXT` | NOT NULL | - |  |

### Explicit Database Indexes

| Index Name | Table | Definition |
|------------|-------|------------|
| `idx_listings_status` | `product_listings` | `CREATE INDEX idx_listings_status ON product_listings(status)` |
| `idx_listings_farmer` | `product_listings` | `CREATE INDEX idx_listings_farmer ON product_listings(farmer_id)` |
| `idx_orders_consumer` | `orders` | `CREATE INDEX idx_orders_consumer ON orders(consumer_id)` |
| `idx_orders_farmer` | `orders` | `CREATE INDEX idx_orders_farmer ON orders(farmer_id)` |
| `idx_orders_parent` | `orders` | `CREATE INDEX idx_orders_parent ON orders(parent_order_id)` |
| `idx_orders_group` | `orders` | `CREATE INDEX idx_orders_group ON orders(group_order_id)` |
| `idx_parent_orders_consumer` | `parent_orders` | `CREATE INDEX idx_parent_orders_consumer ON parent_orders(consumer_id)` |
| `idx_group_orders_lookup` | `group_orders` | `CREATE INDEX idx_group_orders_lookup ON group_orders(farmer_id, listing_id, area_cluster, status)` |
| `idx_notifications_user` | `notifications` | `CREATE INDEX idx_notifications_user ON notifications(user_id, is_read)` |
| `idx_delivery_assignments_partner` | `delivery_assignments` | `CREATE INDEX idx_delivery_assignments_partner ON delivery_assignments(partner_id, status)` |
| `idx_settlements_farmer` | `farmer_settlements` | `CREATE INDEX idx_settlements_farmer ON farmer_settlements(farmer_id, status)` |
| `idx_stock_movements_listing` | `stock_movements` | `CREATE INDEX idx_stock_movements_listing ON stock_movements(listing_id, created_at)` |
| `idx_audit_logs_entity` | `audit_logs` | `CREATE INDEX idx_audit_logs_entity ON audit_logs(entity_type, entity_id)` |
| `idx_rate_limits_key_ts` | `rate_limits` | `CREATE INDEX idx_rate_limits_key_ts ON rate_limits(key, ts)` |
| `idx_live_demo_products_active` | `live_demo_products` | `CREATE INDEX idx_live_demo_products_active ON live_demo_products(is_active, created_at)` |
| `idx_live_demo_orders_status` | `live_demo_orders` | `CREATE INDEX idx_live_demo_orders_status ON live_demo_orders(status, updated_at)` |
| `idx_live_demo_notifs_role` | `live_demo_notifications` | `CREATE INDEX idx_live_demo_notifs_role ON live_demo_notifications(target_role, created_at)` |

---

## 5. Complete API Documentation (108 Verified Endpoints)

### Module: `backend/routes/admin_routes.py` (20 Endpoints)

| Method | Route | Auth / RBAC | Handler | Inputs / Params & Body | Purpose / Notes |
|--------|-------|-------------|---------|------------------------|-----------------|
| `GET` | `/api/admin/overview` | `Depends(require_role('admin'))` | `admin_overview` | None | admin_overview |
| `GET` | `/api/admin/users` | `Depends(require_role('admin'))` | `list_all_users` | None | list_all_users |
| `POST` | `/api/admin/farmers/{farmer_id}/verify` | `Depends(require_role('admin'))` | `verify_farmer` | Params: farmer_id: str \| Body `VerifyFarmerRequest` (is_verified: bool \| None, approval_status: str \| None, verification_notes: str, rejection_reason: str) | verify_farmer |
| `POST` | `/api/admin/delivery-partners/{partner_id}/verify` | `Depends(require_role('admin'))` | `verify_delivery_partner` | Params: partner_id: str \| Body `VerifyPartnerRequest` (approval_status: str, rejection_reason: str) | verify_delivery_partner |
| `GET` | `/api/admin/deliveries` | `Depends(require_role('admin'))` | `list_all_deliveries` | None | list_all_deliveries |
| `POST` | `/api/admin/deliveries/{assignment_id}/assign` | `Depends(require_role('admin'))` | `assign_delivery_partner` | Params: assignment_id: str \| Body `AssignPartnerRequest` (partner_id: str) | assign_delivery_partner |
| `GET` | `/api/admin/finance` | `Depends(require_role('admin'))` | `finance_ledger` | None | finance_ledger |
| `POST` | `/api/admin/settlements/{settlement_id}/hold` | `Depends(require_role('admin'))` | `hold_settlement` | Params: settlement_id: str \| Body `SettlementHoldRequest` (hold_reason: str) | hold_settlement |
| `POST` | `/api/admin/settlements/{settlement_id}/release` | `Depends(require_role('admin'))` | `release_settlement_hold` | Params: settlement_id: str | release_settlement_hold |
| `POST` | `/api/admin/settlements/{settlement_id}/settle` | `Depends(require_role('admin'))` | `settle_farmer_payout` | Params: settlement_id: str \| Body `SettlePayoutRequest` (payout_ref: str) | settle_farmer_payout |
| `POST` | `/api/admin/delivery-earnings/{earning_id}/settle` | `Depends(require_role('admin'))` | `settle_partner_earning` | Params: earning_id: str \| Body `SettlePayoutRequest` (payout_ref: str) | settle_partner_earning |
| `GET` | `/api/admin/tickets` | `Depends(require_role('admin'))` | `list_tickets` | None | list_tickets |
| `POST` | `/api/admin/cancellations/{cancel_id}/decide` | `Depends(require_role('admin'))` | `decide_cancellation` | Params: cancel_id: str \| Body `CancellationDecisionRequest` (approve: bool, admin_note: str) | decide_cancellation |
| `PATCH` | `/api/admin/tickets/{ticket_id}` | `Depends(require_role('admin'))` | `update_ticket` | Params: ticket_id: str \| Body `TicketUpdateRequest` (status: str, resolution_note: str) | update_ticket |
| `POST` | `/api/admin/refunds/{refund_id}/decide` | `Depends(require_role('admin'))` | `decide_refund` | Params: refund_id: str \| Body `RefundDecisionRequest` (approve: bool, note: str) | decide_refund |
| `GET` | `/api/admin/settings` | `Depends(require_role('admin'))` | `get_settings` | None | get_settings |
| `PATCH` | `/api/admin/settings` | `Depends(require_role('admin'))` | `update_settings` | Body `SettingsUpdateRequest` (settings: dict[str, str]) | update_settings |
| `GET` | `/api/admin/reports/daily` | `Depends(require_role('admin'))` | `admin_daily_report` | Params: report_date: str \| None = None | admin_daily_report |
| `GET` | `/api/admin/reports/daily/export` | `Depends(require_role('admin'))` | `admin_daily_report_export` | Params: format: str = 'xlsx'; report_date: str \| None = None | admin_daily_report_export |
| `POST` | `/api/admin/demo/reset` | `Depends(require_role('admin'))` | `reset_demo_data` | None | reset_demo_data |

### Module: `backend/routes/auth_routes.py` (7 Endpoints)

| Method | Route | Auth / RBAC | Handler | Inputs / Params & Body | Purpose / Notes |
|--------|-------|-------------|---------|------------------------|-----------------|
| `POST` | `/api/auth/login` | `Public` | `login` | Params: request: Request \| Body `LoginRequest` (identifier: str, password: str) | login |
| `POST` | `/api/auth/demo-login` | `Public` | `demo_login` | Body `DemoLoginRequest` (email: str) | Demo login for seeded personas across all 4 roles (development mode only). |
| `POST` | `/api/auth/register` | `Public` | `register` | Params: request: Request \| Body `RegisterRequest` (email: str, phone: str, password: str, role: str, full_name: str, preferred_language: str, farm_name: str \| None, village: str \| None, district: str \| None, supporting_doc_ref: str \| None, street_area: str, city: str, address: str \| None, service_area: str \| None, vehicle_type: str \| None, vehicle_registration: str \| None, max_capacity_kg: float \| None, id_doc_ref: str \| None, license_number: str \| None) | register |
| `GET` | `/api/auth/me` | `Depends(get_current_user)` | `me` | None | me |
| `POST` | `/api/auth/consent` | `Depends(get_current_user)` | `update_consent` | Body `ConsentRequest` (mic_consent: bool \| None, location_consent: bool \| None) | update_consent |
| `POST` | `/api/auth/language` | `Depends(get_current_user)` | `update_language` | Body `LanguageRequest` (preferred_language: str) | update_language |
| `PATCH` | `/api/auth/profile` | `Depends(get_current_user)` | `update_profile` | Body `ProfileUpdateRequest` (full_name: str \| None, preferred_language: str \| None, farm_name: str \| None, bio_en: str \| None, bio_ta: str \| None, village: str \| None, district: str \| None, locality: str \| None, street_area: str \| None, city: str \| None, dietary_preferences: str \| None, monthly_budget_inr: float \| None, service_area: str \| None, address: str \| None) | update_profile |

### Module: `backend/routes/consumer_routes.py` (18 Endpoints)

| Method | Route | Auth / RBAC | Handler | Inputs / Params & Body | Purpose / Notes |
|--------|-------|-------------|---------|------------------------|-----------------|
| `GET` | `/api/consumer/marketplace` | `Depends(require_role('consumer'))` | `browse_marketplace` | Params: search: str = ''; category: str = ''; location: str = ''; farmer_id: str = ''; max_price: float \| None = None; max_distance_km: float = 80.0 | browse_marketplace |
| `GET` | `/api/consumer/wishlist` | `Depends(require_role('consumer'))` | `get_wishlist` | None | get_wishlist |
| `POST` | `/api/consumer/wishlist/{listing_id}` | `Depends(require_role('consumer'))` | `add_to_wishlist` | Params: listing_id: str | add_to_wishlist |
| `DELETE` | `/api/consumer/wishlist/{listing_id}` | `Depends(require_role('consumer'))` | `remove_from_wishlist` | Params: listing_id: str | remove_from_wishlist |
| `GET` | `/api/consumer/addresses` | `Depends(require_role('consumer'))` | `list_addresses` | None | list_addresses |
| `POST` | `/api/consumer/addresses` | `Depends(require_role('consumer'))` | `add_address` | Body `AddressCreateRequest` (label: str, recipient_name: str, phone: str, street_area: str, locality: str, city: str, pincode: str, latitude: float, longitude: float, is_default: bool) | add_address |
| `DELETE` | `/api/consumer/addresses/{address_id}` | `Depends(require_role('consumer'))` | `delete_address` | Params: address_id: str | delete_address |
| `POST` | `/api/consumer/checkout/quote` | `Depends(require_role('consumer'))` | `checkout_quote` | Body `QuoteRequest` (items: list[CreateOrderItem], delivery_area: str \| None, address_id: str \| None) | checkout_quote |
| `GET` | `/api/consumer/farmers/{farmer_id}` | `Depends(require_role('consumer', 'admin', 'farmer'))` | `get_farmer_details` | Params: farmer_id: str | Public farmer info ONLY — never exposes bank/UPI payout details. |
| `POST` | `/api/consumer/orders` | `Depends(require_role('consumer'))` | `place_order` | Body `CreateOrderRequest` (items: list[CreateOrderItem], order_type: str, delivery_mode: str, delivery_area: str \| None, delivery_address: str \| None, address_id: str \| None, payment_method: str, confirm_payment: bool, idempotency_key: str \| None) | Centralized Multi-Farmer Checkout: - Online payments: creates Parent Order as payment_status='pending', reserves stock for 15 minutes,   creates the gateway order (Razorpay in live mode, or Sandbox in development only), and awaits /verify. - COD orders: creates Parent Order as payment_status='cod_pending' and finalizes suborders/assignments;   payment is marked 'captured' when delivery is completed with OTP. |
| `GET` | `/api/consumer/orders` | `Depends(require_role('consumer'))` | `list_my_orders` | None | list_my_orders |
| `POST` | `/api/consumer/orders/{order_id}/group-fallback` | `Depends(require_role('consumer'))` | `handle_group_fallback` | Params: order_id: str \| Body `GroupFallbackRequest` (action: str, confirm_additional_charge: bool, extra_minutes: int) | Economy Group Delivery fallback options (Section 8.2): Never upgrades or charges a higher fee without explicit customer confirmation. |
| `POST` | `/api/consumer/orders/{order_id}/cancel` | `Depends(require_role('consumer'))` | `cancel_order` | Params: order_id: str | cancel_order |
| `POST` | `/api/consumer/orders/{order_id}/cancel-request` | `Depends(require_role('consumer'))` | `request_cancellation` | Params: order_id: str \| Body `CancelRequestCreate` (request_type: str, order_item_id: str \| None, cancel_qty_kg: float \| None, reason: str) | Submit a full or partial cancellation request for farmer/admin approval. |
| `POST` | `/api/consumer/disputes` | `Depends(require_role('consumer'))` | `submit_dispute` | Params: order_id: str = Form(...); dispute_type: str = Form('damaged'); subject: str = Form(...); description: str = Form(...); refund_requested_inr: float = Form(0.0); photo: UploadFile \| None = File(default=None) | Report damaged, missing, or incorrect produce with optional supporting photograph. |
| `POST` | `/api/consumer/orders/{order_id}/review` | `Depends(require_role('consumer'))` | `review_order` | Params: order_id: str \| Body `ReviewRequest` (rating: int, comment_en: str, comment_ta: str) | review_order |
| `GET` | `/api/consumer/harvests` | `Depends(require_role('consumer'))` | `list_upcoming_harvests` | None | list_upcoming_harvests |
| `POST` | `/api/consumer/harvests/{harvest_id}/reserve` | `Depends(require_role('consumer'))` | `reserve_harvest` | Params: harvest_id: str \| Body `HarvestReserveRequest` (quantity_kg: float) | reserve_harvest |

### Module: `backend/routes/delivery_routes.py` (8 Endpoints)

| Method | Route | Auth / RBAC | Handler | Inputs / Params & Body | Purpose / Notes |
|--------|-------|-------------|---------|------------------------|-----------------|
| `GET` | `/api/delivery/dashboard` | `Depends(require_role('delivery_partner'))` | `delivery_dashboard` | None | delivery_dashboard |
| `POST` | `/api/delivery/availability` | `Depends(require_approved_delivery_partner)` | `set_availability` | Body `AvailabilityRequest` (is_online: bool) | set_availability |
| `POST` | `/api/delivery/assignments/{assignment_id}/accept` | `Depends(require_approved_delivery_partner)` | `accept_assignment` | Params: assignment_id: str | accept_assignment |
| `POST` | `/api/delivery/assignments/{assignment_id}/reject` | `Depends(require_approved_delivery_partner)` | `reject_assignment` | Params: assignment_id: str \| Body `RejectAssignmentRequest` (reason: str) | reject_assignment |
| `POST` | `/api/delivery/assignments/{assignment_id}/confirm-pickup` | `Depends(require_approved_delivery_partner)` | `confirm_pickup` | Params: assignment_id: str | confirm_pickup |
| `POST` | `/api/delivery/assignments/{assignment_id}/location` | `Depends(require_approved_delivery_partner)` | `update_live_location` | Params: assignment_id: str \| Body `LocationUpdateRequest` (latitude: float \| None, longitude: float \| None, permission_granted: bool) | Update live GPS only after pickup confirmation AND explicit user permission. Never simulates coordinates when permission is denied or coordinates are absent. |
| `POST` | `/api/delivery/assignments/{assignment_id}/verify-otp` | `Depends(require_approved_delivery_partner)` | `verify_delivery_otp` | Params: assignment_id: str; request: Request \| Body `VerifyOtpRequest` (otp: str, parent_order_id: str \| None) | Verify customer OTP server-side before marking delivery complete. Prevents brute-force attempts, stops GPS immediately, makes farmer settlement eligible, and records delivery partner earnings. |
| `POST` | `/api/delivery/assignments/{assignment_id}/report-issue` | `Depends(require_approved_delivery_partner)` | `report_delivery_issue` | Params: assignment_id: str; issue_type: str = Form('customer_unavailable'); description: str = Form(...); photo: UploadFile \| None = File(default=None) | report_delivery_issue |

### Module: `backend/routes/demo_routes.py` (8 Endpoints)

| Method | Route | Auth / RBAC | Handler | Inputs / Params & Body | Purpose / Notes |
|--------|-------|-------------|---------|------------------------|-----------------|
| `GET` | `/api/live-demo/state` | `Public` | `live_demo_state` | None | Fetch complete shared interactive demo state (products, orders, notifications). |
| `POST` | `/api/live-demo/upload-image` | `Public` | `live_demo_upload_image` | Params: file: UploadFile = File(...) | Upload a validated produce image for use inside the Farmer Demo only. |
| `POST` | `/api/live-demo/products` | `Public` | `live_demo_add_product` | Body `DemoProductCreateIn` (name: str, category: str, price_per_kg: float, available_stock_kg: float, description: str, image_url: str \| None, farmer_name: str \| None, farm_name: str \| None) | Publish a new vegetable or fruit product in the Farmer Demo catalog. |
| `POST` | `/api/live-demo/orders` | `Public` | `live_demo_place_order` | Body `DemoOrderCreateIn` (items: list[DemoOrderItemIn], customer_name: str, customer_phone: str, delivery_area: str, delivery_address: str, notes: str) | Place a demo order from Customer Demo (no real money or production DB touched). |
| `PATCH` | `/api/live-demo/orders/{order_id}/farmer-status` | `Public` | `live_demo_farmer_update_order` | Params: order_id: str \| Body `FarmerDemoOrderStatusIn` (status: Literal['Accepted', 'Rejected', 'Packed'], note: str) | Farmer Demo accepts, rejects, or marks accepted demo orders as Packed. |
| `PATCH` | `/api/live-demo/orders/{order_id}/delivery-status` | `Public` | `live_demo_delivery_update_order` | Params: order_id: str \| Body `DeliveryDemoOrderStatusIn` (status: Literal['Assigned', 'Picked Up', 'Out for Delivery', 'Delivered'], partner_name: str \| None, note: str) | Delivery Boy Demo accepts Packed orders and updates Assigned -> Picked Up -> Out for Delivery -> Delivered. |
| `POST` | `/api/live-demo/voice/parse` | `Public` | `live_demo_parse_voice` | Body `DemoVoiceParseIn` (transcript: str, language: Literal['ta-IN', 'en-IN', 'ta', 'en']) | Stateless voice transcript extraction for Farmer Demo confirmation preview. Never stores audio. |
| `POST` | `/api/live-demo/reset` | `Public` | `live_demo_reset` | None | Reset ONLY isolated live demo data cleanly. |

### Module: `backend/routes/farmer_routes.py` (29 Endpoints)

| Method | Route | Auth / RBAC | Handler | Inputs / Params & Body | Purpose / Notes |
|--------|-------|-------------|---------|------------------------|-----------------|
| `GET` | `/api/farmer/dashboard` | `Depends(require_role('farmer'))` | `farmer_dashboard` | None | farmer_dashboard |
| `POST` | `/api/farmer/voice/transcribe` | `Depends(require_role('farmer'))` | `voice_transcribe_audio` | Params: audio: UploadFile = File(...); language: str = Form('ta') | Server-side audio transcription when Whisper/Gemini keys exist; fails transparently otherwise. |
| `POST` | `/api/farmer/voice/parse` | `Depends(require_role('farmer'))` | `voice_parse` | Body `VoiceParseRequest` (transcript: str, language: str) | voice_parse |
| `POST` | `/api/farmer/voice/followup` | `Depends(require_role('farmer'))` | `voice_followup` | Body `VoiceFollowupRequest` (interaction_id: str, product_slug: str \| None, quantity_kg: float \| None, unit: str \| None, price_per_kg: float \| None, harvest_date: str \| None, location: str \| None) | voice_followup |
| `POST` | `/api/farmer/voice/confirm` | `Depends(require_role('farmer'))` | `voice_confirm` | Body `VoiceConfirmRequest` (interaction_id: str, confirm: bool, override_product_slug: str \| None, override_price_per_kg: float \| None, override_quantity_kg: float \| None, override_unit: str \| None, harvest_date: str \| None, available_until: str \| None, pickup_available: bool, delivery_available: bool, quality_grade: str \| None, quality_notes: str \| None) | Publish voice-extracted produce into the unified inventory system ONLY after farmer confirmation. |
| `POST` | `/api/farmer/listings` | `Depends(require_approved_farmer)` | `create_manual_listing` | Body `ManualListingRequest` (product_slug: str, title_en: str, title_ta: str, quantity_kg: float, unit: str, price_per_kg: float, min_order_kg: float, max_order_kg: float \| None, harvest_date: str \| None, available_from: str \| None, available_until: str \| None, pickup_available: bool, delivery_available: bool, description_ta: str, description_en: str) | create_manual_listing |
| `POST` | `/api/farmer/listings/{listing_id}/photo` | `Depends(require_approved_farmer)` | `upload_listing_photo` | Params: listing_id: str; file: UploadFile = File(...) | upload_listing_photo |
| `PATCH` | `/api/farmer/listings/{listing_id}` | `Depends(require_approved_farmer)` | `update_listing` | Params: listing_id: str \| Body `UpdateListingRequest` (price_per_kg: float \| None, available_qty_kg: float \| None, min_order_kg: float \| None, max_order_kg: float \| None, harvest_date: str \| None, available_until: str \| None, pickup_available: bool \| None, delivery_available: bool \| None, status: str \| None, description_ta: str \| None, description_en: str \| None) | update_listing |
| `DELETE` | `/api/farmer/listings/{listing_id}` | `Depends(require_approved_farmer)` | `delete_listing` | Params: listing_id: str | delete_listing |
| `POST` | `/api/farmer/listings/{listing_id}/surplus-action` | `Depends(require_approved_farmer)` | `surplus_action` | Params: listing_id: str \| Body `SurplusActionRequest` (action: str, discount_pct: float) | surplus_action |
| `POST` | `/api/farmer/quality-inspect` | `Depends(require_approved_farmer)` | `quality_inspect` | Params: file: UploadFile \| None = File(default=None); sample_type: str \| None = None; listing_id: str \| None = None | quality_inspect |
| `GET` | `/api/farmer/payout-account` | `Depends(require_role('farmer'))` | `get_payout_account` | None | get_payout_account |
| `POST` | `/api/farmer/payout-account` | `Depends(require_role('farmer'))` | `save_payout_account` | Body `PayoutAccountRequest` (account_holder_name: str, bank_name: str, account_number: str, ifsc_code: str, upi_id: str) | save_payout_account |
| `GET` | `/api/farmer/settlements` | `Depends(require_role('farmer'))` | `list_farmer_settlements` | None | list_farmer_settlements |
| `GET` | `/api/farmer/income` | `Depends(require_role('farmer'))` | `income_analytics` | None | income_analytics |
| `POST` | `/api/farmer/expenses` | `Depends(require_approved_farmer)` | `add_expense` | Body `ExpenseRequest` (category: str, amount_inr: float, description_ta: str, description_en: str, expense_date: str \| None) | add_expense |
| `GET` | `/api/farmer/harvests` | `Depends(require_role('farmer'))` | `get_harvest_plans` | None | get_harvest_plans |
| `POST` | `/api/farmer/harvests` | `Depends(require_approved_farmer)` | `create_harvest_plan` | Body `HarvestPlanRequest` (product_slug: str, expected_harvest_date: str, estimated_qty_kg: float, expected_price_per_kg: float, notes_ta: str, notes_en: str) | create_harvest_plan |
| `POST` | `/api/farmer/harvests/{harvest_id}/convert` | `Depends(require_approved_farmer)` | `convert_harvest_to_listing` | Params: harvest_id: str | convert_harvest_to_listing |
| `POST` | `/api/farmer/orders/{order_id}/accept` | `Depends(require_approved_farmer)` | `accept_suborder` | Params: order_id: str | accept_suborder |
| `POST` | `/api/farmer/orders/{order_id}/reject` | `Depends(require_approved_farmer)` | `reject_suborder` | Params: order_id: str \| Body `OrderDecisionRequest` (reason: str) | reject_suborder |
| `POST` | `/api/farmer/orders/{order_id}/status` | `Depends(require_approved_farmer)` | `update_order_status` | Params: order_id: str \| Body `OrderStatusUpdate` (status: str) | update_order_status |
| `POST` | `/api/farmer/cancellations/{cancel_id}/respond` | `Depends(require_approved_farmer)` | `respond_to_cancellation` | Params: cancel_id: str \| Body `CancellationRespondRequest` (approve: bool, farmer_note: str) | respond_to_cancellation |
| `POST` | `/api/farmer/disputes/{ticket_id}/respond` | `Depends(require_approved_farmer)` | `respond_to_dispute` | Params: ticket_id: str \| Body `DisputeRespondRequest` (farmer_response: str) | respond_to_dispute |
| `POST` | `/api/farmer/group-orders/{group_id}/dispatch` | `Depends(require_approved_farmer)` | `dispatch_group_order` | Params: group_id: str | dispatch_group_order |
| `GET` | `/api/farmer/route-optimize` | `Depends(require_role('farmer'))` | `get_optimized_route` | Params: group_order_id: str \| None = None | get_optimized_route |
| `GET` | `/api/farmer/reports/daily` | `Depends(require_role('farmer'))` | `farmer_daily_report` | Params: report_date: str \| None = None | farmer_daily_report |
| `GET` | `/api/farmer/reports/daily/export` | `Depends(require_role('farmer'))` | `farmer_daily_report_export` | Params: format: str = 'xlsx'; report_date: str \| None = None | farmer_daily_report_export |
| `POST` | `/api/farmer/tts` | `Depends(require_role('farmer', 'consumer', 'delivery_partner', 'admin'))` | `text_to_speech` | Body `TTSRequest` (text: str, lang: str) | text_to_speech |

### Module: `backend/routes/payment_routes.py` (6 Endpoints)

| Method | Route | Auth / RBAC | Handler | Inputs / Params & Body | Purpose / Notes |
|--------|-------|-------------|---------|------------------------|-----------------|
| `GET` | `/api/payments/gateway-status` | `Public` | `gateway_status` | None | gateway_status |
| `POST` | `/api/payments/farmer-registration/initiate` | `Depends(require_role('farmer'))` | `initiate_farmer_registration_fee` | None | initiate_farmer_registration_fee |
| `POST` | `/api/payments/sandbox/sign-test-payment` | `Depends(require_role('farmer', 'consumer'))` | `sandbox_sign_test_payment` | Body `SandboxSimulateSignRequest` (payment_transaction_id: str, gateway_order_id: str) | Development-only Sandbox Gateway Simulator helper: simulates user completing sandbox payment and generates the server-signed gateway_payment_id + HMAC signature so verification routes can validate it identically to live Razorpay callbacks. |
| `POST` | `/api/payments/farmer-registration/verify` | `Depends(require_role('farmer'))` | `verify_farmer_registration_fee` | Body `FarmerRegVerifyRequest` (payment_transaction_id: str, gateway_order_id: str, gateway_payment_id: str, gateway_signature: str) | verify_farmer_registration_fee |
| `POST` | `/api/payments/orders/verify` | `Depends(require_role('consumer'))` | `verify_order_payment` | Body `OrderPaymentVerifyRequest` (parent_order_id: str, payment_transaction_id: str, gateway_order_id: str, gateway_payment_id: str, gateway_signature: str) | Verify gateway payment signature (and fetch live Razorpay payment when live) before capturing order. |
| `POST` | `/api/payments/webhook` | `Public` | `payment_webhook` | Params: request: Request; x_razorpay_signature: str \| None = Header(default=None); x_uzhavan_signature: str \| None = Header(default=None) | Idempotent signed server-side webhook handler for payment capture/failure events. |

### Module: `backend/routes/shared_routes.py` (12 Endpoints)

| Method | Route | Auth / RBAC | Handler | Inputs / Params & Body | Purpose / Notes |
|--------|-------|-------------|---------|------------------------|-----------------|
| `GET` | `/api/health` | `Public` | `health_check` | None | health_check |
| `GET` | `/api/products` | `Public` | `list_products` | None | list_products |
| `GET` | `/api/marketplace-preview` | `Public` | `marketplace_preview` | None | Public read-only showcase of verified active produce for the homepage before login. |
| `GET` | `/api/price-recommend/{product_slug}` | `Public` | `price_recommend_endpoint` | Params: product_slug: str; district: str = 'Chennai' | price_recommend_endpoint |
| `GET` | `/api/notifications` | `Depends(get_current_user)` | `my_notifications` | None | my_notifications |
| `POST` | `/api/notifications/{notif_id}/read` | `Depends(get_current_user)` | `mark_notification_read` | Params: notif_id: str | mark_notification_read |
| `POST` | `/api/support/ask` | `Depends(get_current_user)` | `support_ask` | Params: request: Request \| Body `SupportAskRequest` (question: str) | support_ask |
| `GET` | `/api/support/tickets` | `Depends(get_current_user)` | `my_tickets` | None | my_tickets |
| `POST` | `/api/support/tickets` | `Depends(get_current_user)` | `create_ticket` | Body `SupportTicketCreate` (subject: str, description: str, category: str, order_id: str \| None) | create_ticket |
| `POST` | `/api/telephony/missed-call` | `Depends(_require_telephony_access)` | `missed_call_ivr` | Body `MissedCallRequest` (farmer_phone: str, spoken_tamil: str) | Feature #16: Missed-Call & Voice Ordering IVR flow (Test-Mode Telephony Simulator). Farmer gives a missed call -> system calls back -> captures Tamil speech -> asks DTMF 1 to confirm. |
| `POST` | `/api/telephony/ivr-confirm` | `Depends(_require_telephony_access)` | `missed_call_ivr_confirm` | Body `IvrConfirmRequest` (interaction_id: str, dtmf_digit: str) | missed_call_ivr_confirm |
| `POST` | `/api/demo/reset` | `Public` | `public_demo_reset` | None | Resets database to clean pre-demo state in development mode only. |

---

## 6. AI & Multilingual Voice Assistant Architecture

UzhavanConnect contains **two voice/AI flows**:
1. **Production Farmer Voice Assistant (`farmerDashboard.js` + `backend/routes/farmer_routes.py`):** Verified farmers can speak live via browser Web Speech API OR record audio (`MediaRecorder`) uploaded to `/api/farmer/voice/transcribe` (OpenAI Whisper `whisper-1` -> Gemini 2.0 Flash fallback -> HTTP `503` if keys missing). Drafts persist in `voice_interactions` until farmer confirms (`POST /api/farmer/voice/confirm`).
2. **Live Demo Farmer Voice Assistant (`demoPortal.js` + `POST /api/live-demo/voice/parse`):** Works without login in Farmer Demo (`ta-IN` Tamil and `en-IN` English), captures speech via browser `SpeechRecognition` / `webkitSpeechRecognition` or manual fallback, extracts product details server-side cleanly without storing raw audio or publishing automatically, lets the farmer edit fields in `#demo-voice-confirm-card`, publishes only on **Confirm & Add Product**, and speaks confirmation via `window.speechSynthesis`.

```mermaid
sequenceDiagram
    participant Farmer
    participant Browser as Browser Mic & SpeechRecognition (ta-IN / en-IN)
    participant FE as demoPortal.js / farmerDashboard.js
    participant API as FastAPI Voice Parser (tamil_nlp.py + demo_routes.py)
    participant TTS as edge-tts / window.speechSynthesis
    Farmer->>Browser: Speaks '20 கிலோ தக்காளி, கிலோ 30 ரூபாய்' or English command
    Browser-->>FE: Live transcript text (no raw audio stored in Live Demo)
    FE->>API: POST /api/live-demo/voice/parse (or /api/farmer/voice/parse)
    API-->>FE: Extracted Name, Category, Stock kg, Price ₹/kg (Never auto-published)
    FE->>TTS: Speaks 'உங்கள் பொருள் விவரங்கள் பெறப்பட்டுள்ளன' / English prompt
    Farmer->>FE: Reviews/edits preview & clicks 'Confirm & Add Product'
    FE->>API: POST /api/live-demo/products (or /api/farmer/voice/confirm)
    API-->>FE: Product live in Marketplace + Spoken Success Confirmation
```

### AI Subsystems Summary (`backend/ai/`)
- **`tamil_nlp.py`:** Glossary across 12 canonical Tamil/Tanglish/English crops, unit/number-word normalization, optional `gemini-2.0-flash` JSON extraction, dictionary phrase translator (`translate_tamil_to_english`, `translate_english_to_tamil`), OpenAI Whisper / Gemini audio transcription, and `edge-tts` MP3 synthesis cached under `frontend/static/audio/`.
- **`pricing_demand.py`:** Mandi price percentiles (`numpy`) + per-product `scikit-learn` `GradientBoostingRegressor` 7-day forecast + farmer profit/expense analytics.
- **`logistics.py`:** Haversine km matching, 2-hour Economy Group Delivery clustering (`target_min_kg = 10.0`), multi-mode quotes (`express`, `economy_group`, `farm_pickup`), and 2-opt TSP route optimizer.
- **`quality_cv.py`:** Pillow + OpenCV HSV dark-spot blemish %, vibrancy, and Laplacian sharpness grading (`Grade A`/`B`/`C`) with non-certification disclaimer.
- **`support_agent.py`:** SQLite-grounded bilingual Q&A across all 4 roles (never hallucinates order statuses, balances, or OTPs).

---

## 7. Security & Authentication

- **Password Hashing:** PBKDF2-HMAC-SHA256 (`120,000` iterations, 16-byte random salt per user) verified with `hmac.compare_digest` (`backend/auth.py`).
- **Tokens & Sessions:** Custom stateless HS256 JWT (`create_access_token`, 24-hour TTL by default) validated via `Authorization: Bearer` header.
- **RBAC & Approval Gates:** `require_role(...)` restricts role endpoints; `require_approved_farmer` checks `is_verified`, `approval_status=='approved'`, and `registration_fee_paid`; `require_approved_delivery_partner` enforces Admin approval.
- **Live Demo Isolation:** `/api/live-demo/*` operates strictly on the 4 `live_demo_*` tables; Admin card opens `#signin` requiring real credentials; `/api/auth/demo-login` and `/api/demo/reset` return HTTP `403` when `UZHAVAN_ENV=production`.
- **Data & Payment Security:** Fernet (`v2$`) encryption at rest for farmer payout bank/UPI secrets (`backend/security.py`); HMAC-SHA256 gateway & webhook verification; 6-digit random delivery OTP stored hashed (`hash_otp`); idempotency keys preventing duplicate charges; startup validation (`validate_production_settings`) fails fast if secrets < 32 chars, placeholders, or `ALLOWED_ORIGINS` = `*` in production.
- **Upload Security:** `save_validated_image()` rejects SVG/HTML headers/MIME types, enforces a 5 MB cap, decodes image bytes with Pillow (`JPEG`/`PNG`/`WEBP` only), and writes randomized filenames.
- **Security Headers & Rate Limits:** `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy`, and in-memory + SQLite sliding-window rate limiting on login/register/checkout/support/telephony routes.

---

## 8. Deployment & Hosting Configuration

- **Docker (`Dockerfile`):** Base image `python:3.12-slim`, installs `requirements.txt`, exposes port `8080`, defaults `HOST=0.0.0.0`, `PORT=8080`, `UZHAVAN_DB_PATH=/tmp/uzhavanconnect.db`, `UZHAVAN_UPLOAD_DIR=/tmp/uploads`, and starts via `CMD ["python", "run.py"]`.
- **Render Free Blueprint (`render.yaml`):** `runtime: docker`, `plan: free`, `autoDeploy: false`, `healthCheckPath: /api/health`, sets `UZHAVAN_ENV=production`, `PAYMENT_TEST_MODE_ONLY=true`, `/tmp` database & upload paths (ephemeral on Render Free), auto-generated `UZHAVAN_SECRET_KEY` and `UZHAVAN_PAYOUT_KEY`, and manual secret placeholders for `ALLOWED_ORIGINS`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, and optional AI/Razorpay keys.
- **Firebase Hosting (`firebase.json`):** Optional static frontend hosting setup rewriting `/api/**`, `/static/audio/**`, and `/uploads/**` to Cloud Run service `uzhavanconnect-api` in `asia-south1`, plus matching cache and permissions headers.
- **Important Operational Note:** On Render Free Tier without an attached persistent disk, `/tmp/uzhavanconnect.db` and `/tmp/uploads` reset whenever the container restarts or sleeps; `seed_database(force=False)` and `ensure_demo_seeded()` re-initialize schema automatically on startup.

---

## 10. End-to-End Platform Workflow

```mermaid
flowchart LR
    S1["1-3. Farmer Registers, Pays ₹50, Gets Admin Approval & Publishes Produce"] --> S2["4-6. Customer Browses, Filters & Places Centralized Multi-Farmer Order"]
    S2 --> S3["7. Order Splits by Farmer, Reserves Stock & Verifies Payment + OTP Generated"]
    S3 --> S4["8-9. Farmer Packs -> Delivery Partner Accepts, Shares GPS & Delivers via 6-Digit OTP"]
    S4 --> S5["10-12. Customer Tracks Delivery; Admin Audits Ledger, Settlements & Exports Daily .xlsx"]
```

1. **Farmer Registers (`POST /api/auth/register`):** Creates `users` + `farmer_profiles` (`pending`).
2. **Farmer Onboarding & Admin Approval:** Farmer completes ₹50 registration payment (`/api/payments/farmer-registration/initiate` + `verify`), and Admin approves via `/api/admin/farmers/{id}/verify`. *(In Interactive Demo `#demo/farmer`, visitors skip steps 1–2 without login.)*
3. **Farmer Adds Produce (`POST /api/farmer/listings` or Voice Flow):** Sets price (`price_recommend`), uploads photo (`quality-inspect`), or speaks Tamil/English command and confirms draft.
4. **Customer Registers & Logs In (`role='consumer'`):** Immediately active.
5. **Customer Browses & Filters (`GET /api/consumer/marketplace`):** Filters by category, price, locality, or Haversine distance; adds multi-farmer items to cart.
6. **Customer Places Order (`POST /api/consumer/orders`):** Chooses `express`, `economy_group` (2h grouping hub), or `farm_pickup`; server atomically reserves stock and generates payment gateway order.
7. **Order & Payment Verification (`POST /api/payments/orders/verify`):** Confirms HMAC payment signature, marks `parent_orders` captured, generates 6-digit delivery OTP, and computes 5% commission (`farmer_settlements`). *(Note: Live Demo places orders directly without payment collection.)*
8. **Delivery Assignment:** Admin assigns partner (`POST /api/admin/deliveries/{id}/assign`) or approved Delivery Partner accepts available `unassigned` assignment (`POST /api/delivery/assignments/{id}/accept`).
9. **Delivery Status Progression:** Delivery partner confirms pickup (`confirm-pickup`), sends GPS coordinates (`location`), and enters Customer's 6-digit OTP (`verify-otp`) to mark `delivered`.
10. **Customer Tracks Order:** Customer views live status & OTP in `My Orders`; in `#demo/customer`, the Premium Blue & White 7-stage tracker displays visual progress & timestamps.
11. **Admin Monitors Marketplace:** Reviews KPIs, `GradientBoostingRegressor` demand forecasts, finance holds/settlements, cancellations, disputes, and `audit_logs`.
12. **Admin Generates Daily Reports:** Views `/api/admin/reports/daily` and downloads real multi-sheet `.xlsx` or `.csv` reports (`build_xlsx_bytes`).

---

## 11. Project Folder & File Structure

| Path | Role / Responsibility |
|------|-----------------------|
| `run.py` | Production/dev entrypoint starting Uvicorn on HOST:PORT. |
| `Dockerfile, render.yaml, .dockerignore` | Container build & Render Free Tier Docker deployment config. |
| `firebase.json` | Optional Firebase Hosting static + Cloud Run proxy rewrites. |
| `requirements.txt, requirements-dev.txt` | Runtime Python dependencies and dev test/lint dependencies. |
| `.env.example, .gitignore` | Safe environment variable template and Git exclusion rules for secrets/DB/uploads. |
| `backend/main.py` | FastAPI app instance, lifespan startup checks/seeding, security headers, CORS, GZip, routers, static mounts. |
| `backend/config.py` | Environment loader and strict production configuration validator. |
| `backend/database.py, backend/schema.sql` | SQLite 3 WAL engine, transaction/backup helpers, and 40-table DDL schema. |
| `backend/seed.py` | Idempotent schema bootstrap + demo/reference seed generator. |
| `backend/demo_store.py` | Isolated seed & reset helpers for the 4 live_demo_* interactive showcase tables. |
| `backend/auth.py, backend/security.py, backend/rate_limit.py` | PBKDF2 passwords, HS256 JWTs, RBAC guards, Fernet v2$ encryption, OTP HMAC, rate limiter. |
| `backend/payments.py` | Razorpay REST integration, Sandbox HMAC signing, webhook verifier, 5% commission & settlement ledger. |
| `backend/reports.py` | Daily operational/financial aggregation and pure-Python OOXML .xlsx / CSV export builder. |
| `backend/uploads.py` | Validated JPG/PNG/WEBP image upload guard using Pillow decode + size/MIME checks. |
| `backend/assets_gen.py` | SVG/JPG produce visual & sample asset generator. |
| `backend/ai/tamil_nlp.py` | Tamil/English glossary NLP, optional Gemini/Whisper STT, bilingual translator, edge-tts MP3 engine. |
| `backend/ai/pricing_demand.py` | NumPy price range advisor & scikit-learn GradientBoostingRegressor 7-day demand forecast. |
| `backend/ai/logistics.py` | Haversine radius matching, 2-hour group order bundling, delivery fee quoting & 2-opt TSP routes. |
| `backend/ai/quality_cv.py` | OpenCV + Pillow visual produce grading (blemish %, vibrancy, Laplacian sharpness). |
| `backend/ai/support_agent.py` | SQLite-grounded bilingual customer/farmer/partner/admin support helper. |
| `backend/routes/*.py (8 files)` | 108 REST endpoints split across auth, farmer, consumer, delivery, payment, admin, shared, and demo. |
| `frontend/index.html, manifest.webmanifest, sw.js` | SPA root document, PWA manifest, and service worker app-shell cache. |
| `frontend/static/css/app.css` | Responsive light SaaS theme, mobile rules, Voice Assistant & Blue Order Tracker styles. |
| `frontend/static/js/app.js, api.js, i18n.js` | SPA router, API client, JWT/TTS helpers, and full Tamil/English translation strings. |
| `frontend/static/js/consumerDashboard.js, farmerDashboard.js, deliveryDashboard.js, adminDashboard.js` | Lazy-loaded dashboards for the 4 authenticated marketplace roles. |
| `frontend/static/js/demoPortal.js` | Interactive Live Demo workspace (Farmer Voice Assistant + Customer Premium Tracker + Delivery Demo). |
| `frontend/static/js/charts.js, supportWidget.js` | Custom SVG charts/route map renderer and floating bilingual AI support modal. |
| `frontend/static/images/*, frontend/static/audio/*` | Produce photos, SVG icons, PWA icons, and pre-cached Tamil edge-tts MP3 clips. |
| `tests/test_uzhavanconnect.py, tests/playwright_mobile_verify.py` | Comprehensive API/security/DB/payment test suite & 3-viewport Playwright mobile suite. |
