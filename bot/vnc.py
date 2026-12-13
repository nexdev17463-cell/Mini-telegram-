# bot/vnc.py
import asyncio
import subprocess


class VNCStack:
    def __init__(self, display_num: int, vnc_port: int, novnc_port: int):
        self.display_num = display_num
        self.vnc_port = vnc_port
        self.novnc_port = novnc_port
        self.procs: list[subprocess.Popen] = []

    async def start(self) -> int:
        # Xvfb — virtual display
        self.procs.append(subprocess.Popen([
            "Xvfb", f":{self.display_num}",
            "-screen", "0", "1280x800x24",
            "-ac", "-nolisten", "tcp",
        ]))
        await asyncio.sleep(1.2)

        # x11vnc — VNC server on that display
        self.procs.append(subprocess.Popen([
            "x11vnc",
            "-display", f":{self.display_num}",
            "-rfbport", str(self.vnc_port),
            "-forever", "-shared", "-nopw",
            "-quiet",
        ]))
        await asyncio.sleep(1.2)

        # websockify + noVNC — HTTP/WebSocket frontend
        self.procs.append(subprocess.Popen([
            "websockify",
            "--web", "/usr/share/novnc",
            str(self.novnc_port),
            f"localhost:{self.vnc_port}",
        ]))
        await asyncio.sleep(1.2)
        return self.novnc_port

    def stop(self):
        for p in reversed(self.procs):
            try:
                p.terminate()
                p.wait(timeout=5)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
        self.procs = []
