# bot/browser.py
import asyncio
import base64
import os
from pathlib import Path
from playwright.async_api import async_playwright, BrowserContext, Page


class WebKBrowser:
    def __init__(self, user_id: int, display_num: int):
        self.user_id = user_id
        self.display_num = display_num
        self.profile_dir = Path(f"profiles/{user_id}")
        self.profile_dir.mkdir(parents=True, exist_ok=True)
        self._pw = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None

    async def start(self) -> Page:
        self._pw = await async_playwright().start()
        env = {**os.environ, "DISPLAY": f":{self.display_num}"}
        self._context = await self._pw.chromium.launch_persistent_context(
            user_data_dir=str(self.profile_dir),
            headless=False,
            env=env,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-gpu",
                "--disable-dev-shm-usage",
                "--disable-blink-features=AutomationControlled",
                "--window-size=1280,800",
                "--start-maximized",
            ],
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
        )
        self._page = await self._context.new_page()
        await self._page.goto(
            "https://web.telegram.org/k/",
            wait_until="networkidle",
            timeout=60000,
        )
        return self._page

    async def capture_qr_token(self, timeout: int = 60) -> str | None:
        if not self._page:
            return None
            
        # Loop for timeout seconds, taking screenshots and checking for QR or login
        for _ in range(timeout):
            # 1. Check if we are already logged in (chat list visible)
            try:
                if await self._page.locator(".chatlist, .chat-list, .chatlist-container").count() > 0:
                    return "ALREADY_LOGGED_IN"
            except Exception:
                pass

            # 2. Take full page screenshot and try to decode QR
            try:
                png = await self._page.screenshot(full_page=True)
                token = await asyncio.get_event_loop().run_in_executor(
                    None, self._decode_qr, base64.b64encode(png).decode()
                )
                if token:
                    return token
            except Exception:
                pass

            await asyncio.sleep(1)

        return None

    @staticmethod
    def _decode_qr(b64_png: str) -> str | None:
        import numpy as np
        import cv2
        from pyzbar.pyzbar import decode
        img = cv2.imdecode(
            np.frombuffer(base64.b64decode(b64_png), dtype=np.uint8),
            cv2.IMREAD_COLOR,
        )
        if img is None:
            return None
        for obj in decode(img):
            data = obj.data.decode("utf-8", errors="ignore")
            if "tg://login?token=" in data:
                return data.split("token=", 1)[1]
        return None

    async def wait_for_logged_in(self, timeout: int = 90) -> bool:
        if not self._page:
            return False
        try:
            # Look for chat list container
            await self._page.wait_for_selector(
                ".chatlist, .chat-list, .chatlist-container",
                timeout=timeout * 1000,
            )
            return True
        except Exception:
            return False

    async def stop(self):
        try:
            if self._context:
                await self._context.close()
        finally:
            if self._pw:
                await self._pw.stop()
            self._context = None
            self._page = None
            self._pw = None
