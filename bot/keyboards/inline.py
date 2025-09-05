"""Inline keyboards for X-UI bot."""
from __future__ import annotations

from typing import List, Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def client_list_keyboard(clients: List[Any]) -> InlineKeyboardMarkup:
    """Keyboard with buttons for each client."""
    builder = InlineKeyboardBuilder()
    for client in clients[:10]:
        email = client.email if hasattr(client, 'email') else str(client)
        builder.row(
            InlineKeyboardButton(
                text=f"📊 {email}",
                callback_data=f"client_stats_{email}",
            )
        )
    return builder.as_markup()


def client_actions_keyboard(email: str) -> InlineKeyboardMarkup:
    """Actions for a specific client."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🔄 Reset Traffic", callback_data=f"reset_traffic_{email}"),
        InlineKeyboardButton(text="❌ Delete", callback_data=f"delete_client_{email}"),
    )
    builder.row(
        InlineKeyboardButton(text="📅 Extend", callback_data=f"extend_client_{email}"),
        InlineKeyboardButton(text="🔗 Get Link", callback_data=f"get_link_{email}"),
    )
    return builder.as_markup()


def main_menu_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="👥 Clients", callback_data="menu_clients"),
        InlineKeyboardButton(text="📊 Stats", callback_data="menu_stats"),
    )
    builder.row(
        InlineKeyboardButton(text="➕ Add Client", callback_data="menu_add"),
        InlineKeyboardButton(text="🔍 Find Client", callback_data="menu_find"),
    )
    return builder.as_markup()
