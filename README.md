# 🔐 X-UI Panel Bot

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Docker](https://img.shields.io/badge/docker-%230db7ed.svg?logo=docker&logoColor=white)](https://www.docker.com/)
[![aiogram](https://img.shields.io/badge/aiogram-3.x-blue)](https://docs.aiogram.dev/)

Telegram bot for managing [3X-UI](https://github.com/MHSanaei/3x-ui) VPN panel via Telegram. Add/remove VLESS clients, check traffic stats, extend subscriptions, and generate QR codes — all from Telegram.

---

## ✨ Features

- 👥 **List all VPN clients** with traffic usage and expiry status
- ➕ **Add new clients** with custom traffic limits and expiry
- 🔗 **Generate VLESS connection strings** automatically
- 📱 **QR code generation** for easy mobile import
- 📊 **Traffic statistics** per client and global panel stats
- 📅 **Extend subscriptions** without recreating clients
- 🔄 **Reset traffic counters** per client
- 🚫 **Admin-only commands** — restrict panel access to authorized users
- 🐳 **Docker deployment** — single container, minimal setup

---

## 🚀 Quick Start

### Prerequisites
- Running 3X-UI panel with API access enabled
- Telegram Bot Token

### Setup

```bash
git clone https://github.com/DRVMR/xui-panel-bot.git
cd xui-panel-bot
cp .env.example .env
# Fill in your .env values
docker compose up -d
```

---

## ⚙️ Configuration

| Variable | Description |
|----------|-------------|
| `BOT_TOKEN` | Telegram Bot API token |
| `ADMIN_IDS` | Comma-separated admin Telegram IDs |
| `XUI_BASE_URL` | X-UI panel URL (e.g. `http://1.2.3.4:54321`) |
| `XUI_USERNAME` | Panel admin username |
| `XUI_PASSWORD` | Panel admin password |
| `XUI_INBOUND_ID` | Default inbound ID for new clients |
| `DEFAULT_TRAFFIC_GB` | Default traffic limit (GB) |
| `DEFAULT_EXPIRY_DAYS` | Default subscription length (days) |

---

## 📖 Commands

| Command | Description |
|---------|-------------|
| `/clients` | List all VPN clients |
| `/addclient` | Add a new VPN client |
| `/stats` | Panel-wide traffic statistics |
| `/mystats` | Your personal VPN stats |
| `/extend` | Extend a client's subscription |

---

## 🏗️ Architecture

```
Telegram User
      │
      ▼
┌─────────────────┐
│  aiogram 3 Bot  │
│                 │
│ handlers/       │
│  clients.py     │──── Add/list/delete clients
│  stats.py       │──── Traffic stats
│  subscriptions  │──── Extend/expire
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  X-UI API       │     POST /login
│  Client (httpx) │     GET  /xui/API/inbounds
│                 │     POST /xui/API/inbounds/addClient
│  Session mgmt   │     POST /xui/API/inbounds/{id}/delClient/{uuid}
│  Cookie auth    │     GET  /xui/API/inbounds/getClientTraffics/{email}
└─────────────────┘
         │
         ▼
┌─────────────────┐
│  3X-UI Panel    │
│  (Xray core)    │
│  VLESS/Reality  │
└─────────────────┘
```

---

## 📄 VLESS Link Format

```
vless://UUID@HOST:PORT?type=tcp&security=reality&pbk=PUBLIC_KEY&fp=chrome&sni=SNI&sid=SHORT_ID#REMARK
```

---

## 📄 License

MIT © 2025 DRVMR
