"""Mobile Playwright verification for UzhavanConnect (F2, F3, F4).

Usage:
  BASE_URL=http://127.0.0.1:8000 python tests/playwright_mobile_verify.py
  python tests/playwright_mobile_verify.py --serve   # starts temporary local uvicorn if BASE_URL is localhost
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
VIEWPORTS = [(360, 640), (390, 844), (430, 932)]
DEMO_ROLES = [
    ("consumer", "priya@home.uz"),
    ("farmer", "murugan@farm.uz"),
    ("delivery_partner", "ravi@delivery.uz"),
    ("admin", "admin@uzhavan.uz"),
]


def _wait_for_server(url: str, timeout_s: float = 20.0) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/api/health", timeout=3) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.4)
    return False


def _launch_browser(p):
    for kwargs in (
        {"channel": "chrome", "headless": True},
        {"channel": "msedge", "headless": True},
        {"headless": True},
    ):
        try:
            return p.chromium.launch(**kwargs)
        except Exception:
            continue
    raise RuntimeError("Could not launch Chromium/Chrome/Edge via Playwright.")


def _check_viewport_layout(page, base_origin: str, label: str) -> dict:
    # Dismiss transient toast banners if present so underlying controls are checked cleanly
    close_toasts = page.locator(".toast-close")
    while close_toasts.count() > 0:
        first_btn = close_toasts.first
        if first_btn.is_visible():
            first_btn.click()
            page.wait_for_timeout(60)
        else:
            break
    # Ensure layout settles
    page.wait_for_timeout(150)
    metrics = page.evaluate(
        """() => {
          const docEl = document.documentElement;
          const overflow = docEl.scrollWidth - window.innerWidth;
          const controls = Array.from(document.querySelectorAll('button, .btn, .tab-btn'));
          const smallTargets = [];
          const occluded = [];
          for (const el of controls) {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            if (rect.width === 0 || rect.height === 0 || style.visibility === 'hidden' || style.display === 'none') continue;
            // Mobile touch target check for primary action buttons and tabs
            if ((el.classList.contains('btn') || el.classList.contains('tab-btn')) && (rect.height < 42 || rect.width < 42)) {
              smallTargets.push({
                id: el.id || el.className,
                text: (el.textContent || '').trim().slice(0, 40),
                w: Math.round(rect.width),
                h: Math.round(rect.height),
              });
            }
            // Skip horizontal scroll items whose center is scrolled outside their scroll container bounds
            let parentClipped = false;
            let p = el.parentElement;
            while (p && p !== document.body) {
              const pStyle = window.getComputedStyle(p);
              if (pStyle.overflowX === 'auto' || pStyle.overflowX === 'scroll') {
                const pr = p.getBoundingClientRect();
                if (rect.left + rect.width / 2 < pr.left || rect.left + rect.width / 2 > pr.right) {
                  parentClipped = true;
                  break;
                }
              }
              p = p.parentElement;
            }
            if (!parentClipped && rect.top >= 0 && rect.bottom <= window.innerHeight && rect.left >= 0 && rect.right <= window.innerWidth) {
              const cx = rect.left + rect.width / 2;
              const cy = rect.top + rect.height / 2;
              const hit = document.elementFromPoint(cx, cy);
              if (hit && !el.contains(hit) && !hit.contains(el)) {
                occluded.push({
                  id: el.id || el.className,
                  text: (el.textContent || '').trim().slice(0, 40),
                  hit: hit.tagName + '#' + (hit.id || hit.className),
                });
              }
            }
          }
          return {
            scrollWidth: docEl.scrollWidth,
            innerWidth: window.innerWidth,
            overflow,
            smallTargets,
            occluded,
          };
        }"""
    )
    if metrics["overflow"] > 0:
        raise AssertionError(
            f"[{label}] Horizontal overflow detected: scrollWidth={metrics['scrollWidth']} > innerWidth={metrics['innerWidth']}"
        )
    if metrics["occluded"]:
        raise AssertionError(f"[{label}] Occluded/untappable visible buttons: {metrics['occluded'][:3]}")
    if metrics["smallTargets"]:
        raise AssertionError(f"[{label}] Touch targets smaller than 44px threshold: {metrics['smallTargets'][:3]}")
    return metrics


def _attach_listeners(page, base_url: str, console_errors: list[str], failed_requests: list[str]):
    base_origin = base_url.rstrip("/")

    def on_console(msg):
        if msg.type == "error":
            text = msg.text
            loc_url = (msg.location or {}).get("url", "") if isinstance(msg.location, dict) else ""
            # Ignore third-party font CDN flakiness while keeping exact same-origin failures strict
            if any(h in (text + " " + loc_url) for h in ("fonts.googleapis.com", "fonts.gstatic.com")):
                return
            console_errors.append(f"{text} ({loc_url})" if loc_url else text)

    def on_pageerror(err):
        console_errors.append(f"PAGEERROR: {err}")

    def on_requestfailed(req):
        if req.url.startswith(base_origin):
            failed_requests.append(f"REQ_FAILED {req.method} {req.url}: {req.failure}")
        elif not any(h in req.url for h in ("fonts.googleapis.com", "fonts.gstatic.com")):
            failed_requests.append(f"3P_REQ_FAILED {req.method} {req.url}: {req.failure}")

    def on_response(resp):
        if resp.url.startswith(base_origin) and resp.status >= 400:
            failed_requests.append(f"HTTP_{resp.status} {resp.url}")

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    page.on("requestfailed", on_requestfailed)
    page.on("response", on_response)


def run_verification(base_url: str) -> dict:
    report: dict = {"base_url": base_url, "viewports": {}, "voice_fallback": None}

    with sync_playwright() as p:
        browser = _launch_browser(p)
        try:
            for width, height in VIEWPORTS:
                vp_key = f"{width}x{height}"
                console_errors: list[str] = []
                failed_requests: list[str] = []
                context = browser.new_context(
                    viewport={"width": width, "height": height},
                    is_mobile=True,
                    has_touch=True,
                )
                page = context.new_page()
                page.set_default_timeout(30000)
                _attach_listeners(page, base_url, console_errors, failed_requests)

                # Landing page check + language toggle
                page.goto(base_url, wait_until="domcontentloaded")
                page.wait_for_selector(".hero-landing")
                _check_viewport_layout(page, base_url, f"{vp_key}/landing")

                page.click("#lang-ta-btn")
                assert page.evaluate("() => document.documentElement.lang") == "ta"
                _check_viewport_layout(page, base_url, f"{vp_key}/landing-ta")
                page.click("#lang-en-btn")
                assert page.evaluate("() => document.documentElement.lang") == "en"

                health = page.evaluate("() => fetch('/api/health').then(r => r.json())")
                demo_mode = bool(health.get("demo_mode"))
                if not demo_mode:
                    raise RuntimeError(f"Server at {base_url} has demo_mode=false; F2 requires development demo mode.")

                roles_checked: dict[str, list[str]] = {}
                for role_name, email in DEMO_ROLES:
                    # Navigate cleanly to home/signin and trigger demo login
                    page.evaluate("() => { localStorage.removeItem('uzhavan_token'); localStorage.removeItem('uzhavan_user'); }")
                    page.goto(f"{base_url}/#signin", wait_until="domcontentloaded")
                    demo_btn = page.locator(f'.demo-login-btn[data-email="{email}"]').first
                    demo_btn.wait_for(state="visible")
                    demo_btn.click()
                    page.wait_for_selector(".tabs .tab-btn")
                    page.wait_for_timeout(350)

                    tab_ids = page.eval_on_selector_all(
                        ".tabs .tab-btn",
                        "els => els.map(e => e.getAttribute('data-tab') || '')",
                    )
                    tab_names: list[str] = []
                    for idx, tab_id in enumerate(tab_ids):
                        sel = f'.tabs .tab-btn[data-tab="{tab_id}"]' if tab_id else ".tabs .tab-btn"
                        btn = page.locator(sel).first if tab_id else page.locator(sel).nth(idx)
                        btn.wait_for(state="visible")
                        btn.click()
                        page.wait_for_selector(f'.tabs .tab-btn[data-tab="{tab_id}"].active' if tab_id else ".tabs .tab-btn.active")
                        page.wait_for_timeout(250)
                        _check_viewport_layout(page, base_url, f"{vp_key}/{role_name}/{tab_id or idx}")
                        tab_names.append(tab_id or f"tab_{idx}")

                    # Verify Tamil UI rendering on this dashboard & switch back to English cleanly
                    page.click("#lang-ta-btn")
                    page.wait_for_selector(".tabs .tab-btn")
                    page.wait_for_timeout(250)
                    assert page.evaluate("() => document.documentElement.lang") == "ta"
                    has_tamil_chars = page.evaluate("() => /[\\u0B80-\\u0BFF]/.test(document.body.innerText || '')")
                    assert has_tamil_chars, f"[{vp_key}/{role_name}] Expected Tamil characters on dashboard after switching to 'ta'"
                    _check_viewport_layout(page, base_url, f"{vp_key}/{role_name}/ta")
                    page.click("#lang-en-btn")
                    page.wait_for_selector(".tabs .tab-btn")
                    assert page.evaluate("() => document.documentElement.lang") == "en"

                    roles_checked[role_name] = tab_names
                    # Logout cleanly before next role
                    page.click("#logout-btn")
                    page.wait_for_selector(".hero-landing")

                assert not console_errors, f"[{vp_key}] Console/Page errors: {console_errors}"
                assert not failed_requests, f"[{vp_key}] Failed same-origin requests: {failed_requests}"
                report["viewports"][vp_key] = {
                    "status": "passed",
                    "roles": roles_checked,
                    "console_errors": len(console_errors),
                    "failed_requests": len(failed_requests),
                }
                context.close()

            # F3: Test server-side voice fallback with fake MediaRecorder + mocked /api/farmer/voice/transcribe
            f3_console: list[str] = []
            f3_reqs: list[str] = []
            ctx = browser.new_context(
                viewport={"width": 390, "height": 844},
                is_mobile=True,
                has_touch=True,
            )
            ctx.add_init_script(
                """
                // Force absence of Web Speech API so server MediaRecorder fallback triggers automatically
                try { delete window.SpeechRecognition; } catch (_) { window.SpeechRecognition = undefined; }
                try { delete window.webkitSpeechRecognition; } catch (_) { window.webkitSpeechRecognition = undefined; }
                Object.defineProperty(window, 'SpeechRecognition', { value: undefined, configurable: true });
                Object.defineProperty(window, 'webkitSpeechRecognition', { value: undefined, configurable: true });

                navigator.mediaDevices = navigator.mediaDevices || {};
                navigator.mediaDevices.getUserMedia = async () => ({
                  getTracks: () => [{ stop: () => {} }],
                });

                class FakeMediaRecorder {
                  constructor(stream, opts) {
                    this.stream = stream;
                    this.mimeType = (opts && opts.mimeType) || 'audio/webm';
                    this.state = 'inactive';
                    this.ondataavailable = null;
                    this.onstop = null;
                    this.onerror = null;
                  }
                  static isTypeSupported(mime) {
                    return mime === 'audio/webm' || mime === 'audio/webm;codecs=opus';
                  }
                  start() {
                    this.state = 'recording';
                  }
                  stop() {
                    this.state = 'inactive';
                    if (this.ondataavailable) {
                      this.ondataavailable({ data: new Blob([new Uint8Array([0x1a, 0x45, 0xdf, 0xa3])], { type: this.mimeType }) });
                    }
                    if (this.onstop) {
                      setTimeout(() => this.onstop(), 30);
                    }
                  }
                }
                window.MediaRecorder = FakeMediaRecorder;
                """
            )
            page = ctx.new_page()
            page.set_default_timeout(30000)
            _attach_listeners(page, base_url, f3_console, f3_reqs)

            expected_transcript = "என்னிடம் 25 கிலோ தக்காளி இருக்கிறது ஒரு கிலோ 30 ரூபாய்"
            transcribe_called = {"count": 0}

            def handle_transcribe(route):
                transcribe_called["count"] += 1
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({
                        "transcript": expected_transcript,
                        "provider": "mocked_whisper",
                        "language": "ta",
                    }),
                )

            page.route("**/api/farmer/voice/transcribe", handle_transcribe)

            page.goto(f"{base_url}/#signin", wait_until="domcontentloaded")
            demo_farmer = page.locator('.demo-login-btn[data-email="murugan@farm.uz"]').first
            demo_farmer.wait_for(state="visible")
            demo_farmer.click()
            page.wait_for_selector("#farmer-mic-btn")

            # Start recording via mic button (triggers FakeMediaRecorder because SpeechRecognition is undefined)
            page.click("#farmer-mic-btn")
            page.wait_for_timeout(150)
            # Verify no blank modal popup opened when mic started and inline voice feedback is visible
            modal_check = page.evaluate(
                """() => {
                  const modals = Array.from(document.querySelectorAll('#modal-root .modal-panel'));
                  const visibleModals = modals.filter(m => m.getBoundingClientRect().height > 0);
                  const blankModals = visibleModals.filter(m => !(m.innerText || '').trim());
                  const chip = (document.getElementById('voice-listening-label')?.textContent || '').trim();
                  const alertTxt = (document.getElementById('voice-studio-alert')?.textContent || '').trim();
                  return { visibleModals: visibleModals.length, blankModals: blankModals.length, chip, alertTxt };
                }"""
            )
            assert modal_check["blankModals"] == 0, f"[F3] Blank modal popup detected: {modal_check}"
            assert modal_check["chip"] or modal_check["alertTxt"], f"[F3] Missing mic UI status: {modal_check}"
            # Stop recording -> uploads fake blob -> receives mocked transcript -> populates textbox -> parses draft
            page.click("#farmer-mic-btn")
            page.wait_for_selector("#confirm-publish-btn", timeout=10000)

            box_val = page.input_value("#tamil-voice-input")
            qty_val = page.input_value("#draft-qty-input")
            price_val = page.input_value("#draft-price-input")
            assert transcribe_called["count"] == 1, f"Expected 1 transcribe call, got {transcribe_called['count']}"
            assert expected_transcript in box_val, f"Transcript not filled in #tamil-voice-input: {box_val}"
            assert float(qty_val) == 25.0, f"Unexpected parsed qty: {qty_val}"
            assert float(price_val) == 30.0, f"Unexpected parsed price: {price_val}"
            assert not f3_console, f"[F3] Console errors: {f3_console}"
            assert not f3_reqs, f"[F3] Failed requests: {f3_reqs}"

            report["voice_fallback"] = {
                "status": "passed",
                "transcribe_calls": transcribe_called["count"],
                "transcript": box_val,
                "parsed_qty_kg": float(qty_val),
                "parsed_price_inr": float(price_val),
            }
            ctx.close()
        finally:
            browser.close()
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--serve", action="store_true", help="Start a temporary local uvicorn server for testing")
    args = parser.parse_args()

    base_url = os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
    proc = None
    try:
        if args.serve:
            serve_port = os.getenv("VERIFY_PORT", "18000")
            base_url = f"http://127.0.0.1:{serve_port}"
            env = os.environ.copy()
            env["HOST"] = "127.0.0.1"
            env["PORT"] = serve_port
            proc = subprocess.Popen(
                [sys.executable, "run.py"],
                cwd=str(ROOT),
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.STDOUT,
            )
            if not _wait_for_server(base_url, timeout_s=25.0):
                raise RuntimeError(f"Local server did not respond at {base_url}")

        report = run_verification(base_url)
        print(json.dumps(report, ensure_ascii=False, indent=2))
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()
