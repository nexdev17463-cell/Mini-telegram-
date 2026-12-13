# bot/handlers.py
from pyrogram import Client, filters, enums
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from pyrogram.errors import AuthKeyUnregistered, UserDeactivated

from .session_store import (
    save_session,
    load_session,
    list_sessions,
)
from .user_session import UserRuntime
from .config import API_ID, API_HASH, MAX_USERS, OWNER_ID

_runtimes: dict[int, UserRuntime] = {}
_used_slots: set[int] = set()


def _alloc_slot() -> int | None:
    for i in range(MAX_USERS):
        if i not in _used_slots:
            _used_slots.add(i)
            return i
    return None


def _free_slot(slot: int):
    _used_slots.discard(slot)


def register(app: Client):

    @app.on_message(filters.command("start"))
    async def _start(_, msg: Message):
        await msg.reply(
            "Send /add <session_string> to register.\n"
            "Then /open <phone> to launch Web K.\n"
            "/info to check saved session.\n"
            "/session to list all added sessions.\n"
            "/close to stop your session.",
            parse_mode=enums.ParseMode.DISABLED
        )

    @app.on_message(filters.command("add") & filters.private)
    async def _add(_, msg: Message):
        parts = msg.text.split(maxsplit=1)
        if len(parts) < 2:
            await msg.reply("Usage: /add <StringSession>", parse_mode=enums.ParseMode.DISABLED)
            return

        session = parts[1].strip()
        user_id = msg.from_user.id

        test = Client(
            name=f"test_{user_id}",
            session_string=session,
            api_id=API_ID,
            api_hash=API_HASH,
            in_memory=True,
        )
        try:
            await test.connect()
            me = await test.get_me()
            phone = me.phone_number or ""
            name = " ".join(filter(None, [me.first_name, me.last_name]))
            save_session(user_id, session, phone, name)
            await msg.reply(
                f"✅ Session saved.\n"
                f"Name: {name or 'hidden'}\n"
                f"Phone: {phone or 'hidden'}",
                parse_mode=enums.ParseMode.DISABLED
            )
        except (AuthKeyUnregistered, UserDeactivated):
            await msg.reply("❌ Session invalid or revoked.", parse_mode=enums.ParseMode.DISABLED)
        except Exception as e:
            await msg.reply(f"❌ Validation failed: {e}", parse_mode=enums.ParseMode.DISABLED)
        finally:
            if test.is_connected:
                await test.disconnect()

    @app.on_message(filters.command("info") & filters.private)
    async def _info(_, msg: Message):
        data = load_session(msg.from_user.id)
        if not data:
            await msg.reply("No session saved. Use /add <session>.", parse_mode=enums.ParseMode.DISABLED)
            return
        name = data.get("name") or "unknown"
        phone = data.get("phone") or "unknown"
        await msg.reply(
            f"📱 Phone: {phone}\n"
            f"👤 Name: {name}\n"
            f"🔐 Session: present (encrypted)",
            parse_mode=enums.ParseMode.DISABLED
        )

    @app.on_message(filters.command("session") & filters.private)
    async def _session(_, msg: Message):
        if OWNER_ID and msg.from_user.id != OWNER_ID:
            await msg.reply("❌ Not authorized.", parse_mode=enums.ParseMode.DISABLED)
            return

        sessions = list_sessions()
        if not sessions:
            await msg.reply("No sessions added yet. Use /add <session>.", parse_mode=enums.ParseMode.DISABLED)
            return

        lines = ["📋 Added sessions:\n"]
        for i, s in enumerate(sessions, 1):
            name = s["name"] or "unknown"
            phone = s["phone"] or "hidden"
            lines.append(
                f"{i}. {phone} — {name}\n"
                f"   └ uid: {s['user_id']}"
            )
        lines.append(f"\nTotal: {len(sessions)}")

        await msg.reply("\n".join(lines), parse_mode=enums.ParseMode.DISABLED)

    @app.on_message(filters.command("open") & filters.private)
    async def _open(_, msg: Message):
        user_id = msg.from_user.id
        parts = msg.text.split(maxsplit=1)
        if len(parts) < 2:
            await msg.reply("Usage: /open <phone>", parse_mode=enums.ParseMode.DISABLED)
            return

        requested_phone = parts[1].strip()
        data = load_session(user_id)
        if not data:
            await msg.reply("No session saved. Use /add <session> first.", parse_mode=enums.ParseMode.DISABLED)
            return

        saved_phone = (data.get("phone") or "").strip()
        if saved_phone and requested_phone not in saved_phone:
            await msg.reply(
                f"❌ Phone {requested_phone} does not match saved "
                f"session phone {saved_phone}.",
                parse_mode=enums.ParseMode.DISABLED
            )
            return

        if user_id in _runtimes:
            await msg.reply("Session already open. Use /close first.", parse_mode=enums.ParseMode.DISABLED)
            return

        slot = _alloc_slot()
        if slot is None:
            await msg.reply("❌ Server at capacity. Try again later.", parse_mode=enums.ParseMode.DISABLED)
            return

        status = await msg.reply("🔄 Starting browser + VNC + tunnel...", parse_mode=enums.ParseMode.DISABLED)
        runtime = UserRuntime(user_id, slot)
        _runtimes[user_id] = runtime

        try:
            async def log(line: str):
                try:
                    await status.edit_text(f"🔄 {line}", parse_mode=enums.ParseMode.DISABLED)
                except Exception:
                    pass

            result = await runtime.open(data["session"], log=log)
            if not result["ok"]:
                await status.edit_text(f"❌ {result['error']}", parse_mode=enums.ParseMode.DISABLED)
                await runtime.close()
                _runtimes.pop(user_id, None)
                _free_slot(slot)
                return

            url = result["url"]
            
            # FIX: WebAppInfo object use kiya
            keyboard = InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    "🌐 Open Telegram Web",
                    web_app=WebAppInfo(url=url),
                )
            ]])
            
            await status.edit_text(
                "✅ Link generated. Tap below to open Web K.\n\n"
                f"⚠️ This link is valid only while the current "
                f"GitHub Actions run is alive (max ~6 hours).",
                reply_markup=keyboard,
                parse_mode=enums.ParseMode.DISABLED
            )
        except Exception as e:
            await status.edit_text(f"❌ Error: {e}", parse_mode=enums.ParseMode.DISABLED)
            await runtime.close()
            _runtimes.pop(user_id, None)
            _free_slot(slot)

    @app.on_message(filters.command("close") & filters.private)
    async def _close(_, msg: Message):
        user_id = msg.from_user.id
        runtime = _runtimes.pop(user_id, None)
        if not runtime:
            await msg.reply("No open session.", parse_mode=enums.ParseMode.DISABLED)
            return
        await runtime.close()
        _free_slot(runtime.slot)
        await msg.reply("🛑 Session closed. Tunnel + browser stopped.", parse_mode=enums.ParseMode.DISABLED)
