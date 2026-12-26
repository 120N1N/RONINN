import html
import logging
import os
from urllib.parse import urlencode, urlsplit, urlunsplit

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

logger = logging.getLogger("corvus.dom_validator")


def _launch_chromium(playwright):
    """Luncurkan Chromium Playwright; fallback ke Chrome/Edge yang terpasang di OS."""
    channel = os.getenv("CORVUS_BROWSER_CHANNEL", "").strip()
    if channel:
        return playwright.chromium.launch(headless=True, channel=channel)
    try:
        return playwright.chromium.launch(headless=True)
    except Exception as bundled_err:
        for fallback_channel in ("chrome", "msedge"):
            try:
                browser = playwright.chromium.launch(headless=True, channel=fallback_channel)
                logger.info("DOMValidator: bundled Chromium unavailable, using %s channel", fallback_channel)
                return browser
            except Exception:
                continue
        raise bundled_err


class DOMValidator:
    @staticmethod
    def _inject_payload(url: str, payload: str) -> str:
        """Injeksi payload sebagai query parameter tanpa merusak URL target."""
        if payload in url:
            return url
        parts = urlsplit(url)
        extra = urlencode({"corvus_test": payload})
        query = f"{parts.query}&{extra}" if parts.query else extra
        return urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))

    @staticmethod
    def validate_xss(url: str, payload: str, timeout_ms: int = 5000) -> float:
        """
        DOM Validation Engine (Playwright Chromium headless).

        Returns:
            1.0 jika payload terefleksi utuh tanpa escape (atau memicu dialog/eksekusi),
            0.5 jika payload hanya muncul dalam bentuk ter-escape/ter-encode
                (refleksi aman pada konteks teks/atribut),
            0.0 jika tidak ada refleksi atau halaman gagal dimuat.
        """
        if not payload or not url:
            return 0.0

        payload_str = str(payload)
        executed = {"dialog": False}

        try:
            with sync_playwright() as p:
                browser = _launch_chromium(p)
                context = browser.new_context(ignore_https_errors=True)
                page = context.new_page()
                page.set_default_timeout(timeout_ms)

                def _on_dialog(dialog):
                    executed["dialog"] = True
                    try:
                        dialog.dismiss()
                    except Exception:
                        pass

                page.on("dialog", _on_dialog)
                try:
                    target_url = DOMValidator._inject_payload(str(url), payload_str)
                    page.goto(target_url, wait_until="domcontentloaded", timeout=timeout_ms)
                    try:
                        page.wait_for_load_state("domcontentloaded", timeout=timeout_ms)
                    except PlaywrightTimeoutError:
                        pass
                except PlaywrightTimeoutError:
                    # Tetap periksa DOM yang sempat dimuat sebelum timeout.
                    pass
                except Exception as e:
                    logger.warning(f"DOMValidator load error for {url}: {e}")

                content = page.content()
                try:
                    browser.close()
                except Exception:
                    pass

                if executed["dialog"]:
                    return 1.0

                # Refleksi utuh (tidak di-escape) pada dokumen hasil render.
                if payload_str in content:
                    return 1.0

                # Refleksi ter-escape: bandingkan beberapa bentuk encoding umum.
                escaped_candidates = {
                    html.escape(payload_str, quote=True),
                    html.escape(payload_str, quote=False),
                    payload_str.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"),
                    payload_str.replace("<", "&lt;").replace(">", "&gt;"),
                }
                if any(candidate and candidate != payload_str and candidate in content
                       for candidate in escaped_candidates):
                    return 0.5
                return 0.0
        except Exception as e:
            logger.error(f"Playwright DOM Validator execution failed: {e}")
            return 0.0
