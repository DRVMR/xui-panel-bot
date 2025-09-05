"""Subscription management handlers (extend/expire)."""
from __future__ import annotations

import structlog
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram.filters import Command

from bot.api.client import XUIClient_
from bot.config import settings
from bot.utils.traffic import format_expiry

logger = structlog.get_logger(__name__)
router = Router()


class ExtendStates(StatesGroup):
    waiting_email = State()
    waiting_days = State()


@router.message(Command("extend"))
async def cmd_extend(message: Message, state: FSMContext) -> None:
    """Start subscription extension flow."""
    if message.from_user.id not in settings.admin_ids:
        await message.answer("🚫 Admin only.")
        return

    await state.set_state(ExtendStates.waiting_email)
    await message.answer("📧 Enter client email to extend:")


@router.message(ExtendStates.waiting_email)
async def handle_extend_email(message: Message, state: FSMContext) -> None:
    email = (message.text or "").strip()
    await state.update_data(email=email)
    await state.set_state(ExtendStates.waiting_days)
    await message.answer(f"📅 How many days to add for <code>{email}</code>?")


@router.message(ExtendStates.waiting_days)
async def handle_extend_days(message: Message, state: FSMContext) -> None:
    try:
        days = int(message.text or "0")
        if days <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Enter a positive number of days.")
        return

    data = await state.get_data()
    await state.clear()
    email = data["email"]

    xui = XUIClient_()
    try:
        inbounds = await xui.get_inbounds()
        client_id = None
        for inbound in inbounds:
            import json
            settings_data = json.loads(inbound.settings)
            for c in settings_data.get("clients", []):
                if c.get("email") == email:
                    client_id = c.get("id")
                    inbound_id = inbound.id
                    break

        if not client_id:
            await message.answer(f"❌ Client <code>{email}</code> not found.")
            return

        success = await xui.update_client_expiry(inbound_id, client_id, email, days)
        if success:
            stats = await xui.get_client_stats(email)
            expiry_str = format_expiry(stats.get("expiryTime", 0)) if stats else "?"
            await message.answer(
                f"✅ Extended <code>{email}</code> by {days} days\n{expiry_str}"
            )
        else:
            await message.answer(f"❌ Failed to extend {email}")
    except Exception as e:
        await message.answer(f"❌ Error: {str(e)[:200]}")
    finally:
        await xui.close()


@router.callback_query(F.data.startswith("reset_traffic_"))
async def cb_reset_traffic(query: CallbackQuery) -> None:
    """Reset traffic for a client."""
    if query.from_user.id not in settings.admin_ids:
        await query.answer("Admin only", show_alert=True)
        return

    email = query.data.split("reset_traffic_", 1)[1]
    xui = XUIClient_()
    try:
        success = await xui.reset_client_traffic(settings.xui_inbound_id, email)
        await query.answer(
            f"✅ Traffic reset for {email}" if success else "❌ Reset failed",
            show_alert=True,
        )
    finally:
        await xui.close()
