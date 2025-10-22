"""Traffic formatting utilities."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional


def bytes_to_gb(bytes_val: int) -> float:
    """Convert bytes to gigabytes."""
    return bytes_val / (1024 ** 3)


def bytes_to_human(bytes_val: int) -> str:
    """Convert bytes to human-readable string."""
    if bytes_val == 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB"]
    unit_idx = 0
    value = float(bytes_val)
    while value >= 1024 and unit_idx < len(units) - 1:
        value /= 1024
        unit_idx += 1
    return f"{value:.2f} {units[unit_idx]}"


def format_traffic_stats(up: int, down: int, total: int) -> str:
    """Format upload/download/total traffic statistics."""
    used = up + down
    remaining = max(0, total - used) if total > 0 else 0
    percent = (used / total * 100) if total > 0 else 0

    lines = [
        f"⬆️ Upload:    {bytes_to_human(up)}",
        f"⬇️ Download:  {bytes_to_human(down)}",
        f"📊 Used:      {bytes_to_human(used)} / {bytes_to_human(total) if total > 0 else '∞'}",
    ]
    if total > 0:
        bar = "█" * int(percent / 10) + "░" * (10 - int(percent / 10))
        lines.append(f"[{bar}] {percent:.1f}%")
        lines.append(f"💾 Remaining: {bytes_to_human(remaining)}")
    return "\n".join(lines)


def format_expiry(expiry_ms: int) -> str:
    """Format expiry timestamp to human-readable string."""
    if expiry_ms == 0:
        return "Never expires"

    expiry_dt = datetime.fromtimestamp(expiry_ms / 1000, tz=timezone.utc)
    now = datetime.now(tz=timezone.utc)
    delta = expiry_dt - now

    if delta.total_seconds() < 0:
        return f"⛔ Expired on {expiry_dt.strftime('%Y-%m-%d')}"

    days = delta.days
    if days == 0:
        hours = int(delta.total_seconds() / 3600)
        return f"⚠️ Expires in {hours}h"
    elif days <= 7:
        return f"⚠️ Expires in {days}d ({expiry_dt.strftime('%Y-%m-%d')})"
    else:
        return f"✅ Expires {expiry_dt.strftime('%Y-%m-%d')} ({days}d left)"
