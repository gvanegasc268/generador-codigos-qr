"""Imagen PNG del código QR, con el código impreso debajo para leerlo a simple vista."""

from __future__ import annotations

from pathlib import Path

import qrcode
from PIL import Image, ImageDraw, ImageFont
from qrcode.constants import ERROR_CORRECT_Q

TAMANO_MODULO = 10
BORDE_MODULOS = 4
ALTO_ROTULO = 56


def _fuente(tamano: int) -> ImageFont.ImageFont:
    for nombre in ("DejaVuSansMono-Bold.ttf", "consolab.ttf", "Consolas Bold.ttf"):
        try:
            return ImageFont.truetype(nombre, tamano)
        except OSError:
            continue
    return ImageFont.load_default(size=tamano)


def crear_imagen(contenido: str, rotulo: str | None = None) -> Image.Image:
    """Arma el QR con corrección de errores nivel Q (resiste ~25 % de daño)."""
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_Q, box_size=TAMANO_MODULO, border=BORDE_MODULOS)
    qr.add_data(contenido)
    qr.make(fit=True)
    imagen_qr = qr.make_image(fill_color="black", back_color="white").get_image().convert("RGB")
    if not rotulo:
        return imagen_qr

    ancho, alto = imagen_qr.size
    lienzo = Image.new("RGB", (ancho, alto + ALTO_ROTULO - TAMANO_MODULO * 2), "white")
    lienzo.paste(imagen_qr, (0, 0))
    dibujo = ImageDraw.Draw(lienzo)
    fuente = _fuente(26)
    caja = dibujo.textbbox((0, 0), rotulo, font=fuente)
    x = (ancho - (caja[2] - caja[0])) // 2
    y = alto - TAMANO_MODULO * 2 + (ALTO_ROTULO - (caja[3] - caja[1])) // 2 - caja[1]
    dibujo.text((x, y), rotulo, fill="black", font=fuente)
    return lienzo


def guardar(contenido: str, ruta: Path, rotulo: str | None = None) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    crear_imagen(contenido, rotulo).save(ruta, format="PNG", optimize=True)
    return ruta
