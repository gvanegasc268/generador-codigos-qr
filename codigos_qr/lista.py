"""Lectura de la lista de personas (CSV o Excel) y del registro de códigos emitidos."""

from __future__ import annotations

import csv
from pathlib import Path

COLUMNAS_REGISTRO = ["clave", "codigo", "archivo_qr", "generado_en"]


class ErrorLista(ValueError):
    """La lista de entrada no se puede usar."""


def _normalizar_columna(nombre: str) -> str:
    return (nombre or "").strip().lower()


def leer_csv(ruta: Path) -> list[dict[str, str]]:
    texto = ruta.read_text(encoding="utf-8-sig")
    try:
        dialecto = csv.Sniffer().sniff(texto.splitlines()[0], delimiters=",;\t")
    except (csv.Error, IndexError):
        dialecto = csv.excel
    lector = csv.DictReader(texto.splitlines(), dialect=dialecto)
    return [
        {_normalizar_columna(k): (v or "").strip() for k, v in fila.items() if k is not None}
        for fila in lector
    ]


def leer_excel(ruta: Path) -> list[dict[str, str]]:
    from openpyxl import load_workbook

    libro = load_workbook(ruta, read_only=True, data_only=True)
    filas = libro.active.iter_rows(values_only=True)
    try:
        encabezado = [_normalizar_columna(str(c or "")) for c in next(filas)]
    except StopIteration:
        return []
    resultado = []
    for fila in filas:
        if all(valor in (None, "") for valor in fila):
            continue
        resultado.append(
            {col: "" if valor is None else str(valor).strip() for col, valor in zip(encabezado, fila) if col}
        )
    libro.close()
    return resultado


def leer_lista(ruta: Path) -> list[dict[str, str]]:
    if not ruta.exists():
        raise ErrorLista(f"No existe el archivo {ruta}.")
    extension = ruta.suffix.lower()
    if extension == ".csv":
        return leer_csv(ruta)
    if extension in (".xlsx", ".xlsm"):
        return leer_excel(ruta)
    raise ErrorLista("La lista debe ser .csv o .xlsx.")


def leer_registro(ruta: Path) -> dict[str, dict[str, str]]:
    """Códigos ya emitidos, por clave de la persona."""
    if not ruta.exists():
        return {}
    with ruta.open(encoding="utf-8", newline="") as archivo:
        return {fila["clave"]: fila for fila in csv.DictReader(archivo)}


def guardar_registro(ruta: Path, registro: dict[str, dict[str, str]]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix(".tmp")
    with temporal.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_REGISTRO)
        escritor.writeheader()
        escritor.writerows(registro.values())
    temporal.replace(ruta)


def guardar_salida(ruta: Path, filas: list[dict[str, str]]) -> None:
    columnas: list[str] = []
    for fila in filas:
        columnas.extend(c for c in fila if c not in columnas)
    with ruta.open("w", encoding="utf-8-sig", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=columnas)
        escritor.writeheader()
        escritor.writerows(filas)
