# QR Login Bot — GitHub Actions Edition

Telegram bot that accepts a Pyrogram/Telethon StringSession, auto-approves
a Telegram Web K QR login, and streams the logged-in Web K session into a
Telegram Mini App via noVNC over a Cloudflare Quick Tunnel.

## Setup

### 1. Add GitHub Secrets

Repo → **Settings → Secrets and variables → Actions → New repository secret**:

| Secret | Value |
|---|---|
| `BOT_TOKEN` | Token from [@BotFather](https://t.me/BotFather) |
| `API_ID` | From https://my.telegram.org/apps |
| `API_HASH` | From https://my.telegram.org/apps |
| `SESSION_KEY` | Run: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |
| `OWNER_ID` | (Optional) Your Telegram user_id — restricts `/session` to you |

### 2. Run the workflow

**Actions → Run QR Login Bot → Run workflow**

Bot comes online for up to ~6 hours. Re-run manually when it dies.

### 3. Use the bot

| Command | What it does |
|---|---|
| `/start` | Show help |
| `/add <session>` | Save a StringSession (validated, encrypted) |
| `/info` | Show saved session info |
| `/session` | List all added sessions (phone + name + uid) |
| `/open <phone>` | Launch Web K, approve QR, return Mini App button |
| `/close` | Stop your session, close tunnel |

## Important limits

- **6-hour max per run.** GitHub Actions hard limit. Re-run manually.
- **Tunnel URL changes per run.** `/open` must be re-sent after each run.
- **Sessions do not persist across runs.** Re-`/add` after each fresh run.
- **Max 6 concurrent users** (RAM-limited on `ubuntu-latest`).
- **Quick Tunnel is websocket-flaky.** Short sessions fine; long idle may drop.
- **No 2FA prompt.** StringSession is already-authenticated by design.

## Architecture
