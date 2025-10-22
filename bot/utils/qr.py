"""QR code generation for VLESS links."""
from __future__ import annotations

import io
from typing import Optional

import qrcode
from qrcode.image.pure import PyPNGImage
from qrcode.constants import ERROR_CORRECT_L, ERROR_CORRECT_M


def generate_qr_bytes(data: str, box_size: int = 10, border: int = 4) -> bytes:
    """Generate a QR code PNG image as bytes.

    Args:
        data: The data to encode (VLESS link string).
        box_size: Size of each QR box in pixels.
        border: Border size in boxes.

    Returns:
        PNG image bytes.
    """
    qr = qrcode.QRCode(
        version=None,  # auto-determine
        error_correction=ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer.read()


def generate_qr_buffer(data: str) -> io.BytesIO:
    """Generate a QR code and return as BytesIO buffer."""
    buffer = io.BytesIO(generate_qr_bytes(data))
    buffer.name = "qr.png"
    return buffer
