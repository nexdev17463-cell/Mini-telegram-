# bot/qr_bridge.py
import base64
from pyrogram import Client
from pyrogram.raw.functions.auth import AcceptLoginToken
from .config import API_ID, API_HASH


async def accept_qr_token(session_string: str, token_b64url: str) -> dict:
    token_bytes = _b64url_decode(token_b64url)
    client = Client(
        name="qr_tmp",
        session_string=session_string,
        api_id=API_ID,
        api_hash=API_HASH,
        in_memory=True,
    )
    try:
        await client.connect()
        result = await client.invoke(AcceptLoginToken(token=token_bytes))
        return {"ok": True, "auth": result}
    except Exception as e:
        return {"ok": False, "error": str(e)}
    finally:
        await client.disconnect()


def _b64url_decode(s: str) -> bytes:
    s = s.replace("-", "+").replace("_", "/")
    while len(s) % 4:
        s += "="
    return base64.b64decode(s)
