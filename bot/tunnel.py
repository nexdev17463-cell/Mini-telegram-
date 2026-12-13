# bot/tunnel.py
import asyncio
import re

class QuickTunnel:
    def __init__(self, local_port: int):
        self.local_port = local_port
        self.process = None
        self.public_url: str | None = None

    async def start(self, timeout: int = 45) -> str:
        # --protocol http2 forces TCP instead of UDP (QUIC), fixing GitHub Actions hangs
        self.process = await asyncio.create_subprocess_exec(
            "cloudflared", "tunnel", "--url", f"http://localhost:{self.local_port}", 
            "--no-autoupdate", "--protocol", "http2",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT
        )
        
        pattern = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
        
        try:
            while True:
                # Wait for a line with timeout
                line_bytes = await asyncio.wait_for(self.process.stdout.readline(), timeout=timeout)
                if not line_bytes:
                    break
                
                line = line_bytes.decode('utf-8', errors='ignore')
                m = pattern.search(line)
                if m:
                    self.public_url = m.group(0)
                    return self.public_url
                    
        except asyncio.TimeoutError:
            self.stop()
            raise RuntimeError("cloudflared timeout: no URL generated. Check network.")
        except Exception as e:
            self.stop()
            raise RuntimeError(f"cloudflared error: {e}")
            
        self.stop()
        raise RuntimeError("cloudflared exited before generating a URL")

    def stop(self):
        if self.process:
            try:
                self.process.terminate()
            except Exception:
                pass
            self.process = None
            self.public_url = None
