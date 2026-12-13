# bot/session_store.py
import json
from pathlib import Path
from cryptography.fernet import Fernet
from .config import SESSION_KEY

STORE_DIR = Path("sessions")
STORE_DIR.mkdir(exist_ok=True)


def _fernet() -> Fernet:
    return Fernet(SESSION_KEY.encode())


def save_session(user_id: int, session_string: str, phone: str = "", name: str = ""):
    payload = json.dumps({
        "session": session_string,
        "phone": phone,
        "name": name,
    }).encode()
    (STORE_DIR / f"{user_id}.enc").write_bytes(_fernet().encrypt(payload))


def load_session(user_id: int) -> dict | None:
    path = STORE_DIR / f"{user_id}.enc"
    if not path.exists():
        return None
    try:
        return json.loads(_fernet().decrypt(path.read_bytes()))
    except Exception:
        return None


def delete_session(user_id: int):
    path = STORE_DIR / f"{user_id}.enc"
    if path.exists():
        path.unlink()


def list_sessions() -> list[dict]:
    """Return all saved sessions with their metadata."""
    out = []
    for path in sorted(STORE_DIR.glob("*.enc")):
        try:
            user_id = int(path.stem)
        except ValueError:
            continue
        data = load_session(user_id)
        if not data:
            continue
        out.append({
            "user_id": user_id,
            "phone": data.get("phone") or "",
            "name": data.get("name") or "",
        })
    return out
