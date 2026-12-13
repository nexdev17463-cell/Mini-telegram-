# bot/tunnel.py
import asyncio
import re
import subprocess


class QuickTunnel:
    def __init__(self, local_port: int):
        self.local_port = local_port
        self.process: subprocess.Popen | None = None
        self.public_url: str | None = None

    async def start(self, timeout: int = 40) -> str:
        self.process = subprocess.Popen(
            ["cloudflared", "tunnel", "--url",
             f"http://localhost:{self.local_port}", "--no-autoupdate"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        loop = asyncio.get_event_loop()
        deadline = loop.time() + timeout
        pattern = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
        while loop.time() < deadline:
            line = await loop.run_in_executor(
                None, self.process.stdout.readline
            )
            if not line:
                await asyncio.sleep(0.2)
                continue
            m = pattern.search(line)
            if m:
                self.public_url = m.group(0)
                return self.public_url
        raise RuntimeError("cloudflared did not emit a public URL in time")

    def stop(self):
        if self.process:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
            self.process = None
            self.public_url = None
