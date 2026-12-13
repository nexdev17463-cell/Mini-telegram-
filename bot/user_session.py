# bot/user_session.py
import asyncio
from .browser import WebKBrowser
from .vnc import VNCStack
from .tunnel import QuickTunnel
from .qr_bridge import accept_qr_token
from .config import BASE_VNC_PORT, BASE_NOVNC_PORT, BASE_DISPLAY


class UserRuntime:
    def __init__(self, user_id: int, slot: int):
        self.user_id = user_id
        self.slot = slot
        self.display = BASE_DISPLAY + slot
        self.vnc_port = BASE_VNC_PORT + slot
        self.novnc_port = BASE_NOVNC_PORT + slot
        self.vnc: VNCStack | None = None
        self.browser: WebKBrowser | None = None
        self.tunnel: QuickTunnel | None = None
        self.public_url: str | None = None

    async def open(self, session_string: str, log=print) -> dict:
        await log(f"[slot {self.slot}] starting VNC stack...")
        self.vnc = VNCStack(self.display, self.vnc_port, self.novnc_port)
        await self.vnc.start()

        await log(f"[slot {self.slot}] launching Chromium on :{self.display}...")
        self.browser = WebKBrowser(self.user_id, self.display)
        await self.browser.start()
        await asyncio.sleep(5) # Wait for page to load initially

        await log(f"[slot {self.slot}] capturing QR...")
        token = await self.browser.capture_qr_token(timeout=60)
        
        if not token:
            await self.close()
            return {"ok": False, "error": "QR token not captured (timeout)"}

        if token != "ALREADY_LOGGED_IN":
            await log(f"[slot {self.slot}] approving QR via session...")
            result = await accept_qr_token(session_string, token)
            if not result["ok"]:
                await self.close()
                return {"ok": False, "error": result["error"]}
        else:
            await log(f"[slot {self.slot}] session already logged in. Skipping QR.")

        await log(f"[slot {self.slot}] waiting for Web K to load chats (max 90s)...")
        logged_in = await self.browser.wait_for_logged_in(timeout=90)
        if not logged_in:
            await self.close()
            return {"ok": False, "error": "Web K did not reach chat list"}

        await log(f"[slot {self.slot}] starting Quick Tunnel...")
        self.tunnel = QuickTunnel(self.novnc_port)
        self.public_url = await self.tunnel.start()

        await log(f"[slot {self.slot}] live at {self.public_url}")
        return {"ok": True, "url": self.public_url}

    async def close(self):
        if self.tunnel:
            self.tunnel.stop()
            self.tunnel = None
        if self.browser:
            await self.browser.stop()
            self.browser = None
        if self.vnc:
            self.vnc.stop()
            self.vnc = None
        self.public_url = None
