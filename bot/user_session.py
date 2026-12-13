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
        await asyncio.sleep(5)

        await log(f"[slot {self.slot}] capturing QR...")
        # Timeout 20s is enough. If it's 2FA or loading, we just move on.
        token = await self.browser.capture_qr_token(timeout=20)
        
        if not token:
            await log(f"[slot {self.slot}] No QR found (maybe already logged in or 2FA).")
        elif token != "ALREADY_LOGGED_IN":
            await log(f"[slot {self.slot}] approving QR via session...")
            result = await accept_qr_token(session_string, token)
            if not result["ok"]:
                await log(f"[slot {self.slot}] QR approval failed: {result['error']}")
        else:
            await log(f"[slot {self.slot}] session already logged in.")

        # Give Web K a moment to transition (to chat list OR to 2FA password screen)
        await asyncio.sleep(5)
        
        await log(f"[slot {self.slot}] starting Quick Tunnel...")
        self.tunnel = QuickTunnel(self.novnc_port)
        base_url = await self.tunnel.start()

        # FIX: Append noVNC HTML path and auto-connect parameters
        self.public_url = f"{base_url}/vnc.html?autoconnect=true&resize=scale&reconnect=true"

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
