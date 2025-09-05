"""Traffic stats handlers."""
from __future__ import annotations

import structlog
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.api.client import XUIClient_
from bot.config import settings
from bot.utils.traffic import bytes_to_human, format_expiry, format_traffic_stats

logger = structlog.get_logger(__name__)
router = Router()


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    """Show overall panel statistics."""
    if message.from_user.id not in settings.admin_ids:
        await message.answer("🚫 Admin only.")
        return

    xui = XUIClient_()
    try:
        inbounds = await xui.get_inbounds()
        lines = ["📊 <b>Panel Traffic Statistics</b>\n"]

        for inbound in inbounds:
            total_up = inbound.up
            total_down = inbound.down
            lines.append(
                f"🔌 <b>{inbound.remark}</b> (#{inbound.id})\n"
                f"   Port: {inbound.port} | Protocol: {inbound.protocol}\n"
                f"   Clients: {len(inbound.client_stats)}\n"
                f"   ⬆️ {bytes_to_human(total_up)} | ⬇️ {bytes_to_human(total_down)}\n"
            )

        await message.answer("\n".join(lines))
    except Exception as e:
        await message.answer(f"❌ Error: {str(e)[:200]}")
    finally:
        await xui.close()


@router.message(Command("mystats"))
async def cmd_my_stats(message: Message) -> None:
    """Show stats for the requesting user by their Telegram ID."""
    tg_id = str(message.from_user.id)
    xui = XUIClient_()
    try:
        inbounds = await xui.get_inbounds()
        found = False

        for inbound in inbounds:
            for stat in inbound.client_stats:
                if str(stat.id) == tg_id or tg_id in stat.email:
                    found = True
                    text = (
                        f"📊 <b>Your VPN Stats</b>\n\n"
                        f"Account: <code>{stat.email}</code>\n"
                        + format_traffic_stats(stat.up, stat.down, stat.total)
                        + f"\n\n{format_expiry(stat.expiry_time)}"
                    )
                    await message.answer(text)
                    break

        if not found:
            await message.answer(
                "❌ No VPN account found for your Telegram ID.\n"
                "Contact admin to get access."
            )
    except Exception as e:
        await message.answer(f"❌ Error: {str(e)[:200]}")
    finally:
        await xui.close()
