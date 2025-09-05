"""Handlers for VPN client management."""
from __future__ import annotations

import structlog
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from bot.api.client import XUIClient_
from bot.api.models import VlessLink
from bot.config import settings
from bot.keyboards.inline import client_list_keyboard, client_actions_keyboard
from bot.utils.qr import generate_qr_buffer
from bot.utils.traffic import format_expiry, format_traffic_stats, bytes_to_human

logger = structlog.get_logger(__name__)
router = Router()


class AddClientStates(StatesGroup):
    waiting_email = State()
    waiting_traffic_gb = State()
    waiting_expiry_days = State()


def admin_only_filter(message: Message, **kwargs) -> bool:
    return message.from_user.id in settings.admin_ids


@router.message(Command("clients"))
async def cmd_list_clients(message: Message) -> None:
    """List all VPN clients."""
    if message.from_user.id not in settings.admin_ids:
        await message.answer("🚫 Admin only.")
        return

    xui = XUIClient_()
    try:
        inbounds = await xui.get_inbounds()
        if not inbounds:
            await message.answer("No inbounds found.")
            return

        inbound = inbounds[0]  # Use first inbound
        lines = [f"👥 <b>VPN Clients — Inbound #{inbound.id} ({inbound.remark})</b>\n"]

        for stat in inbound.client_stats:
            status = "🟢" if stat.enable else "🔴"
            used = stat.up + stat.down
            lines.append(
                f"{status} <code>{stat.email}</code>\n"
                f"   {bytes_to_human(used)} / {bytes_to_human(stat.total) if stat.total else '∞'}\n"
                f"   {format_expiry(stat.expiry_time)}"
            )

        await message.answer("\n".join(lines), reply_markup=client_list_keyboard(inbound.client_stats))
    except Exception as e:
        logger.error("Failed to list clients", error=str(e))
        await message.answer(f"❌ Error: {str(e)[:200]}")
    finally:
        await xui.close()


@router.message(Command("addclient"))
async def cmd_add_client(message: Message, state: FSMContext) -> None:
    """Start add client flow."""
    if message.from_user.id not in settings.admin_ids:
        await message.answer("🚫 Admin only.")
        return

    await state.set_state(AddClientStates.waiting_email)
    await message.answer(
        "➕ <b>Add New VPN Client</b>\n\n"
        "Enter the client email/username:"
    )


@router.message(AddClientStates.waiting_email)
async def handle_email(message: Message, state: FSMContext) -> None:
    email = (message.text or "").strip()
    if not email or "@" not in email and "." not in email:
        await message.answer("Please enter a valid email or username (e.g. user@vpn or john).")
        return

    await state.update_data(email=email)
    await state.set_state(AddClientStates.waiting_traffic_gb)
    await message.answer(
        f"📊 Traffic limit in GB for <code>{email}</code>?\n"
        f"(Default: {settings.default_traffic_gb:.0f} GB, enter 0 for unlimited)"
    )


@router.message(AddClientStates.waiting_traffic_gb)
async def handle_traffic(message: Message, state: FSMContext) -> None:
    try:
        gb = float(message.text or "0")
        if gb < 0:
            raise ValueError
    except ValueError:
        await message.answer("Enter a valid number (e.g. 50 for 50 GB)")
        return

    await state.update_data(traffic_gb=gb if gb > 0 else settings.default_traffic_gb)
    await state.set_state(AddClientStates.waiting_expiry_days)
    await message.answer(
        f"📅 Expiry in days? (Default: {settings.default_expiry_days})\n"
        f"Enter 0 for no expiry."
    )


@router.message(AddClientStates.waiting_expiry_days)
async def handle_expiry(message: Message, state: FSMContext) -> None:
    try:
        days = int(message.text or "0")
        if days < 0:
            raise ValueError
    except ValueError:
        await message.answer("Enter a valid number of days")
        return

    data = await state.get_data()
    await state.clear()

    expiry_days = days if days > 0 else settings.default_expiry_days
    email = data["email"]
    traffic_gb = data["traffic_gb"]

    status_msg = await message.answer(f"⏳ Creating client <code>{email}</code>...")

    xui = XUIClient_()
    try:
        new_client = await xui.add_client(
            inbound_id=settings.xui_inbound_id,
            email=email,
            traffic_gb=traffic_gb,
            expiry_days=expiry_days,
            tg_id=str(message.from_user.id),
        )

        # Get inbound stream settings for VLESS link
        inbound = await xui.get_inbound(settings.xui_inbound_id)
        import json as json_mod
        stream = json_mod.loads(inbound.stream_settings)
        reality = stream.get("realitySettings", {})
        server_names = reality.get("serverNames", [""])
        dest = reality.get("dest", "")
        public_key = reality.get("publicKey", "")
        short_ids = reality.get("shortIds", [""])

        server_address = settings.xui_base_url.split("://")[1].split(":")[0]

        vless = VlessLink(
            uuid=new_client.id,
            address=server_address,
            port=inbound.port,
            sni=server_names[0] if server_names else "",
            remark=email,
            network=stream.get("network", "tcp"),
            security=stream.get("security", "reality"),
            public_key=public_key,
            short_id=short_ids[0] if short_ids else "",
        )
        link = vless.to_link()

        from bot.utils.traffic import format_expiry
        await status_msg.edit_text(
            f"✅ <b>Client created!</b>\n\n"
            f"📧 Email: <code>{email}</code>\n"
            f"📊 Traffic: {traffic_gb:.0f} GB\n"
            f"📅 {format_expiry(new_client.expiry_time)}\n\n"
            f"🔗 <b>VLESS Link:</b>\n<code>{link}</code>"
        )

        # Send QR code
        qr_buf = generate_qr_buffer(link)
        await message.answer_photo(
            BufferedInputFile(qr_buf.read(), filename="vpn_qr.png"),
            caption=f"📱 Scan QR code for <code>{email}</code>"
        )

    except Exception as e:
        logger.error("Failed to add client", error=str(e), email=email)
        await status_msg.edit_text(f"❌ Failed to create client: {str(e)[:200]}")
    finally:
        await xui.close()


@router.callback_query(F.data.startswith("client_stats_"))
async def cb_client_stats(query: CallbackQuery) -> None:
    """Show detailed stats for a client."""
    email = query.data.split("client_stats_", 1)[1]
    await query.answer()

    xui = XUIClient_()
    try:
        stats = await xui.get_client_stats(email)
        if not stats:
            if query.message:
                await query.message.answer(f"No stats found for {email}")
            return

        text = (
            f"📊 <b>Stats for {email}</b>\n\n"
            + format_traffic_stats(
                up=stats.get("up", 0),
                down=stats.get("down", 0),
                total=stats.get("total", 0),
            )
            + f"\n\n{format_expiry(stats.get('expiryTime', 0))}"
        )
        if query.message:
            await query.message.answer(text, reply_markup=client_actions_keyboard(email))
    finally:
        await xui.close()
