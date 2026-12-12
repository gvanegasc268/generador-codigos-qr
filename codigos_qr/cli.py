"""Línea de comandos: ``python -m codigos_qr generar`` y ``python -m codigos_qr validar``."""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from . import codigo as cod
from . import lista, qr


@dataclass
class Resumen:
    filas: int = 0
    nuevos: int = 0
    reutilizados: int = 0
    sin_clave: list[int] = field(default_factory=list)
    repetidos: list[int] = field(default_factory=list)

    def imprimir(self) -> None:
        print(f"Filas leídas:            {self.filas}")
        print(f"Códigos nuevos:          {self.nuevos}")
        print(f"Códigos ya emitidos:     {self.reutilizados}")
        if self.sin_clave:
            print(f"Filas sin clave (omitidas): {', '.join(map(str, self.sin_clave))}")
        if self.repetidos:
            print(f"Filas repetidas (omitidas): {', '.join(map(str, self.repetidos))}")


def contenido_qr(codigo: str, url_base: str | None) -> str:
    if not url_base:
        return codigo
    separador = "&" if "?" in url_base else "?"
    return f"{url_base}{separador}codigo={quote(codigo)}"


def generar(entrada: Path, salida: Path, prefijo: str, clave: str, url_base: str | None) -> Resumen:
    prefijo = cod.validar_prefijo(prefijo)
    clave = clave.strip().lower()
    filas = lista.leer_lista(entrada)
    if filas and clave not in filas[0]:
        raise lista.ErrorLista(f"La lista no tiene la columna «{clave}». Columnas: {', '.join(filas[0])}.")

    ruta_registro = salida / "registro_codigos.csv"
    registro = lista.leer_registro(ruta_registro)
    emitidos = {fila["codigo"] for fila in registro.values()}
    resumen = Resumen(filas=len(filas))
    vistas: set[str] = set()
    resultado: list[dict[str, str]] = []

    for numero, fila in enumerate(filas, start=2):  # la fila 1 es el encabezado
        valor_clave = fila.get(clave, "").strip().lower()
        if not valor_clave:
            resumen.sin_clave.append(numero)
            continue
        if valor_clave in vistas:
            resumen.repetidos.append(numero)
            continue
        vistas.add(valor_clave)

        if valor_clave in registro:
            emitido = registro[valor_clave]
            resumen.reutilizados += 1
        else:
            nuevo = cod.generar(prefijo, emitidos)
            emitido = {
                "clave": valor_clave,
                "codigo": nuevo,
                "archivo_qr": f"qr/{nuevo}.png",
                "generado_en": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            registro[valor_clave] = emitido
            resumen.nuevos += 1

        ruta_qr = salida / emitido["archivo_qr"]
        if not ruta_qr.exists():
            qr.guardar(contenido_qr(emitido["codigo"], url_base), ruta_qr, rotulo=emitido["codigo"])
        resultado.append({**fila, "codigo": emitido["codigo"], "archivo_qr": emitido["archivo_qr"]})

    # El registro se guarda primero: si algo falla después, ningún código se pierde ni se repite.
    lista.guardar_registro(ruta_registro, registro)
    lista.guardar_salida(salida / "codigos.csv", resultado)
    return resumen


def validar(texto: str, ruta_registro: Path | None) -> int:
    resultado = cod.validar(texto)
    if not resultado.valido:
        print(f"NO VÁLIDO · {resultado.motivo}")
        return 1
    if ruta_registro is None:
        print(f"VÁLIDO · {resultado.codigo} (formato y dígito de control)")
        return 0
    emitidos = {fila["codigo"]: fila for fila in lista.leer_registro(ruta_registro).values()}
    if resultado.codigo not in emitidos:
        print(f"NO EMITIDO · {resultado.codigo} tiene un formato válido, pero no está en el registro.")
        return 2
    fila = emitidos[resultado.codigo]
    print(f"VÁLIDO · {resultado.codigo} emitido el {fila['generado_en']} para {fila['clave']}")
    return 0


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="codigos_qr", description="Códigos únicos con QR a partir de una lista.")
    sub = parser.add_subparsers(dest="comando", required=True)

    p_generar = sub.add_parser("generar", help="Genera un código y su QR por cada persona de la lista.")
    p_generar.add_argument("--entrada", type=Path, required=True, help="Lista en .csv o .xlsx.")
    p_generar.add_argument("--salida", type=Path, default=Path("salida"), help="Carpeta de resultados.")
    p_generar.add_argument("--prefijo", default="EVT", help="De 2 a 6 letras o números. Por defecto EVT.")
    p_generar.add_argument("--clave", default="correo", help="Columna que identifica a cada persona.")
    p_generar.add_argument("--url-base", help="Si se indica, el QR abre esta URL con ?codigo=...")

    p_validar = sub.add_parser("validar", help="Valida un código.")
    p_validar.add_argument("codigo")
    p_validar.add_argument("--registro", type=Path, help="registro_codigos.csv para confirmar que fue emitido.")

    args = parser.parse_args(argumentos)
    try:
        if args.comando == "generar":
            resumen = generar(args.entrada, args.salida, args.prefijo, args.clave, args.url_base)
            resumen.imprimir()
            print(f"Resultados en {args.salida.resolve()}")
            return 0
        return validar(args.codigo, args.registro)
    except (cod.ErrorCodigo, lista.ErrorLista) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
