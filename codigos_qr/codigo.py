"""Generación y validación de códigos únicos con dígito de control.

Formato: ``PREFIJO-XXXXX-XXXXC``

* ``PREFIJO``: de 2 a 6 letras o números que identifican la campaña o el evento.
* ``XXXXX-XXXX``: 9 caracteres aleatorios del alfabeto Crockford Base32. No usa
  I, L, O ni U, así que el código se puede leer en voz alta o copiar a mano sin
  confundir letras con números.
* ``C``: dígito de control calculado con Luhn mod 32 sobre los 9 caracteres.
  Detecta cualquier error en un solo carácter y casi todas las transposiciones
  de dos caracteres vecinos, sin consultar ninguna base de datos.

Con 9 caracteres hay 32^9 ≈ 3,5 × 10^13 combinaciones por prefijo. Aun así, la
unicidad no se deja al azar: cada código nuevo se compara contra los ya emitidos.
"""

from __future__ import annotations

import re
import secrets
from dataclasses import dataclass

ALFABETO = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
BASE = len(ALFABETO)
LONGITUD_ALEATORIA = 9
MAX_INTENTOS = 1_000

# Lecturas equivocadas que se corrigen solas al validar (regla de Crockford).
_EQUIVALENCIAS = str.maketrans({"O": "0", "I": "1", "L": "1"})
_PREFIJO = re.compile(r"^[A-Z0-9]{2,6}$")
_CODIGO = re.compile(r"^([A-Z0-9]{2,6})-?([0-9A-Z]{5})-?([0-9A-Z]{5})$")


class ErrorCodigo(ValueError):
    """El prefijo o los parámetros de generación no son válidos."""


@dataclass(frozen=True)
class Validacion:
    valido: bool
    codigo: str | None
    motivo: str


def digito_control(cuerpo: str) -> str:
    """Devuelve el carácter de control Luhn mod 32 de ``cuerpo``."""
    factor = 2
    suma = 0
    for caracter in reversed(cuerpo):
        valor = ALFABETO.index(caracter) * factor
        suma += valor // BASE + valor % BASE
        factor = 1 if factor == 2 else 2
    return ALFABETO[(BASE - suma % BASE) % BASE]


def formatear(prefijo: str, cuerpo_con_control: str) -> str:
    return f"{prefijo}-{cuerpo_con_control[:5]}-{cuerpo_con_control[5:]}"


def validar_prefijo(prefijo: str) -> str:
    prefijo = prefijo.strip().upper()
    if not _PREFIJO.fullmatch(prefijo):
        raise ErrorCodigo("El prefijo debe tener de 2 a 6 letras o números, sin espacios ni tildes.")
    return prefijo


def generar(prefijo: str, emitidos: set[str] | None = None) -> str:
    """Genera un código nuevo que no esté en ``emitidos`` y lo agrega al conjunto."""
    prefijo = validar_prefijo(prefijo)
    emitidos = emitidos if emitidos is not None else set()
    for _ in range(MAX_INTENTOS):
        aleatorio = "".join(secrets.choice(ALFABETO) for _ in range(LONGITUD_ALEATORIA))
        codigo = formatear(prefijo, aleatorio + digito_control(aleatorio))
        if codigo not in emitidos:
            emitidos.add(codigo)
            return codigo
    raise ErrorCodigo("No se encontró un código libre: revise el tamaño del registro.")


def normalizar(texto: str) -> str:
    """Pasa a mayúsculas y quita espacios. No corrige caracteres."""
    return re.sub(r"\s+", "", texto or "").upper()


def validar(texto: str) -> Validacion:
    """Revisa el formato y el dígito de control. No consulta ningún registro."""
    limpio = normalizar(texto)
    coincidencia = _CODIGO.fullmatch(limpio)
    if not coincidencia:
        return Validacion(False, None, "El formato no corresponde a PREFIJO-XXXXX-XXXXX.")
    prefijo, bloque1, bloque2 = coincidencia.groups()
    cuerpo = (bloque1 + bloque2).translate(_EQUIVALENCIAS)
    if any(caracter not in ALFABETO for caracter in cuerpo):
        return Validacion(False, None, "El código tiene caracteres que no usa este formato (por ejemplo, la U).")
    aleatorio, control = cuerpo[:-1], cuerpo[-1]
    codigo = formatear(prefijo, cuerpo)
    if digito_control(aleatorio) != control:
        return Validacion(False, codigo, "El dígito de control no coincide: hay un carácter mal escrito.")
    return Validacion(True, codigo, "Código válido.")
