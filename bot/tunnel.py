# bot/tunnel.py
import asyncio
import re

class QuickTunnel:
    def __init__(self, local_port: int):
        self.local_port = local_port
        self.process = None
        self.public_url: str | None = None

    async def start(self, timeout: int = 60) -> str:
        # Force IPv4 and HTTP2 protocol for GitHub Actions compatibility
        cmd = [
            "cloudflared", "tunnel", 
            "--url", f"http://127.0.0.1:{self.local_port}",
            "--no-autoupdate", 
            "--protocol", "http2",
            "--edge-ip-version", "4"
        ]
        
        self.process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT
        )
        
        pattern = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
        logs = []
        
        while True:
            try:
                line_bytes = await asyncio.wait_for(self.process.stdout.readline(), timeout=timeout)
            except asyncio.TimeoutError:
                self.stop()
                raise RuntimeError("Timeout waiting for Cloudflare URL.")
            
            if not line_bytes:
                # Process exited before generating URL. Show exact logs.
                self.stop()
                error_tail = "\n".join(logs[-4:]) if logs else "No output."
                raise RuntimeError(f"Tunnel failed. Logs:\n{error_tail}")
                
            line = line_bytes.decode('utf-8', errors='ignore').strip()
            logs.append(line)
            
            m = pattern.search(line)
            if m:
                self.public_url = m.group(0)
                return self.public_url

    def stop(self):
        if self.process:
            try:
                self.process.terminate()
            except Exception:
                pass
            self.process = None
            self.public_url = None
